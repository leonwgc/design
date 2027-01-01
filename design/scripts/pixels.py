"""Read-only PNG measurements and local delivery checks. No image output."""
import argparse
from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
import struct
import zlib

if __package__:
    from .review import load_record
else:
    from review import load_record

PNG = b"\x89PNG\r\n\x1a\n"
LIMIT = 64 * 1024 * 1024


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read_bytes(path):
    require(not path.is_symlink() and path.is_file(), "Expected a regular image file")
    with path.open("rb") as f:
        data = f.read(LIMIT + 1)
    require(len(data) <= LIMIT, "File exceeds 64 MiB")
    return data


@dataclass
class Image:
    width: int
    height: int
    channels: int
    rows: list


def paeth(a, b, c):
    x, y, z = abs(b - c), abs(a - c), abs(a + b - 2 * c)
    return a if x <= y and x <= z else b if y <= z else c


def unpack(raw, stride, channels):
    rows = []
    prev = bytes(stride)
    for i in range(0, len(raw), stride + 1):
        kind = raw[i]
        row = bytearray(raw[i+1:i+1+stride])
        if kind:
            for j in range(stride):
                left = row[j-channels] if j >= channels else 0
                up = prev[j]
                if kind == 1:
                    pred = left
                elif kind == 2:
                    pred = up
                elif kind == 3:
                    pred = (left + up) // 2
                else:
                    pred = paeth(left, up, prev[j-channels] if j >= channels else 0)
                row[j] = (row[j] + pred) & 255
        rows.append(row)
        prev = row
    return rows


def png(data, decode=True):
    require(data.startswith(PNG), "Expected PNG")
    offset, packed, ended, closed = 8, bytearray(), False, False
    width = None
    while offset < len(data):
        require(offset + 12 <= len(data), "Short PNG chunk")
        length, kind = struct.unpack_from(">I4s", data, offset)
        start, end = offset + 8, offset + 8 + length
        require(end + 4 <= len(data), "Truncated PNG")
        crc = struct.unpack_from(">I", data, end)[0]
        require(crc == zlib.crc32(memoryview(data)[start-4:end]), "Bad PNG checksum")
        part = memoryview(data)[start:end]
        offset = end + 4
        if width is None:
            require(kind == b"IHDR" and length == 13, "Expected IHDR")
            width, height, depth, color, comp, filt, inter = struct.unpack(">IIBBBBB", part)
            require(0 < width <= 65535 and 0 < height <= 65535 and width * height <= 16000000,
                    "Invalid dimensions or over 16 MP")
            require(depth == 8 and color in (2, 6) and not (comp or filt or inter),
                    "Use non-interlaced 8-bit RGB or RGBA")
            channels = 3 if color == 2 else 4
        elif kind == b"IDAT":
            require(not closed, "Discontinuous image data")
            packed.extend(part)
        elif kind == b"IEND":
            require(length == 0 and offset == len(data), "Invalid PNG end")
            ended = True
            break
        else:
            require(kind not in (b"tRNS", b"acTL", b"fcTL", b"fdAT") and
                    (kind[0] & 32 or kind == b"PLTE"), "Unsupported PNG chunk")
            closed = bool(packed)
    require(ended and packed, "Missing PNG data or end")
    stride = width * channels
    expected = (stride + 1) * height
    stream = zlib.decompressobj()
    try:
        raw = stream.decompress(packed, expected + 1)
    except zlib.error as exc:
        raise ValueError("Corrupt PNG stream") from exc
    require(stream.eof and not stream.unused_data and len(raw) == expected, "Invalid pixel length")
    require(max(raw[::stride+1]) <= 4, "Invalid PNG filter")
    return Image(width, height, channels, unpack(raw, stride, channels) if decode else [])


def inspect_file(data):
    """Check PNG scanlines, JPEG frame/scan markers or static WebP chunk bounds."""
    if data.startswith(PNG):
        png(data, False)
    elif data.startswith(b"\xff\xd8\xff"):
        require(data.endswith(b"\xff\xd9"), "Missing JPEG end")
        i, frame = 2, False
        while i < len(data) - 2:
            require(data[i] == 255, "Missing JPEG marker")
            while i < len(data) and data[i] == 255:
                i += 1
            require(i + 3 <= len(data), "Short JPEG segment")
            marker = data[i]
            size = int.from_bytes(data[i+1:i+3], "big")
            require(size >= 2 and i + 1 + size < len(data)-2, "Invalid JPEG segment")
            if marker in (192, 193, 194):
                require(size >= 11 and all(struct.unpack_from(">HH", data, i+4)), "Bad JPEG frame")
                frame = True
            if marker == 218:
                require(frame and size >= 8, "Missing JPEG frame or scan")
                return
            i += 1 + size
        raise ValueError("Missing JPEG scan")
    else:
        require(data[:4] == b"RIFF" and data[8:12] == b"WEBP" and
                int.from_bytes(data[4:8], "little") == len(data)-8, "Invalid WebP size or type")
        i, found = 12, False
        while i < len(data):
            require(i + 8 <= len(data), "Short WebP chunk")
            kind, size = struct.unpack_from("<4sI", data, i)
            i += 8
            require(i + size + size % 2 <= len(data), "Short WebP data")
            if kind in (b"VP8 ", b"VP8L"):
                require(not found and (size > 10 and data[i+3:i+6] == b"\x9d\x01\x2a"
                        if kind == b"VP8 " else size > 5 and data[i] == 47), "Invalid WebP frame")
                found = True
            i += size + size % 2
        require(found, "Missing WebP frame")


