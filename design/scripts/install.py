"""Offline installer for the design ZIP, using the Python 3.9+ standard library."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import zipfile

DOCS = ("安装说明.txt", "使用教程.md", "常用生图指令.md", "版本说明.md")
MANIFEST = "design/MANIFEST.json"
NEEDED = {"SKILL.md", "README.md", "VERSION", "agents/openai.yaml", "scripts/install.py",
          "scripts/find_board.py", "scripts/review.py", "references/boards.tsv",
          "references/features.tsv", "references/profiles.md", "references/review.md"}
# Digest of the unmodified 13-file skill from the previous repository ZIP (e8eb14c).
LEGACY = "3c542228c29f4f29cbbb2641d0ac7b5fc96762a961c1c1c4931f9e7c1d5e7f70"
LIMIT = 16 * 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def version(raw):
    v = raw.decode("utf-8").strip()
    require(re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", v), "版本号异常")
    return tuple(map(int, v.split(".")))


def valid_name(name):
    if name in DOCS:
        return True
    parts = name.split("/")
    if parts[0] != "design" or len(parts) not in (2, 3):
        return False
    if len(parts) == 3 and parts[1] not in ("agents", "scripts", "references"):
        return False
    if len(parts) == 2:
        return parts[1] in {"SKILL.md", "README.md", "VERSION", "MANIFEST.json", "why.md", "updates.md"}
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}\.(md|tsv|py|yaml)", parts[-1]):
        return False
    return not re.match(r"(con|prn|aux|nul|com[0-9]|lpt[0-9])\.", parts[-1])


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "清单键重复")
    return obj


def validate(payload, docs=None):
    require(NEEDED.issubset(payload), "Skill 不完整")
    require("MANIFEST.json" in payload, "缺少清单")
    meta = json.loads(payload["MANIFEST.json"].decode("utf-8"), object_pairs_hook=unique)
    require(isinstance(meta, dict) and meta.get("name") == "design", "清单身份错误")
    number = version(payload["VERSION"])
    if number >= (2, 1, 0):
        require({"scripts/update.py", "updates.md"} <= payload.keys(), "缺少版本工具")
    if number >= (2, 2, 0):
        require({"references/revisions.md", "references/creative-direction.md",
                 "references/product-fidelity.md", "references/failure-cases.md"} <= payload.keys(),
                "缺少改稿或验收指南")
    if number >= (2, 3, 0):
        require({"references/merchandising.md", "references/strategy.md",
                 "references/seasonal.md", "references/production.md",
                 "scripts/batch.py", "scripts/viewport.py"} <= payload.keys(),
                "缺少电商策划指南或批量与展示检查工具")
    if number >= (2, 4, 0):
        require({"references/ideas.tsv", "references/seasonal.md", "references/comparison.md",
                 "scripts/ideas.py", "scripts/compare.py"} <= payload.keys(),
                "缺少创意库或对照检查工具")
    if number >= (2, 5, 0):
        require({"references/refinement.md", "references/measurements.md",
                 "scripts/pixels.py"} <= payload.keys(), "缺少精修或像素检查资源")
    if number >= (2, 6, 0):
        require("references/selection.md" in payload, "缺少候选复评指南")
    require(meta.get("version") == ".".join(map(str, number)), "版本不符")
    expected = {k: digest(v) for k, v in payload.items() if k != "MANIFEST.json"}
    require(meta.get("files") == expected, "文件有本地改动或校验失败，保留原状")
    if docs is not None:
        require(set(docs) == set(DOCS) and all(docs.values()), "交付说明不完整")
        require(meta.get("docs") == {k: digest(v) for k, v in docs.items()}, "说明校验失败")
        require(docs["版本说明.md"].decode("utf-8").splitlines()[0] ==
                "# design " + meta["version"], "版本说明不匹配")
    text = payload["SKILL.md"].decode("utf-8")
    require(text.startswith("---\nname: design\n") and "\n---\n" in text[4:], "入口身份不符")
    require("$design" in payload["agents/openai.yaml"].decode("utf-8"), "调用名不符")
    return number


def read_package(path):
    require(path.is_file() and path.stat().st_size <= LIMIT, "压缩包非文件或过大")
    data, seen = {}, set()
    with zipfile.ZipFile(path) as z:
        infos = z.infolist()
        require(len(infos) <= 200 and sum(i.file_size for i in infos) <= LIMIT, "解压限制")
        for item in infos:
            name = item.orig_filename
            require(name == item.filename and valid_name(name), "压缩包路径异常")
            require(name.casefold() not in seen, "压缩包重名")
            seen.add(name.casefold())
            kind = stat.S_IFMT(item.external_attr >> 16)
            require(kind in (0, stat.S_IFREG) and not item.flag_bits & 1, "拒绝链接或加密文件")
            data[name] = z.read(item)
    docs = {k: data[k] for k in DOCS if k in data}
    files = {k[7:]: v for k, v in data.items() if k.startswith("design/")}
    validate(files, docs)
    return files, docs


def guard(path):
    require(path.is_absolute() and ".." not in path.parts, "需要绝对路径")
    for part in (*reversed(path.parents), path):
        try:
            st = part.lstat()
        except FileNotFoundError:
            continue
        require(not stat.S_ISLNK(st.st_mode) and
                not getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
                "目标路径含链接或重解析点，请先核对 " + str(part))


def snapshot(folder):
    guard(folder)
    require(folder.is_dir(), "现有入口类型异常")
    data = {}
    for path in folder.rglob("*"):
        guard(path)
        rel = path.relative_to(folder).as_posix()
        if path.is_dir():
            require(rel in ("agents", "references", "scripts"), "发现本地子目录，保留原状")
            continue
        require(path.is_file() and path.stat().st_size <= LIMIT and valid_name("design/" + rel),
                "发现额外文件或文件异常，保留原状")
        data[rel] = path.read_bytes()
    return data


def check_entries(target, roots):
    for root in roots:
        guard(root)
        if not root.exists():
            continue
        require(root.is_dir(), "Skill 根目录类型异常")
        for child in root.iterdir():
            if child == target:
                continue
            require(child.name.casefold() not in ("design", "ecommerce-image"),
                    "已有同名或历史入口，请先核对 " + str(child))
            if not child.is_dir():
                continue
            for entry in child.rglob("SKILL.md"):
                require(entry.is_file(), "无法核对已有入口 " + str(entry))
                with entry.open("rb") as src:
                    header = src.read(4096).decode("utf-8-sig", "ignore").split("\n---", 1)[0]
                require(not re.search(r"""(?im)^name:\s*['"]?(design|ecommerce-image)['"]?\s*(?:#.*)?$""",
                                      header), "存在重复或历史入口 " + str(entry))


