"""Build the complete offline design release from this repository, then verify it."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "design" / "scripts"))
from install import DOCS, MANIFEST, digest, guard, read_package, require, valid_name, version

OLD_ARCHIVE = "a1adf5e2b1cda59c3e80df9436f44ee08d6ac37b1975e7f85f14e6916288c911"


def contents(root):
    source = root / "design"
    files = {}
    for p in sorted(source.rglob("*")):
        rel = p.relative_to(root).as_posix()
        require(not p.is_symlink(), "不收录链接 " + rel)
        if p.is_dir() or "__pycache__" in p.parts or p.name == ".DS_Store":
            continue
        require(p.is_file() and valid_name(rel) and rel != MANIFEST, "请确认文件 " + rel)
        files[rel] = p.read_bytes()
    docs = {}
    for name in DOCS:
        p = root / "distribution" / name
        require(p.is_file() and not p.is_symlink(), "说明缺失或为链接 " + name)
        docs[name] = p.read_bytes()
    number = ".".join(map(str, version(files["design/VERSION"])))
    meta = {"name": "design", "version": number,
            "files": {k[7:]: digest(v) for k, v in files.items()},
            "docs": {k: digest(v) for k, v in docs.items()}}
    files[MANIFEST] = (json.dumps(meta, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode()
    return {**docs, **files}


def verify(path, expected):
    payload, docs = read_package(path)
    files = {**docs, **{"design/" + k: v for k, v in payload.items()}}
    require(files == expected, "与源文件不一致")
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        for name, raw in files.items():
            p = root / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(raw)
        actual = {p.relative_to(root).as_posix(): p.read_bytes()
                  for p in root.rglob("*") if p.is_file()}
        require(actual == expected, "解压回读不一致")
    return digest(path.read_bytes())


def build(path, files):
    with zipfile.ZipFile(path, "x") as z:
        for name, raw in files.items():
            entry = zipfile.ZipInfo(name, (2020, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            z.writestr(entry, raw, compress_type=zipfile.ZIP_STORED)
    return verify(path, files)


def publish(package, files, desktop, backups):
    target = desktop / "design.zip"
    guard(target)
    guard(backups)
    require(desktop.is_dir() and backups != desktop and desktop not in backups.parents,
            "桌面目录无效或备份位置在桌面内")
    require(not target.exists() or target.is_file(), "目标类型异常")
    backup = None
    before = None
    if target.exists():
        before = digest(target.read_bytes())
        if before == digest(package.read_bytes()):
            verify(target, files)
            return "已一致，跳过"
        if before != OLD_ARCHIVE:
            old, _ = read_package(target)
            require(version(old["VERSION"]) < version(files["design/VERSION"]),
                    "禁止同版本异内容覆盖或降级，请先核对版本")
        backups.mkdir(parents=True, exist_ok=True, mode=0o700)
        backup = Path(tempfile.mkdtemp(prefix="previous-", dir=backups)) / "design.zip"
        shutil.copyfile(target, backup)
        require(digest(backup.read_bytes()) == before, "备份核对失败")
    with tempfile.TemporaryDirectory(dir=desktop, prefix=".design-") as d:
        item = Path(d) / "design.zip"
        shutil.copyfile(package, item)
        checksum = verify(item, files)
        guard(target)
        require((digest(target.read_bytes()) if target.exists() else None) == before, "桌面包已变化")
        os.replace(item, target)
        try:
            require(verify(target, files) == checksum, "桌面副本校验失败")
        except BaseException:
            if backup:
                shutil.copyfile(backup, item)
                os.replace(item, target)
            else:
                target.rename(item)
            raise
    return f"已验证 {target} · 备份 {backup or '无需备份'}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--desktop", type=Path, default=Path.home() / "Desktop")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true")
    group.add_argument("--pin", action="store_true", help="生成待审查的版本摘要，不发布")
    args = parser.parse_args()
    for command in (["tests/check.py"], ["-m", "unittest", "discover", "-s", "tests"]):
        subprocess.run([sys.executable, "-B", *command], cwd=ROOT, check=True)
    with tempfile.TemporaryDirectory() as d:
        files = contents(ROOT)
        package = Path(d) / "design.zip"
        checksum = build(package, files)
        print("design", files["design/VERSION"].decode().strip(), len(files), "files", checksum)
        pin = {"repository_id": 1519066480, "version": files["design/VERSION"].decode().strip(),
               "file": "design.zip", "sha256": checksum,
               "manifest_sha256": digest(files[MANIFEST])}
        record = ROOT / "release.json"
        if args.pin:
            record.write_bytes((json.dumps(pin, indent=2) + "\n").encode())
            return
        require(json.loads(record.read_bytes()) == pin, "版本或发行摘要与源文件不一致")
        if not args.check:
            print(publish(package, files, args.desktop.expanduser(),
                          Path.home() / "Documents" / "design-release-backups"))


if __name__ == "__main__":
    main()
