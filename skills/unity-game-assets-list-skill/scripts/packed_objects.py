"""Read serialized Unity objects and their actual bundle/scene relationships."""

import gc
from collections import defaultdict
from pathlib import PurePosixPath

import UnityPy
from fsspec.implementations.memory import MemoryFileSystem

from media import clipped_audio, picture, texture_fields


def pointer(file, ref):
    if not ref or not ref.m_PathID:
        return None
    return pointer_key(file, ref.m_FileID, ref.m_PathID)


def pointer_key(file, file_id, path_id):
    target = file.name
    if file_id:
        index = file_id - 1
        if not 0 <= index < len(file.externals):
            return None
        target = PurePosixPath(file.externals[index].path.replace("\\", "/")).name
    return target.casefold(), str(path_id)


def source_key(name):
    return name if name.lower().startswith(("assets/", "packages/")) else ""


def record_paths(file, obj, paths, scenes, resources):
    value = obj.read()
    if obj.type.name == "BuildSettings":
        for index, path in enumerate(value.scenes or []):
            scenes.append((path, f"level{index}"))
    elif obj.type.name == "ResourceManager":
        for name, ptr in value.m_Container:
            resources.setdefault(pointer(file, ptr), set()).add(name)
    else:
        streamed = getattr(value, "m_IsStreamedSceneAssetBundle", False)
        scene_files = dict(getattr(value, "m_SceneHashes", None) or [])
        scene_keys = [name for name, _ in value.m_Container if name.lower().endswith(".unity")]
        if streamed:
            for name in scene_keys:
                payload = scene_files.get(name)
                if not payload and len(scene_keys) == 1 and file.name.lower().endswith(".sharedassets"):
                    payload = file.name[:-len(".sharedAssets")]
                if payload:
                    scenes.append((name, payload))
        for name, info in value.m_Container:
            key = pointer(file, info.asset)
            if key:
                paths.setdefault(key, set()).add(name)


def style_pointers(obj):
    """Bind a compiled USS asset-valued property to its native object pointer."""
    tree = obj.read_typetree()
    assets = tree.get("assets", [])
    bindings = []
    for rule in tree.get("m_Rules", []):
        for prop in rule.get("m_Properties", []):
            values = prop.get("m_Values", [])
            if len(values) != 1 or values[0].get("m_ValueType") != 6:  # UI Toolkit AssetReference
                continue
            index = values[0].get("valueIndex", -1)
            if not 0 <= index < len(assets):
                continue
            ref = assets[index]
            if ref.get("m_PathID"):
                target = pointer_key(obj.assets_file, ref["m_FileID"], ref["m_PathID"])
                if target:
                    bindings.append((prop.get("m_Line", 0), prop.get("m_CustomName", ""), target))
    return bindings