def rect(image, box):
    require(isinstance(box, list) and len(box) == 4 and all(type(n) is int for n in box)
            and 0 <= box[0] < box[2] <= image.width and 0 <= box[1] < box[3] <= image.height,
            "Expected [left, top, right, bottom] inside image")
    return box


def measure(image, box):
    x0, y0, x1, y1 = rect(image, box)
    c = image.channels
    counts = Counter()
    sums = {}
    for row in image.rows[y0:y1]:
        for i in range(x0*c, x1*c, c):
            if c == 4 and row[i+3] != 255:
                continue
            r, g, b = row[i:i+3]
            key = (r >> 5, g >> 5, b >> 5)
            counts[key] += 1
            if key not in sums:
                sums[key] = [0, 0, 0]
            bucket = sums[key]
            bucket[0] += r
            bucket[1] += g
            bucket[2] += b
    total = sum(counts.values())
    require(total, "No opaque samples")
    top = []
    for key, count in counts.most_common(5):
        rgb = tuple(round(n/count) for n in sums[key])
        top.append({"color": "#%02X%02X%02X" % rgb, "share": round(count/total, 6)})
    return {"opaque": total, "ignored": (x1-x0)*(y1-y0)-total, "top": top,
            "mean": [round(sum(v)/total, 2) for v in zip(*sums.values())]}


def light(rgb):
    def linear(n):
        n /= 255
        return n / 12.92 if n <= 0.04045 else ((n + 0.055) / 1.055) ** 2.4
    return sum(w * linear(n) for w, n in zip((0.2126, 0.7152, 0.0722), rgb))


def changes(before, after, boxes):
    require((before.width, before.height, before.channels) ==
            (after.width, after.height, after.channels), "Images must have matching size and channels")
    require(isinstance(boxes, list) and 0 < len(boxes) <= 64, "Expected 1 to 64 edit rectangles")
    for box in boxes:
        rect(before, box)
    c, w = before.channels, before.width
    inside = outside = pixels = 0
    first = None
    for y, (a, b) in enumerate(zip(before.rows, after.rows)):
        mask = bytearray(w)
        for l, t, r, bot in boxes:
            if t <= y < bot:
                mask[l:r] = bytes([1]) * (r-l)
        pixels += mask.count(1)
        if a == b:
            continue
        for x in range(w):
            i = x*c
            if a[i:i+c] != b[i:i+c]:
                if mask[x]:
                    inside += 1
                else:
                    outside += 1
                    if first is None:
                        first = [x, y]
    require(pixels < w * before.height, "No area left to protect")
    return {"inside_pixels": pixels, "inside_changed": inside, "first_outside": first,
            "outside_pixels": w * before.height - pixels, "outside_changed": outside,
            "result": "outside_changed" if outside else "unchanged" if not inside else "confined"}


def audit(image, plan, before=None):
    require(isinstance(plan, dict) and not set(plan) - {"edit", "samples", "contrast", "reference"},
            "Unexpected inspection fields")
    out = {"size": [image.width, image.height], "channels": image.channels}
    if "edit" in plan or "reference" in plan:
        require(before is not None, "Missing --before")
    else:
        require(before is None, "Specify edit or reference for --before")
    if "edit" in plan:
        out["diff"] = changes(before, image, plan["edit"])
    samples = plan.get("samples", {})
    require(isinstance(samples, dict) and all(k.strip() for k in samples), "Expected named samples")
    if not samples:
        samples = {"full": [0, 0, image.width, image.height]}
    out["samples"] = stats = {k: measure(image, v) for k, v in samples.items()}
    if "reference" in plan:
        refs = plan["reference"]
        require(isinstance(refs, dict) and refs and refs.keys() <= stats.keys(), "Unknown sample")
        for key, box in refs.items():
            source = measure(before, box)
            stats[key]["reference"] = source
            stats[key]["delta_rgb"] = [round(a-b, 2) for a, b in zip(stats[key]["mean"], source["mean"])]
    if "contrast" in plan:
        pair = plan["contrast"]
        require(isinstance(pair, list) and len(pair) == 2 and all(
            isinstance(k, str) and k in stats for k in pair) and pair[0] != pair[1], "Expected two sample names")
        low, high = sorted(light(stats[k]["mean"]) for k in pair)
        out["contrast"] = round((high + .05) / (low + .05), 3)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--before", type=Path)
    args = parser.parse_args()
    try:
        plan = load_record(args.plan) if args.plan else {}
        report = audit(png(read_bytes(args.image)), plan,
                       png(read_bytes(args.before)) if args.before else None)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int("diff" in report and report["diff"]["result"] != "confined")


if __name__ == "__main__":
    raise SystemExit(main())
