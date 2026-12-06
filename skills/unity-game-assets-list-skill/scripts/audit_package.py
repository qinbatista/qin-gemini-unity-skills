"""Audit the sizes and physical asset contents of a finished Unity APK, AAB or IPA."""

import argparse
import csv
import io
import subprocess
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

from asset_groups import game_asset_list, scene_payloads
from gallery import write_text_atomic
from payload_sizes import PackedSizes


def mb(size):
    if size is None:
        return "—"
    if 0 < size < 10_000:
        return "<0.01MB"
    whole, fraction = divmod((size + 5_000) // 10_000, 100)
    return f"{whole}.{fraction:02d}MB"


def duplicate_textures(assets, owners, sizes):
    """Find equal encoded texture payloads in distinct physical package entries."""
    candidates = defaultdict(dict)
    for rid in owners:
        row = assets[rid]
        digest = row.get("texelSha256")
        if not digest or sizes.spans[rid] is None:
            continue
        size = row["texelBytes"]
        storage = sizes.spans[rid][-1]
        if row.get("streamBytes") and row["streamBytes"] != size:
            continue
        key = (row["width"], row["height"], row["format"], row["mips"], size, digest)
        candidates[key].setdefault(storage, rid)
    copies = []
    for key, locations in candidates.items():
        if len({file[0] for file, _, _ in locations}) > 1:
            copies.append((key[-2], list(locations.values())))
    return sorted(copies, key=lambda item: -item[0] * len(item[1]))


def audit(report):
    assets, members = report["assets"], report["members"]
    _, scenes = scene_payloads(members, assets)
    sizes = PackedSizes(report, scenes)
    catalog = game_asset_list(report, sizes)
    owners = {rid: item["id"] for item in catalog["items"] for rid in item["recordIds"]}
    notes = defaultdict(list)
    findings = []
    for rid, group in owners.items():
        row = assets[rid]
        review = row.get("optimization", {})
        if review.get("decodedPixelsMatched") and review["smallestBytes"] < review["texelBytes"]:
            current, smaller = review["texelBytes"], review["smallestBytes"]
            name = row.get("name") or f"Texture2D #{rid}"
            saved = (current - smaller) / current
            detail = (f"{name} {review['current']} {mb(current)} → {review['smallestFormat']} {mb(smaller)}"
                      f" · {saved:.0%} less texture data")
            findings.append((current - smaller, {group}, "Lossless texture", detail))
            notes[group].append(f"Lossless texture {name} saves {current - smaller} texel bytes")
    for size, ids in duplicate_textures(assets, owners, sizes):
        groups = {owners[rid] for rid in ids}
        for group in groups:
            notes[group].append(f"Identical texture payload stored {len(ids)} times across package files")
        names = ", ".join(dict.fromkeys((assets[rid].get("name") or f"Texture2D #{rid}") for rid in ids))
        detail = f"{names}  {len(ids)} copies × {mb(size)}"
        findings.append((size * (len(ids) - 1), groups, "Repeated texture payload", detail))
    findings.sort(key=lambda finding: -finding[0])

    entries = []
    for item in catalog["items"]:
        members_found = [members[i] for i in item["archiveMemberIds"]]
        files = item.get("sourceFiles", [])
        source_bytes = sum(report["sourceFileBytes"][f] for f in files) if files else None
        rows = [assets[rid] for rid in item["recordIds"]]
        source = item.get("source") or (files[0] if files else "")
        dimensions = f"{item['width']}×{item['height']}" if item.get("width") and item.get("height") else ""
        paths = [member["path"] for member in members_found]
        entry = {"id": item["id"], "name": item["name"], "category": item["category"], "dimensions": dimensions,
                 "source": source, "sourceBytes": source_bytes, "packedBytes": item["packedBytes"],
                 "archiveBytes": item["archiveBytes"], "memberBytes": sum(member["zipBytes"] for member in members_found),
                 "archiveStatus": ("itemized" if item["archiveBytes"] is not None
                                   else "shared" if item.get("sharedArchive") else "unitemized"),
                 "packagePaths": paths, "findings": notes[item["id"]]}
        entry["search"] = "\n".join([entry["name"], source, *paths, *files,
                                     *(row.get("name", "") for row in rows),
                                     *(row.get("source", "") for row in rows)]).casefold()
        entries.append(entry)
    return catalog, entries, findings


def write_csv(path, entries, digest):
    if not path.parent.is_dir() or path.suffix.lower() != ".csv" or path.is_symlink():
        raise ValueError("CSV output must name a .csv file in an existing folder")
    output = io.StringIO(newline="")
    columns = ("assetId", "name", "category", "dimensions", "source", "sourceMB", "unityMB", "archiveMB",
               "containingFileMB", "archiveStatus", "sourceBytes", "unityBytes", "archiveBytes",
               "containingFileBytes", "packagePaths", "findings", "packageSha256")
    writer = csv.writer(output)
    writer.writerow(columns)

    def text(value):
        return "'" + value if value.lstrip(" \t\r\n").startswith(("=", "+", "-", "@")) else value

    for r in entries:
        writer.writerow((r["id"], text(r["name"]), r["category"], r["dimensions"], text(r["source"]),
                         mb(r["sourceBytes"]), mb(r["packedBytes"]), mb(r["archiveBytes"]), mb(r["memberBytes"]),
                         r["archiveStatus"], r["sourceBytes"], r["packedBytes"], r["archiveBytes"], r["memberBytes"],
                         text("\n".join(r["packagePaths"])), "; ".join(r["findings"]), digest))
    write_text_atomic(path, "\ufeff" + output.getvalue())


def show(args, report, catalog, entries, findings):
    package = report["package"]
    print(f"{package['name']}  {mb(package['bytes'])}  SHA-256 {package['sha256']}")
    totals = catalog["totals"]
    print(f"{totals['count']:,} shipped game assets  |  "
          f"Unity size measured for {totals['packedCount']:,}  |  "
          f"Package size itemized for {totals['archiveCount']:,}")
    print(f"Selected {len(entries):,}  |  Order: {args.sort}")
    print(f"{'In package':>10} {'Unity data':>10} {'Source':>10} {'File total':>10}  Asset · Resolution · Path")
    for row in entries[:args.top or None]:
        archive = mb(row["archiveBytes"]) if row["archiveBytes"] is not None else row["archiveStatus"]
        path = row["source"] or row["packagePaths"][0]
        dimensions = f" · {row['dimensions']}" if row["dimensions"] else ""
        file_total = mb(row["memberBytes"]) if row["archiveBytes"] is None else "—"
        print(f"{archive:>10} {mb(row['packedBytes']):>10} {mb(row['sourceBytes']):>10} {file_total:>10}  "
              f"{row['name']}{dimensions} · {path}")
        if args.find and row["archiveBytes"] is None:
            print("  Containing package files  " + ", ".join(row["packagePaths"]))
    if args.top and len(entries) > args.top:
        print("Use --top 0 to print every selected asset.")
    selected = {r["id"]: r for r in entries}
    shown = [f for f in findings if f[1].intersection(selected)]
    print(f"\nFindings in selection  {len(shown)}")
    for _, groups, kind, detail in shown[:args.top or None]:
        names = sorted({selected[g]["source"] or selected[g]["packagePaths"][0] for g in groups if g in selected})
        print(f"  {kind} · {detail} · {'; '.join(names)}")
    excluded = [r for r in catalog["excludedRecords"] if r["reason"].startswith("sdk-sample")]
    print(f"SDK sample records found in package  {len(excluded)}  |  Reader issues  {len(report['issues'])}")
    for exclusion in excluded[:args.top or None]:
        row = report["assets"][exclusion["id"]]
        member = report["members"][row["member"]]
        print(f"  {row.get('source') or row['name']} · {member['path']} · file {mb(member['zipBytes'])}")
    for issue in report["issues"][:args.top or None]:
        print(f"  {report['members'][issue['member']]['path']} · {issue['error']}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, required=True, help="Finished APK, AAB or IPA")
    parser.add_argument("--find", default="", help="Filter by asset name, source or package path")
    parser.add_argument("--top", type=int, default=20, help="Maximum terminal rows per section, or 0 for all")
    parser.add_argument("--sort", choices=("unity", "archive"), default="unity", help="Sort by measured bytes")
    parser.add_argument("--csv", type=Path, help="Write all matching assets to a CSV with exact byte counts")
    parser.add_argument("--project", type=Path, help="Optional matching Unity project's Git checkout")
    parser.add_argument("--build-result", type=Path, help="Publisher receipt for this exact package")
    parser.add_argument("--player-log", type=Path, help="Optional Player log from that Publisher run")
    parser.add_argument("--revision", help="Optional Git revision for source path hints")
    args = parser.parse_args(argv)
    if args.top < 0:
        parser.error("--top must be zero or greater")
    args.title, args.language = None, "en"
    try:
        inputs = (args.package, args.build_result, args.player_log)
        if args.csv and any(path and path.resolve() == args.csv.resolve() for path in inputs):
            raise ValueError("CSV output cannot replace an audit input")
        from inventory import read_inventory
        report = read_inventory(args)
        catalog, entries, findings = audit(report)
        field = "archiveBytes" if args.sort == "archive" else "packedBytes"
        if args.find:
            query = args.find.casefold()
            entries = [entry for entry in entries if query in entry["search"]]
        entries.sort(key=lambda r: (-(r[field] if r[field] is not None else -1), r["id"]))
        if args.csv:
            write_csv(args.csv, entries, report["package"]["sha256"])
        show(args, report, catalog, entries, findings)
        if args.csv:
            print(f"CSV  {args.csv}")
        return 2 if report["issues"] or catalog["totals"]["packedCount"] < catalog["totals"]["count"] else 0
    except ModuleNotFoundError as error:
        if error.name not in {"UnityPy", "PIL", "fsspec"}:
            raise
        print("Install the Game Assets List reader dependencies from scripts/requirements.txt.", file=sys.stderr)
        return 1
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, subprocess.CalledProcessError) as error:
        print(f"Package audit failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
