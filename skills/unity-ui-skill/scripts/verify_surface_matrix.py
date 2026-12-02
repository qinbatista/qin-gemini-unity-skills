"""Verify Unity surface evidence against an independently declared matrix (Python 3.9+)."""

import argparse
import itertools
import json
import math
import re
import struct
import zlib
from pathlib import Path


SPACING_SCHEMA_VERSION = 2
SPACING_RELATIONS = {"above", "leftOf", "separate", "inside-top", "inside-bottom", "inside-left", "inside-right"}


# Names describe observations made by the receiver's native input driver.
REQUIRED_OUTCOMES = {
    "page": {"returned"},
    "modal": {"returned", "backgroundBlocked"},
    "popover": {"returned", "anchorVisible"},
    "hud": {"neighborInput"},
    "hint": {"dismissed", "underlyingInput"},
    "readout": {"valueRendered"},
    "collection": {"lastItemReached", "itemActivated", "returned"},
    "form": {"keyboardVisible", "submittedOrCancelled", "focusRestored"},
    "world": {"edgeGesture", "correctReceiver"},
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def identifiers(items, where, allow_empty=False):
    require(isinstance(items, list) and (items or allow_empty), f"Expected a list of IDs in {where}")
    require(all(isinstance(item, str) and item.strip() == item and item for item in items), f"Invalid ID in {where}")
    require(len(set(items)) == len(items), f"Duplicate ID in {where}")
    return set(items)


def box(values):
    require(isinstance(values, list) and len(values) == 4, "Expected [x, y, width, height]")
    require(all(type(v) in (float, int) and math.isfinite(v) for v in values), "Invalid rectangle coordinate")
    x, y, w, h = values
    require(w > 0 and h > 0, f"Empty rectangle {values}")
    return x, y, x + w, y + h


def contains(outer, inner, tolerance=1.001):
    # Allow only framebuffer rounding at the measured edges.
    return all(a <= b + tolerance for a, b in zip((outer[0], outer[1], inner[2], inner[3]),
                                                  (inner[0], inner[1], outer[2], outer[3])))


def overlaps(a, b):
    return min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])


def spacing_by_profile(route, profiles):
    rules = route.get("spacing")
    require(isinstance(rules, list) and rules, "Register positive spacing for this surface and state")
    per_profile = {name: {} for name in profiles}
    for rule in rules:
        first, second, relation, scale = (rule[name] for name in ("from", "to", "relation", "scale"))
        identifiers([first, second], "distinct spacing endpoints")
        identifiers([scale], "spacing scale")
        require(relation in SPACING_RELATIONS, f"Unknown spacing relation {relation}")
        minimum = rule["minimum"]
        require(type(minimum) in (int, float) and math.isfinite(minimum) and minimum > 0,
                f"Expected a positive finite spacing minimum for {first} and {second}")
        selected = identifiers(rule["profiles"], "spacing profiles") if "profiles" in rule else profiles.keys()
        require(selected <= profiles.keys(), f"Unknown spacing profiles {sorted(selected - profiles.keys())}")
        pair = tuple(sorted((first, second))) if relation == "separate" else (first, second)
        for profile in selected:
            key = (*pair, relation)
            require(key not in per_profile[profile], f"Duplicate spacing rule {key} for {profile}")
            per_profile[profile][key] = rule
    for profile, active in per_profile.items():
        require(active, f"Missing spacing registration for profile {profile}")
    return per_profile


def spacing_groups(route, controls, per_profile):
    groups = route.get("spacingGroups", {})
    require(isinstance(groups, dict), "Expected spacingGroups to map painted groups to observed controls")
    parents = {}
    for group, members in groups.items():
        identifiers([group], "spacing group")
        for member in identifiers(members, f"{group} members"):
            require(member in controls, f"Unknown spacing group member {member}")
            require(member != group and member not in parents, f"Ambiguous spacing group for {member}")
            parents[member] = group
    for member in parents:
        ancestor, seen = member, set()
        while ancestor in parents:
            require(ancestor not in seen, f"Cyclic spacing group for {member}")
            seen.add(ancestor)
            ancestor = parents[ancestor]
    for profile, rules in per_profile.items():
        endpoints = {name for first, second, _ in rules for name in (first, second)}
        require(groups.keys() <= endpoints, f"Spacing groups without an endpoint in {profile}: "
                f"{sorted(groups.keys() - endpoints)}")
        missing = controls - endpoints - parents.keys()
        require(not missing, f"Controls without spacing coverage in {profile}: {sorted(missing)}")
    return groups


