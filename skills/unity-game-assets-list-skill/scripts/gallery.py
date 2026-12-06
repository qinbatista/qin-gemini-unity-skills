"""Render an offline gallery from the adjacent inventory.json using only the standard library."""

import argparse
import builtins
import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path
from types import ModuleType
from uuid import uuid4


# Embedded hosts verify this source before executing it. Pin its dependencies to the same release.
VIEW_DEPENDENCIES = (
    ("payload_sizes", "9b547fb3c33c2f43363097b77ad444972fb78473f3ff3951dfa50e6cea496893"),
    ("asset_groups", "6b9be3325f292c254a38c55eba354162de99e3e35f0068e0efb8ce1faffcb169"),
)


def json_script(value):
    raw = json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return raw.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")


@lru_cache(maxsize=1)
def view_modules():
    """Load and isolate the Python dependencies sealed by this renderer."""
    folder = Path(__file__).resolve().parent
    modules = {}

    def resolve_import(name, globals=None, locals=None, fromlist=(), level=0):
        if level == 0 and name in modules:
            return modules[name]
        return builtins.__import__(name, globals, locals, fromlist, level)

    for name, digest in VIEW_DEPENDENCIES:
        path = folder / (name + ".py")
        try:
            source = path.read_bytes()
        except OSError as error:
            raise RuntimeError(f"Gallery dependency is unavailable: {path.name}") from error
        if hashlib.sha256(source).hexdigest() != digest:
            raise RuntimeError(f"Gallery dependency differs from the verified release: {path.name}")
        module = ModuleType(name)
        module.__file__ = str(path)
        module.__dict__["__builtins__"] = {**vars(builtins), "__import__": resolve_import}
        exec(compile(source, str(path), "exec"), module.__dict__)
        modules[name] = module

    return modules["asset_groups"], modules["payload_sizes"]


def package_attribution(report):
    """Return view data for hosts that embed the verified gallery renderer."""
    if report.get("schema") != "game-assets-list/1":
        raise ValueError("Unsupported inventory schema")
    groups, payload_sizes = view_modules()
    _, scenes = groups.scene_payloads(report["members"], report["assets"])
    sizes = payload_sizes.PackedSizes(report, scenes)
    return {"packedBytes": sizes.bytes, "gameAssets": groups.game_asset_list(report, sizes), "title": report["title"]}


def write_gallery(report, output, display_title=None):
    assets = Path(__file__).resolve().parents[1] / "assets"
    view = package_attribution(report)
    if display_title:
        view["title"] = display_title
    pieces = {
        "/*__GALLERY_CSS__*/": (assets / "gallery.css").read_text(encoding="utf-8"),
        "/*__GALLERY_JS__*/": (assets / "gallery.js").read_text(encoding="utf-8"),
        "__INVENTORY_JSON__": json_script(report),
        "__GALLERY_VIEW__": json_script(view),
    }
    template = (assets / "gallery.html").read_text(encoding="utf-8")
    page = re.sub("|".join(map(re.escape, pieces)), lambda match: pieces[match[0]], template)
    write_text_atomic(output.with_name("game-assets.json"),
                      json.dumps(view["gameAssets"], ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n")
    write_text_atomic(output, page)


def write_text_atomic(output, content):
    pending = output.with_name(f".{output.name}.{uuid4().hex}.tmp")
    try:
        with pending.open("x", encoding="utf-8") as stream:
            stream.write(content)
        if output.exists():
            pending.chmod(output.stat().st_mode & 0o777)
        pending.replace(output)
    finally:
        pending.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="A previously generated inventory.json")
    parser.add_argument("--display-title", help="Optional localized game name for this page")
    args = parser.parse_args()
    if args.manifest.name != "inventory.json":
        parser.error("Select the inventory.json in the report directory")
    write_gallery(json.loads(args.manifest.read_bytes()), args.manifest.with_name("index.html"), args.display_title)


if __name__ == "__main__":
    main()
