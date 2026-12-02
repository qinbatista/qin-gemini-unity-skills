"""Check one control against the alpha mask of its active display or window."""

import argparse
from pathlib import Path

from PIL import Image


def rectangle(value):
    try:
        x, y, width, height = map(int, value.split(","))
    except ValueError as error:
        raise argparse.ArgumentTypeError("Use x,y,width,height in capture pixels.") from error
    if width <= 0 or height <= 0:
        raise argparse.ArgumentTypeError("Width and height must be positive.")
    return x, y, x + width, y + height


def clearance(mask, box):
    left, top, right, bottom = box
    maximum = min(left, top, mask.width - right, mask.height - bottom)
    if maximum < 0 or mask.crop(box).getextrema()[0] < 255:
        return -1
    low, high = 0, maximum
    while low < high:
        gap = (low + high + 1) // 2
        expanded = left - gap, top - gap, right + gap, bottom + gap
        if mask.crop(expanded).getextrema()[0] == 255:
            low = gap
        else:
            high = gap - 1
    return low


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--paint", required=True, type=rectangle)
    parser.add_argument("--hit", required=True, type=rectangle)
    parser.add_argument("--gap", required=True, type=int, help="Required positive gutter in capture pixels")
    args = parser.parse_args()
    if args.gap <= 0:
        parser.error("Choose a positive gutter.")
    with Image.open(args.capture) as capture:
        if "A" not in capture.getbands():
            parser.error("An active display or window alpha mask is required.")
        mask = capture.getchannel("A")
    if mask.getextrema() != (0, 255):
        parser.error("The mask must contain both hidden and fully visible pixels.")
    paint = clearance(mask, args.paint)
    hit = clearance(mask, args.hit)
    print(f"Paint clearance {paint}px, hit clearance {hit}px, required {args.gap}px")
    return int(min(paint, hit) < args.gap)


if __name__ == "__main__":
    raise SystemExit(main())