def verify_spacing(rules, bounds):
    for rule in rules:
        first, second, relation, scale = (rule[name] for name in ("from", "to", "relation", "scale"))
        for name in (first, second, scale):
            require(name in bounds, f"Missing spacing bounds for {name}")
        a, b, reference = bounds[first], bounds[second], bounds[scale]
        required = rule["minimum"] * (reference[3] - reference[1])
        if relation.startswith("inside-"):
            intervals = {"inside-left": (b[0], a[0]), "inside-top": (b[1], a[1]),
                         "inside-right": (a[2], b[2]), "inside-bottom": (a[3], b[3])}
            start, end = intervals[relation]
        elif relation == "separate":
            # Any separating axis can supply the gutter. At fractional scaling
            # the widest interval can miss a whole pixel that a narrower axis clears.
            candidates = ((a[2], b[0]), (b[2], a[0]), (a[3], b[1]), (b[3], a[1]))
            start, end = max(candidates, key=lambda edges: (math.floor(edges[1]) > math.ceil(edges[0]),
                                                            edges[1] - edges[0]))
        else:
            start, end = (a[3], b[1]) if relation == "above" else (a[2], b[0])
        clear_pixels = math.floor(end) - math.ceil(start)
        require(end - start >= required and clear_pixels >= 1,
                f"{first} {relation} {second}: spacing {end - start:.3f}px, "
                f"requires {required:.3f}px and a whole clear pixel (observed {clear_pixels})")
        if relation.startswith("inside-"):
            require(contains(b, a, tolerance=0), f"{first} lies outside the painted content face {second}")


def unique_object(pairs):
    """Use when decoding evidence so a repeated ID or field cannot replace an earlier observation."""
    result = {}
    for name, value in pairs:
        require(name not in result, f"Duplicate JSON field {name}")
        result[name] = value
    return result


