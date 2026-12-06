"""Previews and bounded lossless texture comparisons from shipped bytes."""

import array
import hashlib
import io
import sys
import wave

from PIL import Image, ImageDraw, ImageOps
from UnityPy.enums import TextureFormat
from UnityPy.export.Texture2DConverter import parse_image_data


def save_preview(out, data, suffix):
    digest = hashlib.sha256(data).hexdigest()
    name = f"previews/{digest[:24]}.{suffix}"
    path = out / name
    if not path.exists():
        path.write_bytes(data)
    return name


def picture(out, image):
    thumb = image.convert("RGBA")
    thumb.thumbnail((320, 220), Image.Resampling.LANCZOS)
    buffer = io.BytesIO()
    thumb.save(buffer, "WEBP", quality=82, method=3, exact=True)
    return save_preview(out, buffer.getvalue(), "webp")


def clipped_audio(out, clip):
    wav = next(iter(clip.samples.values()), None)
    if not wav:
        return {}
    with wave.open(io.BytesIO(wav)) as reader:
        if reader.getsampwidth() != 2:
            return {}
        rate = reader.getframerate()
        channels = reader.getnchannels()
        frames = reader.readframes(rate * 5)
    pcm = array.array("h", frames)
    if sys.byteorder != "little":
        pcm.byteswap()
    stride = max(1, rate // 12000)
    mono = pcm[::channels * stride]
    if not mono:
        return {}
    plot = Image.new("RGB", (320, 144), "#183b34")
    pen = ImageDraw.Draw(plot)
    peak = max(1, max(abs(x) for x in mono))
    for x in range(2, 319, 3):
        sample = mono[(x - 2) * len(mono) // 320:(x + 1) * len(mono) // 320]
        height = max(1, max((abs(v) for v in sample), default=0) * 57 // peak)
        pen.line((x, 72 - height, x, 72 + height), fill="#a9dfb7", width=2)
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as writer:
        writer.setparams((1, 2, round(rate / stride), 0, "NONE", "not compressed"))
        if sys.byteorder != "little":
            mono.byteswap()
        writer.writeframes(mono.tobytes())
    return {"preview": picture(out, plot), "audio": save_preview(out, buffer.getvalue(), "wav")}


RGB_FORMATS = {"RGBA32": 4, "RGB24": 3, "RGBA4444": 2, "RGB565": 2}


def rgb565_values(bits, shift, channel):
    codes = range(1 << bits)
    raw = b"".join((v << shift).to_bytes(2, "little") for v in codes)
    decoded = Image.frombytes("RGB", (len(codes), 1), raw, "raw", "BGR;16")
    return {value: index for index, value in enumerate(decoded.getchannel(channel).tobytes())}


# Use the same RGB565 decoder as UnityPy for exact candidate admission and encoding.
RGB565_CODES = (rgb565_values(5, 11, "R"), rgb565_values(6, 5, "G"), rgb565_values(5, 0, "B"))
RGBA4_VALUES = frozenset(code * 17 for code in range(16))


def representable(histogram, values):
    return all(count == 0 or value in values for value, count in enumerate(histogram))


def review_texture(image, fmt, mip_count, payload_bytes):
    width, height = image.size
    pixels = width * height
    if mip_count != 1 or fmt not in RGB_FORMATS or payload_bytes != pixels * RGB_FORMATS[fmt]:
        return None
    rgba = image.convert("RGBA")
    histogram = rgba.histogram()
    channels = [histogram[i:i + 256] for i in range(0, 1024, 256)]
    opaque = channels[3][255] == pixels
    exact = {
        "RGBA32": True,
        "RGB24": opaque,
        "RGBA4444": all(representable(channel, RGBA4_VALUES) for channel in channels),
        "RGB565": opaque and all(representable(channel, codes) for channel, codes in zip(channels, RGB565_CODES)),
    }
    # The existing bytes already establish an exact encoding of their decoded colors.
    exact[fmt] = True
    winner = min((name for name in exact if exact[name]), key=lambda name: RGB_FORMATS[name])
    best = pixels * RGB_FORMATS[winner]
    return {"policy": "single-mip-exact-rgba8-v1", "current": fmt, "texelBytes": payload_bytes,
            "smallestBytes": best, "smallestFormat": winner, "checked": payload_bytes == best,
            "exactFormats": [name for name in RGB_FORMATS if exact[name]],
            "rgbaSha256": hashlib.sha256(rgba.tobytes()).hexdigest()}


def encode_candidate(out, image, texture, review):
    fmt = review["smallestFormat"]
    flipped = image.convert("RGBA").transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    if fmt == "RGB24":
        encoded = flipped.convert("RGB").tobytes()
    else:
        words = array.array("H")
        raw = flipped.tobytes()
        for i in range(0, len(raw), 4):
            red, green, blue, alpha = raw[i:i + 4]
            if fmt == "RGB565":
                words.append((RGB565_CODES[0][red] << 11) | (RGB565_CODES[1][green] << 5) | RGB565_CODES[2][blue])
            else:
                words.append(((red >> 4) << 12) | ((green >> 4) << 8) | ((blue >> 4) << 4) | (alpha >> 4))
        if sys.byteorder != "little":
            words.byteswap()
        encoded = words.tobytes()
    reader = texture.object_reader
    target = (reader.version, reader.platform, texture.m_PlatformBlob)
    decoded = parse_image_data(encoded, image.width, image.height, TextureFormat[fmt], *target)
    if (len(encoded) != review["smallestBytes"] or
            hashlib.sha256(decoded.convert("RGBA").tobytes()).hexdigest() != review["rgbaSha256"]):
        raise ValueError("Smaller candidate failed the target texture decoder")
    digest = hashlib.sha256(encoded).hexdigest()
    name = f"candidates/{digest}.{fmt}.bin"
    review.update(candidateSha256=digest, decodedPixelsMatched=True)
    if out is not None:
        (out / "candidates").mkdir(exist_ok=True)
        (out / name).write_bytes(encoded)
        review["candidate"] = name


def texture_fields(out, texture):
    width, height = texture.m_Width, texture.m_Height
    fields = {"width": width, "height": height, "mips": texture.m_MipCount}
    try:
        fields["format"] = TextureFormat(texture.m_TextureFormat).name
    except ValueError:
        fields["format"] = str(texture.m_TextureFormat)
    if width == 0 and height == 0 and texture.m_CompleteImageSize == 0:
        fields["previewStatus"] = "No image payload in this build"
        return fields
    if out is None:
        texels = texture.get_image_data()
        if texels:
            fields.update(texelSha256=hashlib.sha256(texels).hexdigest(), texelBytes=len(texels))
        if fields["format"] not in RGB_FORMATS or texture.m_MipCount != 1:
            return fields
    image = texture.image
    if image.size != (width, height):
        raise ValueError("Decoded image dimensions differ from the serialized texture")
    if out is not None:
        fields["preview"] = picture(out, image)
    review = review_texture(image, fields["format"], texture.m_MipCount, texture.m_CompleteImageSize)
    if review:
        if not review["checked"]:
            encode_candidate(out, image, texture, review)
        fields["optimization"] = review
    return fields


def loose_picture(out, data):
    with Image.open(io.BytesIO(data)) as src:
        fields = {"width": src.width, "height": src.height}
        if out is not None:
            fields["preview"] = picture(out, ImageOps.exif_transpose(src))
        return fields