def restore_check(target, data):
    require(snapshot(target) == data, "安装后文件核验失败")
    validate(data)


def install(path, home, agents, apply=False):
    data, _ = read_package(path)
    number = version(data["VERSION"])
    label = ".".join(map(str, number))
    target = home / "skills" / "design"
    guard(target)
    roots = {target.parent, agents}
    default = Path.home() / ".codex"
    if agents == Path.home() / ".agents" / "skills" and home != default:
        roots.add(default / "skills")
    check_entries(target, roots)
    msg = f"design {label} · {target}"
    old = snapshot(target) if target.exists() else None
    if old is not None:
        if old == data:
            return "已一致，跳过 " + msg
        if "MANIFEST.json" in old:
            previous = validate(old)
            require(previous < number, "拒绝降级或同版本不同内容，保留原状")
        else:
            hashes = {k: digest(v) for k, v in old.items()}
            require(digest(json.dumps(hashes, sort_keys=True).encode()) == LEGACY,
                    "无法确认旧版或存在本地修改，保留原状")
    action = "升级" if old is not None else "首装"
    if not apply:
        return "校验通过，拟" + action + " " + msg
    backup_root = home / "design-backups"
    guard(backup_root)
    require(not any(root == backup_root or root in backup_root.parents for root in roots),
            "备份不能在 Skill 扫描目录中")
    backup_root.mkdir(parents=True, exist_ok=True, mode=0o700)
    target.parent.mkdir(parents=True, exist_ok=True)
    lock = backup_root / ".install-lock"
    lock.mkdir()
    try:
        with tempfile.TemporaryDirectory(dir=backup_root) as tmp:
            stage = Path(tmp) / "candidate"
            for name, raw in data.items():
                out = stage / name
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(raw)
            require(snapshot(stage) == data, "预备文件校验失败")
            guard(target)
            check_entries(target, roots)
            require((snapshot(target) if target.exists() else None) == old, "安装期间目标已变化")
            backup = None
            if old is not None:
                backup = Path(tempfile.mkdtemp(prefix="previous-", dir=backup_root)) / "design"
                target.rename(backup)
            moved = False
            try:
                if backup:
                    require(snapshot(backup) == old, "备份校验失败")
                require(not os.path.lexists(target), "目标已被占用")
                stage.rename(target)
                moved = True
                restore_check(target, data)
            except BaseException:
                if moved:
                    target.rename(stage)
                if backup:
                    require(not os.path.lexists(target), "并发变化，备份保存在 " + str(backup))
                    backup.rename(target)
                    require(snapshot(target) == old, "恢复未通过核验")
                raise
            return action + "成功 " + msg + (f" · 旧版备份 {backup}" if backup else "")
    finally:
        lock.rmdir()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip", type=Path)
    parser.add_argument("--install", action="store_true", help="确认安装，默认仅检查")
    args = parser.parse_args()
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").expanduser()
    try:
        print(install(args.zip, home, Path.home() / ".agents" / "skills", args.install))
    except (ValueError, OSError, zipfile.BadZipFile, RuntimeError) as exc:
        parser.exit(1, f"未完成安装，请核对原因和备份。{exc}\n")
    print("安装后可在下一轮或新对话说「只写一条商品主图提示词，不要生成图片」。")


if __name__ == "__main__":
    main()
