"""Small encoded fixtures and exact numeric assertions. Never modify task images."""
import base64
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

SCRIPTS = Path(__file__).resolve().parents[1] / "design/scripts"
sys.path.insert(0, str(SCRIPTS))
from pixels import PNG, audit, changes, inspect_file, png

WEBP = base64.b64decode("UklGRiIAAABXRUJQVlA4IBYAAAAwAQCdASoBAAEADsD+JaQAA3AAAAAA")
JPEG = base64.b64decode(
    "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAP//////////////////////////////////////////////////////////////////////////////////////"
    "2wBDAf//////////////////////////////////////////////////////////////////////////////////////"
    "wAARCAABAAEDASIAAhEBAxEB/8QAFQABAQAAAAAAAAAAAAAAAAAAAAf/xAAUEAEAAAAAAAAAAAAAAAAAAAAA"
    "/8QAFAEBAAAAAAAAAAAAAAAAAAAAAP/EABQRAQAAAAAAAAAAAAAAAAAAAAD/2gAMAwEAAhEDEQA/AL+AD//Z")


def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))


def fixture(raw=b"\x00\0\0\0\xff\xff\xff", w=2, h=1, color=2):
    head = struct.pack(">IIBBBBB", w, h, 8, color, 0, 0, 0)
    return PNG + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


class PixelTests(unittest.TestCase):
    def test_filters(self):
        for index, values in enumerate(((20, 40), (20, 20), (10, 10), (15, 15), (10, 10))):
            raw = bytes([0, 10, 10, 10, 30, 30, 30, index] + [values[0]]*3 + [values[1]]*3)
            image = png(fixture(raw, h=2))
            self.assertEqual(image.rows[1], bytes([20]*3 + [40]*3))

    def test_corrupt_or_unsupported_file(self):
        data = fixture()
        for payload in (data, JPEG, WEBP):
            inspect_file(payload)
            with self.assertRaises(ValueError):
                inspect_file(payload[:-1])
        for payload in (data+b"x", data[:30]+b"X"+data[31:], fixture(b"\5"+bytes(6)),
                        fixture(bytes(9000)), fixture(w=0), fixture(w=65535, h=65535),
                        fixture(color=3), PNG+bytes(50), b"\xff\xd8\xff"+bytes(17)+b"\xff\xd9",
                        b"RIFF"+bytes(4)+b"WEBP"):
            with self.assertRaises(ValueError):
                inspect_file(payload)

    def test_palette_contrast_and_reference(self):
        a, b = [0,0,1,1], [1,0,2,1]
        image = png(fixture())
        result = audit(image, {"samples":{"ink":a, "paper":b}, "contrast":["ink","paper"],
                               "reference":{"ink":b}}, image)
        self.assertEqual(result["contrast"], 21)
        self.assertEqual(result["samples"]["ink"]["delta_rgb"], [-255]*3)
        self.assertEqual(audit(image, {})["samples"]["full"]["top"][0], {"color":"#000000","share":.5})
        transparent = png(fixture(bytes(5), 1, color=6))
        with self.assertRaises(ValueError):
            audit(transparent, {})

    def test_clip_overlap_alpha_and_unaligned(self):
        before = png(fixture(bytes(13), 3, color=6))
        after = png(fixture(bytes(4)+b"\x01"+bytes(8), 3, color=6))
        edit = [[0,0,1,1], [0,0,2,1]]
        delta = changes(before, after, edit)
        self.assertEqual((delta["inside_pixels"],delta["inside_changed"],delta["result"]), (2,1,"confined"))
        self.assertEqual(changes(before, before, edit)["result"], "unchanged")
        self.assertEqual(changes(before, after, [[1,0,2,1]])["first_outside"], [0,0])
        for bad in ([], [[1,0,4,1]], [[0,0,3,1]], [[True,0,2,1]], [[1,0,1,1]]):
            with self.assertRaises(ValueError):
                changes(before, after, bad)
        with self.assertRaises(ValueError):
            changes(before, png(fixture()), edit)

    def test_cli_exit_codes_and_source_preservation(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            old, new, plan = (root/k for k in ("old.png","new.png","case.json"))
            old.write_bytes(fixture())
            new.write_bytes(fixture(b"\0\0\0\0\xff\xff\xfe"))
            for box, code in (([0,0,1,1],1), ([1,0,2,1],0), ([0,0,2,1],2)):
                plan.write_text(json.dumps({"edit":[box]}))
                p = subprocess.run([sys.executable, "-B", SCRIPTS/"pixels.py", new,
                                    "--before", old, "--plan", plan], cwd=d, capture_output=True)
                self.assertEqual(p.returncode, code, p.stderr)
            self.assertEqual(old.read_bytes(), fixture())
            self.assertEqual(new.read_bytes(), fixture(b"\0\0\0\0\xff\xff\xfe"))
