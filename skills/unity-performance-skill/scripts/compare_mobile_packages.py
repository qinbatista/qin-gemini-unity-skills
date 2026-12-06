"""Compare two Unity mobile archives without extracting or changing either file."""

import argparse
from collections import Counter
import json
from pathlib import Path
from zipfile import BadZipFile, ZipFile


def measure(path, groups=None, addressables_root=None):
    with ZipFile(path) as archive:
        entries = [entry for entry in archive.infolist() if not entry.is_dir()]
        if addressables_root is not None:
            prefix = addressables_root.rstrip("/") + "/"
            entries = [entry for entry in entries if entry.filename.startswith(prefix)]
            if not entries:
                raise ValueError(f"{path.name} has no files under {prefix}")
        bundles = [entry for entry in entries if entry.filename.lower().endswith(".bundle")]
        if groups is not None:
            for entry in bundles:
                filename = Path(entry.filename).name
                label = filename
                for delimiter in ("_assets_", "_scenes_"):
                    prefix, found, _ = filename.partition(delimiter)
                    if found and prefix:
                        label = prefix
                        break
                groups[label] += entry.compress_size
        result = {
            "archive_bytes": path.stat().st_size,
            "bundle_count": len(bundles),
            "bundle_bytes_in_archive": sum(entry.compress_size for entry in bundles),
            "bundle_bytes_after_extraction": sum(entry.file_size for entry in bundles),
        }
        if addressables_root is not None:
            result["addressables_bytes_in_archive"] = sum(entry.compress_size for entry in entries)
            result["non_bundle_bytes_in_addressables"] = result["addressables_bytes_in_archive"] - result["bundle_bytes_in_archive"]
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--largest-groups", type=int, default=0, metavar="N",
                        help="Show N largest Addressables groups by ZIP-stored bytes. Opaque bundle names are listed individually.")
    parser.add_argument("--addressables-root", metavar="ARCHIVE_PATH",
                        help="Count files under this exact archive directory in both builds and include the catalog and other metadata.")
    args = parser.parse_args()
    if args.largest_groups < 0:
        parser.error("--largest-groups must be zero or greater.")
    suffix = args.before.suffix.lower()
    if suffix not in {".ipa", ".apk", ".aab"} or args.after.suffix.lower() != suffix:
        parser.error("Choose two archives of the same type (.ipa, .apk or .aab).")
    try:
        before_groups = Counter() if args.largest_groups else None
        after_groups = Counter() if args.largest_groups else None
        before = measure(args.before, before_groups, args.addressables_root)
        after = measure(args.after, after_groups, args.addressables_root)
    except (OSError, BadZipFile, ValueError) as error:
        parser.error(str(error))
    report = {
        "before": {"file": str(args.before), **before},
        "after": {"file": str(args.after), **after},
        "after_minus_before": {name: after[name] - before[name] for name in before},
    }
    if args.largest_groups:
        names = sorted(before_groups.keys() | after_groups.keys(),
                       key=lambda name: (-max(before_groups[name], after_groups[name]), name))
        report["largest_groups"] = [
            {"group_or_bundle": name, "before_bytes": before_groups[name], "after_bytes": after_groups[name],
             "after_minus_before_bytes": after_groups[name] - before_groups[name]}
            for name in names[:args.largest_groups]
        ]
        remainder = names[args.largest_groups:]
        report["remaining_groups"] = {
            "group_count": len(remainder),
            "before_bytes": sum(before_groups[name] for name in remainder),
            "after_bytes": sum(after_groups[name] for name in remainder),
        }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
