"""Compare a losslessly re-encoded Android App Bundle with its original."""

import argparse
import hashlib
import json
import zipfile
from copy import copy
from pathlib import Path


class NoSizeReduction(ValueError):
    """The original is at least as small as this ZIP encoding."""


def digest(stream):
    return hashlib.file_digest(stream, "sha256").hexdigest()


def compare(original, candidate):
    if original.suffix.lower() != ".aab" or candidate.suffix.lower() != ".aab":
        raise ValueError("Select distinct Android App Bundle (.aab) files")
    if candidate.exists():
        raise FileExistsError(candidate)
    created = False
    try:
        with zipfile.ZipFile(original) as source:
            names = source.namelist()
            if "BundleConfig.pb" not in names or len(names) != len(set(names)):
                raise ValueError("Expected an Android App Bundle with unique member names")
            with zipfile.ZipFile(candidate, "x", allowZip64=True) as target:
                created = True
                target.comment = source.comment
                for entry in source.infolist():
                    level = 9 if entry.compress_type == zipfile.ZIP_DEFLATED else None
                    target.writestr(copy(entry), source.read(entry), compress_type=entry.compress_type, compresslevel=level)
            with zipfile.ZipFile(candidate) as result:
                if names != result.namelist():
                    raise ValueError("Member order or names changed")
                for name in names:
                    with source.open(name) as left, result.open(name) as right:
                        if digest(left) != digest(right):
                            raise ValueError(f"Expanded member bytes changed: {name}")
        before, after = original.stat().st_size, candidate.stat().st_size
        if after >= before:
            raise NoSizeReduction("Candidate does not reduce archive size")
        with original.open("rb") as left, candidate.open("rb") as right:
            return {"sourceSha256": digest(left), "candidateSha256": digest(right), "memberCount": len(names),
                    "sourceBytes": before, "candidateBytes": after, "savedBytes": before - after,
                    "expandedMembers": "sha256-identical"}
    except BaseException:
        if created:
            candidate.unlink(missing_ok=True)
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("candidate", type=Path)
    inputs = parser.parse_args()
    print(json.dumps(compare(inputs.original, inputs.candidate), indent=2))