def check_png(path, width, height):
    """Check chunk integrity, image extent and every encoded scanline of a native RGB(A) PNG."""
    with path.open("rb") as stream:
        require(stream.read(8) == b"\x89PNG\r\n\x1a\n", f"Invalid PNG {path}")
        decoder = zlib.decompressobj()
        stride = 0
        read = 0
        image_data = False
        first_pixel = None
        uniform_rows = 0
        uniform_tail = b""
        varied = False
        visible_alpha = False
        alpha_tail = b""
        filters = set()
        while True:
            chunk = stream.read(8)
            require(len(chunk) == 8, f"Truncated PNG {path}")
            size, kind = struct.unpack(">I4s", chunk)
            require(size <= path.stat().st_size - stream.tell() - 4, f"Invalid PNG chunk length {path}")
            data = stream.read(size)
            require(stream.read(4) == struct.pack(">I", zlib.crc32(kind + data)), f"PNG CRC mismatch {path}")
            if not stride:
                require(kind == b"IHDR" and size == 13, f"Missing PNG header {path}")
                w, h, depth, color, compression, filtering, interlace = struct.unpack(">IIBBBBB", data)
                require((w, h) == (width, height), f"Wrong frame size {(w,h)} for {width}x{height}: {path}")
                require(depth == 8 and color in (2, 6) and not any((compression, filtering, interlace)),
                        f"Expected a native 8-bit RGB(A), noninterlaced PNG: {path}")
                channels = 3 if color == 2 else 4
                stride = width * channels + 1
            elif kind == b"IDAT":
                image_data = True
                pixels = decoder.decompress(data, stride * height - read + 1)
                filters.update(pixels[(-read) % stride::stride])
                if channels == 4 and not visible_alpha:
                    # PNG predictors act on channels independently. An all-zero alpha plane
                    # has only zero alpha residuals, including at the first pixel of each row.
                    scan = alpha_tail + pixels
                    end = len(scan) - len(scan) % stride
                    visible_alpha = any(scan[offset + 4:offset + stride:4].strip(b"\0")
                                        for offset in range(0, end, stride))
                    alpha_tail = b"" if visible_alpha else scan[end:]
                if not varied:
                    scan = uniform_tail + pixels
                    end = len(scan) - len(scan) % stride
                    for offset in range(0, end, stride):
                        mode, payload = scan[offset], scan[offset + 1:offset + stride]
                        if first_pixel is None:
                            first_pixel = payload[:channels]
                        zero = bytes(channels)
                        half = bytes(v - v // 2 for v in first_pixel)
                        first_row = uniform_rows == 0
                        # The five PNG predictors have these residuals for a constant color.
                        patterns = ((first_pixel, first_pixel), (first_pixel, zero),
                                    ((first_pixel, first_pixel) if first_row else (zero, zero)),
                                    ((first_pixel, half) if first_row else (half, zero)),
                                    ((first_pixel, zero) if first_row else (zero, zero)))
                        require(mode < len(patterns), f"Invalid scanline filter {path}")
                        first, rest = patterns[mode]
                        if payload != first + rest * (width - 1):
                            varied = True
                            break
                        uniform_rows += 1
                    uniform_tail = b"" if varied else scan[end:]
                read += len(pixels)
                require(read <= stride * height and not decoder.unconsumed_tail, f"Excess PNG data {path}")
            elif kind == b"IEND":
                require(not size and not stream.read(1) and image_data and decoder.eof and not decoder.unused_data
                        and read == height * stride and filters <= {0, 1, 2, 3, 4}, f"Incomplete PNG {path}")
                require(varied and (channels == 3 or visible_alpha), f"Blank single-color or transparent frame {path}")
                break


def profile_sizes(profiles):
    require(isinstance(profiles, dict) and profiles, "Missing project profile inventory")
    for profile, size in profiles.items():
        require(isinstance(profile, str) and profile.strip() == profile and profile and isinstance(size, list)
                and len(size) == 2 and all(type(n) is int and n > 0 for n in size), f"Invalid profile {profile}")
    return profiles


def registered_routes(expected):
    profiles = profile_sizes(expected["profiles"])
    identifiers(expected["locales"], "locales")
    digest = expected["inputDigest"]
    require(re.fullmatch("[0-9a-f]{64}", digest), "Invalid source digest")
    routes = {}
    for route in expected["surfaces"]:
        key = (route["id"], route["state"])
        require(all(isinstance(v, str) and v for v in key) and key not in routes, f"Invalid or duplicate route {key}")
        require(route["kind"] in REQUIRED_OUTCOMES, f"Unknown interface kind {route['kind']}")
        labels = identifiers(route["labels"], f"{key} labels", True)
        actions = identifiers(route["actions"], f"{key} actions", True)
        require((labels or actions) and not labels & actions, f"Missing or ambiguous controls in {key}")
        outcomes = REQUIRED_OUTCOMES[route["kind"]] | identifiers(route.get("outcomes", []), f"{key} outcomes", True)
        spacing = spacing_by_profile(route, profiles)
        groups = spacing_groups(route, labels | actions, spacing)
        routes[key] = labels, actions, outcomes, spacing, groups
    require(routes, "Missing production surface registrations")
    return routes


def same_inventory(discovered, registered, dimension):
    missing, extra = sorted(discovered - registered), sorted(registered - discovered)
    require(not missing and not extra,
            f"Whole-game {dimension} differ: {len(missing)} missing registrations {missing[:8]}, "
            f"{len(extra)} registrations without a source {extra[:8]}")


def reconcile_inventory(expected, inventory):
    """Compare collections discovered from shipped entries to the independently registered test matrix."""
    routes = registered_routes(expected)
    require(inventory != expected, "Discover the whole-game inventory independently of the test registry")
    require(inventory["inputDigest"] == expected["inputDigest"], "Whole-game inventory belongs to a different input snapshot")
    require(isinstance(inventory.get("unresolved"), list), "Declare unresolved production entries in the whole-game inventory")
    require(not inventory["unresolved"], f"Unresolved production entries: {inventory['unresolved'][:8]}")
    production = set()
    require(isinstance(inventory["surfaces"], list) and inventory["surfaces"], "Empty production route inventory")
    for surface in inventory["surfaces"]:
        key = surface["id"], surface["state"]
        require(all(isinstance(v, str) and v and v.strip() == v for v in key) and key not in production,
                f"Invalid or duplicate discovered surface/state {key}")
        production.add(key)
    same_inventory(production, routes.keys(), "surfaces and states")
    locales = identifiers(inventory["locales"], "discovered installed locales")
    same_inventory(locales, set(expected["locales"]), "locales")
    profiles = profile_sizes(inventory["profiles"])
    same_inventory(profiles.keys(), expected["profiles"].keys(), "profiles")
    for name, size in profiles.items():
        require(size == expected["profiles"][name], f"Whole-game geometry differs for {name}: {size} vs {expected['profiles'][name]}")
    return len(routes) * len(locales) * len(profiles)


def audit(expected, rows, directory):
    routes = registered_routes(expected)
    required = {(s, t, p, l) for (s, t), p, l in itertools.product(routes, expected["profiles"], expected["locales"])}
    seen, files = set(), set()
    directory = directory.resolve(strict=True)
    for row in rows:
        key = tuple(row[n] for n in ("surface", "state", "profile", "locale"))
        try:
            require(key in required and key not in seen, "Unexpected or duplicate case")
            seen.add(key)
            require(row["inputDigest"] == expected["inputDigest"], "Stale source, registration, locale or profile evidence")
            width, height = expected["profiles"][key[2]]
            require((row["width"], row["height"]) == (width, height), "Wrong observed viewport")
            pane = box(row["pane"])
            require(contains(box([0, 0, width, height]), pane), "Active pane outside viewport")
            blocked = [box(bounds) for bounds in row["blocked"]]
            labels, actions, outcomes, spacing, groups = routes[key[:2]]
            for name in outcomes:
                require(row.get(name) is True, f"Missing native interaction outcome {name}")
            observed = {}
            picked_bounds = {}
            for check in row["checks"]:
                name = check["id"]
                require(name not in observed, f"Repeated observation for {name}")
                region = box(check["rect"])
                observed[name] = region
                require(contains(box(check["slot"]), region), f"{name} exceeds its local content or artwork slot")
                require(contains(pane, region), f"{name} lies outside the usable pane")
                require(not any(overlaps(area, region) for area in blocked), f"{name} intersects a blocked region")
                if name in labels:
                    require(check["type"] == "text" and isinstance(check.get("text"), str) and check["text"].strip(),
                            f"Missing live localized text for {name}")
                else:
                    require(name in actions and check["type"] == "action" and check.get("hit") is True,
                            f"Missing native picked target {name}")
                    for peer, bounds in picked_bounds.items():
                        require(not overlaps(region, bounds), f"Interactive targets {name} and {peer} overlap")
                    picked_bounds[name] = region
            require(observed.keys() == labels | actions,
                    f"Missing observations {sorted((labels | actions) - observed.keys())}")
            extra = row.get("spacingBounds")
            require(isinstance(extra, dict), "Missing native spacingBounds object")
            for name, rect in extra.items():
                identifiers([name], "painted bounds")
                require(name not in observed, f"Ambiguous spacing bounds for {name}")
                observed[name] = box(rect)
                require(contains(pane, observed[name]), f"Painted spacing bounds {name} lie outside the usable pane")
            verify_spacing(spacing[key[2]].values(), observed)
            for group, members in groups.items():
                for member in members:
                    require(contains(observed[group], observed[member], tolerance=0),
                            f"Observed {member} extends outside its painted spacing group {group}")
            frame = (directory / row["file"]).resolve(strict=True)
            require(directory in frame.parents and frame not in files, "Frame escapes the run or was already used")
            files.add(frame)
            check_png(frame, width, height)
        except (OSError, KeyError, TypeError, ValueError, zlib.error) as error:
            raise ValueError(f"{'/'.join(map(str,key))}: {error}") from error
    missing = required - seen
    require(not missing, f"Missing {len(missing)} native case(s), including {sorted(missing)[:4]}")
    return len(seen)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("expected", type=Path, help="Receiver-generated inventory JSON")
    parser.add_argument("rows", nargs="?", type=Path, help="Native JSONL observations with frame paths relative to this file")
    parser.add_argument("--whole-inventory", type=Path, help="Independent production surface, state, locale and profile inventory")
    parser.add_argument("--plan-only", action="store_true", help="Check whole-game registration coverage before native capture")
    args = parser.parse_args()
    if args.plan_only and (args.rows or not args.whole_inventory):
        parser.error("--plan-only requires --whole-inventory and takes no evidence rows")
    if not args.plan_only and not args.rows:
        parser.error("Supply native evidence rows or use --whole-inventory with --plan-only")
    try:
        expected = json.loads(args.expected.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
        if args.whole_inventory:
            source = json.loads(args.whole_inventory.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
            count = reconcile_inventory(expected, source)
            if args.plan_only:
                print(f"PLAN ONLY: {count} whole-game cases registered. Native evidence is still required.")
                return
        with args.rows.open(encoding="utf-8") as source:
            count = audit(expected, (json.loads(line, object_pairs_hook=unique_object) for line in source), args.rows.parent)
        scope = " across the reconciled whole-game inventory" if args.whole_inventory else ""
        print(f"PASS: verified {count} native surface cases and PNG frames{scope}.")
    except (OSError, ValueError, KeyError, TypeError, zlib.error) as error:
        parser.exit(1, f"FAIL: {error}\n")


if __name__ == "__main__":
    main()