def resource_padding(children, files, rows):
    """Read the alignment bytes following locally addressed Unity streams."""
    ends = defaultdict(set)
    native = {f.name for f in files}
    for row in rows:
        ref = row.get("streamRange")
        if not ref:
            continue
        path = ref["file"].replace("\\", "/")
        if path.startswith("archive:/"):
            parts = PurePosixPath(path.removeprefix("archive:/")).parts
            if len(parts) < 2 or parts[0] not in native:
                continue
            path = str(PurePosixPath(*parts[1:]))
        if path in children and hasattr(children[path], "Length"):
            ends[path].add(ref["offset"] + row["streamBytes"])
    padding = {}
    for name, positions in ends.items():
        reader = children[name]
        saved = reader.Position
        verified = []
        try:
            for start in sorted(positions):
                stop = min((start + 15) // 16 * 16, reader.Length)
                if 0 <= start < stop:
                    reader.Position = start
                    if reader.read_bytes(stop - start) == bytes(stop - start):
                        verified.append([start, stop])
        finally:
            reader.Position = saved
        if verified:
            padding[name] = verified
    return padding


def read_bundle(content, member, out, issues, sidecars):
    env = UnityPy.Environment(fs=MemoryFileSystem(), path="")
    for name, data in sidecars:
        env.load_file(data, name=name)
    package_file = env.load_file(content, name=PurePosixPath(member.get("logicalPath", member["path"])).name)
    files = list(env.assets)
    if not files:
        raise ValueError("No serialized Unity files found")
    paths, resources, scenes = {}, {}, []
    rows = []
    for file in files:
        for obj in file.objects.values():
            if obj.type.name in {"AssetBundle", "ResourceManager", "BuildSettings"}:
                try:
                    record_paths(file, obj, paths, scenes, resources)
                except Exception as error:
                    issues.append({"scope": "source map", "member": member["id"], "error": str(error)[:200]})
    for file in files:
        for obj in file.objects.values():
            kind = obj.type.name
            row = {"member": member["id"], "file": file.name, "pathId": str(obj.path_id),
                   "type": kind, "objectOffset": obj.byte_start, "serializedBytes": obj.byte_size}
            storage_key = file.name.casefold(), str(obj.path_id)
            keys = sorted(paths.get(storage_key, ()))
            if keys:
                row["keys"] = keys
            try:
                name = obj.peek_name()
                if name:
                    row["name"] = name
                if kind in {"Texture2D", "Sprite", "AudioClip", "Mesh", "AnimationClip", "AnimatorController", "VideoClip",
                            "Texture2DArray", "Texture3D", "Cubemap", "CubemapArray"}:
                    enrich(obj, row, out)
                elif kind == "MonoBehaviour" and any(k.lower().endswith(".uss") for k in keys):
                    row["_style"] = style_pointers(obj)
            except Exception as error:
                row["detailIssue"] = (str(error).splitlines() or [type(error).__name__])[0][:180]
            rows.append(row)
    for name, file in dict.fromkeys(scenes):
        rows.append({"member": member["id"], "file": file, "type": "Scene", "name": PurePosixPath(name).stem, "keys": [name]})
    member["serializedFiles"] = [
        {"name": f.name, "objectCount": len(f.objects), "fileBytes": f.reader.Length,
         "externalFiles": sorted({PurePosixPath(e.path.replace("\\", "/")).name for e in f.externals if e.path})}
        for f in files]
    # SerializedFile.files exposes its object table. Only a containing archive has a child directory.
    children = {} if package_file in files else getattr(package_file, "files", {})
    member["resourceFiles"] = {name: child.Length for name, child in children.items() if hasattr(child, "Length")}
    padding = resource_padding(children, files, rows)
    if padding:
        member["resourcePadding"] = padding
    unparsed = [name for name, child in children.items()
                if not hasattr(child, "Length") and child not in files]
    if unparsed:
        member["unparsedChildren"] = unparsed
    del env, files
    gc.collect()
    return rows, paths, resources


def enrich(obj, row, out):
    value = obj.read()
    kind = obj.type.name
    if getattr(value, "m_Name", None):
        row["name"] = value.m_Name
    stream = getattr(value, "m_StreamData", None)
    if stream and stream.size:
        row["streamBytes"] = stream.size
        row["streamRange"] = {"file": stream.path, "offset": stream.offset}
    external = getattr(value, "m_Resource", None) if kind == "AudioClip" else getattr(value, "m_ExternalResources", None)
    if external and external.m_Size:
        row["streamBytes"] = external.m_Size
        row["streamRange"] = {"file": external.m_Source, "offset": external.m_Offset}
    row["sizeFieldsRead"] = True
    if kind == "Texture2D":
        row.update({"width": value.m_Width, "height": value.m_Height})
        row.update(texture_fields(out, value))
    elif kind == "VideoClip":
        row.update(width=value.Width, height=value.Height)
    elif kind in {"Texture2DArray", "Texture3D", "Cubemap", "CubemapArray"}:
        row.update(width=value.m_Width, height=getattr(value, "m_Height", value.m_Width))
    elif kind == "Sprite":
        rect = value.m_Rect
        row.update(width=round(rect.width), height=round(rect.height))
        row["_texture"] = pointer(obj.assets_file, value.m_RD.texture)
        row["_rect"] = [rect.x, rect.y, rect.width, rect.height]
        # Cropped sprites and atlases need the native packing/rotation information.
        if out is not None and value.m_RD.texture.m_FileID == 0:
            row["preview"] = picture(out, value.image)
    elif kind == "AudioClip":
        row.update(seconds=round(value.m_Length, 3), channels=value.m_Channels, frequency=value.m_Frequency)
        if out is not None:
            row.update(clipped_audio(out, value))
    elif kind == "AnimationClip":
        binding = value.m_ClipBindingConstant
        pointers = list(getattr(binding, "pptrCurveMapping", None) or [])
        for curve in value.m_PPtrCurves or []:
            pointers.extend(key.value for key in (curve.curve or []))
        row["_frames"] = list(dict.fromkeys(p for ref in pointers if (p := pointer(obj.assets_file, ref))))
        row["frameRate"] = value.m_SampleRate
    elif kind == "AnimatorController":
        refs = [ref for ref in (value.m_AnimationClips or []) if ref.m_PathID]
        row["_clips"] = [pointer(obj.assets_file, ref) for ref in refs]


def link_objects(rows, paths, resources):
    # CAB names and path IDs resolve within a serialized file. Keep duplicate copies distinct.
    by_key = {}
    for row in rows:
        if "pathId" not in row:
            continue
        key = row["file"].casefold(), row["pathId"]
        by_key.setdefault(key, []).append(row)
        keys = sorted(paths.get(key, set()) | set(row.get("keys", [])))
        if keys:
            row["keys"] = keys
        if resources.get(key):
            row["resourceKeys"] = sorted(resources[key])

    def resolve(key, owner):
        candidates = by_key.get(key, [])
        local = [item for item in candidates if item["member"] == owner["member"]]
        selected = local or candidates
        return selected[0] if len(selected) == 1 else None

    for row in rows:
        keys = row.get("keys", [])
        path = next((s for s in keys if source_key(s)), None)
        if path:
            row.update(source=path, sourceEvidence="serialized container")
    for row in rows:
        tex = resolve(row.pop("_texture", None), row)
        rect = row.pop("_rect", None)
        if not tex:
            continue
        row["textureId"] = tex["id"]
        if not row.get("source") and tex.get("source") and tex["source"].lower().endswith((".png", ".jpg", ".jpeg", ".psd", ".psb", ".tga")) and rect == [0, 0, tex.get("width"), tex.get("height")]:
            row.update(source=tex["source"], sourceEvidence="full-rect serialized texture")
        if not row.get("preview") and rect == [0, 0, tex.get("width"), tex.get("height")] and tex.get("preview"):
            row["preview"] = tex["preview"]
    for row in rows:
        clip_refs = row.pop("_clips", [])
        if clip_refs:
            targets = [resolve(ref, row) for ref in clip_refs]
            if all(t and t["type"] == "AnimationClip" for t in targets):
                row["controllerClipIds"] = sorted({t["id"] for t in targets})
        style = row.pop("_style", [])
        if style:
            bindings = [[line, prop, target["id"]] for line, prop, key in style
                        if (target := resolve(key, row)) is not None]
            if bindings:
                row["styleAssetRefs"] = bindings
        pointers = row.pop("_frames", [])
        if not pointers:
            continue
        frames = [resolve(ref, row) for ref in pointers]
        sprites = [f for f in frames if f and f["type"] == "Sprite"]
        if sprites:
            row["frameAssetIds"] = [f["id"] for f in sprites]
            for f in sprites:
                f["animationFrame"] = True
            preview = next((f["preview"] for f in sprites if f.get("preview")), None)
            if preview:
                row["preview"] = preview
