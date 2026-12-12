"""Measure physical storage ranges before compression and independently stored ZIP entries."""

from collections import defaultdict
from pathlib import PurePosixPath


def covered_bytes(ranges):
    files = defaultdict(list)
    for file, start, end in ranges:
        files[file].append((start, end))
    total = 0
    for intervals in files.values():
        end = 0
        for left, right in sorted(intervals):
            total += max(0, right - max(end, left))
            end = max(end, right)
    return total


class PackedSizes:
    def __init__(self, report, scenes):
        self.members = report["members"]
        self.assets = report["assets"]
        self.archive = {m.get("logicalPath", m["path"]): m["id"] for m in self.members}
        self.lengths = {}
        self.resources = defaultdict(list)
        for m in self.members:
            mid = m["id"]
            pieces = m.get("splitMemberIds")
            self.lengths[mid, ""] = sum(self.members[i]["fileBytes"] for i in pieces) if pieces else m.get("fileBytes")
            for f in m.get("serializedFiles", []):
                self.lengths[mid, f["name"]] = f.get("fileBytes")
            for name, length in m.get("resourceFiles", {}).items():
                self.lengths[mid, name] = length
                self.resources[PurePosixPath(name).name].append((mid, name))
        self.scenes = scenes
        self.spans = [self.record_ranges(r) for r in self.assets]
        self.bytes = [covered_bytes(spans) if spans is not None else None for spans in self.spans]

    def stream_location(self, row):
        ref = row.get("streamRange") or {}
        path = ref.get("file", "").replace("\\", "/")
        if not path:
            return None
        mid = row["member"]
        name = PurePosixPath(path).name
        matches = self.resources.get(name, [])
        if path.startswith("archive:/"):
            parts = PurePosixPath(path.removeprefix("archive:/")).parts
            if len(parts) < 2:
                return None
            owner = parts[0]
            relative = str(PurePosixPath(*parts[1:]))
            matches = [k for k in matches if k[1] == relative and (k[0], owner) in self.lengths]
            local = [k for k in matches if k[0] == mid]
            candidates = local or matches
            return candidates[0] if len(candidates) == 1 else None
        if (mid, path) in matches:
            return mid, path
        sibling = str(PurePosixPath(self.members[mid]["path"]).parent / path)
        if sibling in self.archive:
            return self.archive[sibling], ""
        return None

    def record_ranges(self, row):
        mid = row["member"]
        if not isinstance(mid, int) or not 0 <= mid < len(self.members):
            return None
        if row["type"] == "Scene":
            scene = self.scenes.get(row["id"])
            if scene:
                owner, name = scene
                for f in self.members[owner].get("serializedFiles", []):
                    if f["name"].casefold() == name and f.get("fileBytes") is not None:
                        return [((owner, f["name"]), 0, f["fileBytes"])]
            return None
        if "zipBytes" in row:
            length = self.lengths[mid, ""]
            return [((mid, ""), 0, length)] if length is not None else None
        size = row.get("serializedBytes")
        if size is None or size < 0 or (row.get("detailIssue") and not row.get("sizeFieldsRead")):
            return None
        key = mid, row["file"]
        start = row.get("objectOffset")
        if start is None:
            # Older inventories still have the exact object-table length, but no address.
            key, start = (mid, ("object", row["id"])), 0
        elif self.lengths.get(key) is None or start < 0 or start + size > self.lengths[key]:
            return None
        spans = [(key, start, start + size)]
        stream_bytes = row.get("streamBytes", 0)
        if stream_bytes:
            key = self.stream_location(row)
            offset = (row.get("streamRange") or {}).get("offset")
            length = self.lengths.get(key)
            if length is None or offset is None or offset < 0 or stream_bytes < 0 or offset + stream_bytes > length:
                return None
            spans.append((key, offset, offset + stream_bytes))
        return spans

    def packed(self, ids):
        if any(self.spans[i] is None for i in ids):
            return None
        return covered_bytes(span for i in ids for span in self.spans[i])

    def measure_groups(self, items):
        groups = {rid: item["id"] for item in items for rid in item["recordIds"]}
        users = defaultdict(set)
        streams = defaultdict(list)
        for row, spans in zip(self.assets, self.spans):
            mid, rid = row["member"], row["id"]
            owner = self.scenes.get(rid, (mid, ""))[0]
            if row["type"] != "AssetBundle":
                users[owner].add(groups.get(rid))
            if row.get("streamBytes") and spans:
                file, start, end = spans[-1]
                streams[file].append((start, end))
                users[file[0]].add(groups.get(rid))
            if spans is None and row.get("streamBytes"):
                users[mid].add(None)
                ref = (row.get("streamRange") or {}).get("file", "").replace("\\", "/")
                for target, _ in self.resources.get(PurePosixPath(ref).name, []):
                    users[target].add(None)

        for m in self.members:
            mid = m["id"]
            if m.get("unparsedChildren") or ((m.get("container") or m.get("serializedFiles")) and "resourceFiles" not in m):
                users[mid].add(None)
            for name, length in m.get("resourceFiles", {}).items():
                ranges = list(streams[mid, name])
                padding = m.get("resourcePadding", {}).get(name, [])
                covered = covered_bytes((name, start, end) for start, end in ranges + padding)
                if covered != length or (length and not ranges):
                    users[mid].add(None)

        for item in items:
            ids = item["recordIds"]
            members = {self.scenes.get(i, (self.assets[i]["member"], ""))[0] for i in ids}
            for i in ids:
                members.update(file[0] for file, _, _ in self.spans[i] or [])
            parts = {part for mid in members for part in self.members[mid].get("splitMemberIds", [mid])}
            item["archiveMemberIds"] = sorted(parts)
            item["packedBytes"] = self.packed(ids)
            # The ZIP directory measures this complete dedicated file, including
            # packaging overhead. No fraction of a shared file can establish this cost.
            dedicated = all(users[mid] == {item["id"]} for mid in members)
            if any(users[mid] - {item["id"], None} for mid in members):
                item["sharedArchive"] = True
            loose = all("zipBytes" in self.assets[i] for i in ids)
            item["archiveBytes"] = (sum(self.members[mid]["zipBytes"] for mid in parts)
                                    if dedicated and (loose or item["packedBytes"] is not None) else None)

    def summary(self, items):
        known = [g for g in items if g["packedBytes"] is not None]
        archive = [g for g in items if g["archiveBytes"] is not None]
        ids = [i for group in known for i in group["recordIds"]]
        return {"count": len(items), "packedCount": len(known), "archiveCount": len(archive),
                "packedBytes": self.packed(ids) if known or not items else None,
                "archiveBytes": sum(g["archiveBytes"] for g in archive) if archive or not items else None}
