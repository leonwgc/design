"""Anonymous stable-release checks for the single official design repository."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.error import URLError
from urllib.parse import urlsplit
import urllib.request
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from install import (LIMIT, digest, guard, install, read_package, require,
                     snapshot, unique, validate, version)

REPO = "leonwgc/design"
ID = 1519066480
API = "https://api.github.com/repos/" + REPO
SITE = "https://github.com/" + REPO
RAW = "https://raw.githubusercontent.com/" + REPO
CDN = {"release-assets.githubusercontent.com", "objects.githubusercontent.com"}


class Redirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        location = urlsplit(newurl)
        require((req.full_url.startswith(SITE + "/releases/download/") or
                 urlsplit(req.full_url).netloc in CDN) and
                location.scheme == "https" and location.netloc in CDN,
                "非官方资源跳转，停止")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url, limit=512 * 1024):
    request = urllib.request.Request(url, headers={"User-Agent": "design-release-check"})
    with urllib.request.build_opener(Redirects()).open(request, timeout=20) as response:
        require(response.status == 200, "官方资源不可读取")
        data = response.read(limit + 1)
    require(0 < len(data) <= limit, "响应大小异常")
    return data


def metadata(url):
    value = json.loads(fetch(url), object_pairs_hook=unique)
    require(isinstance(value, dict), "发布元数据无效")
    return value


def latest():
    repo = metadata(API)
    require(repo.get("id") == ID and repo.get("full_name") == REPO and repo.get("private") is False,
            "官方仓库身份不符或非公开")
    info = metadata(API + "/releases/latest")
    tag = info.get("tag_name", "")
    require(isinstance(tag, str) and tag.startswith("v") and info.get("draft") is False
            and info.get("prerelease") is False and info.get("published_at"), "未找到正式发布")
    number = version(tag[1:].encode())
    require(tag == "v" + ".".join(map(str, number)), "非正式标签")
    assets = info.get("assets")
    require(isinstance(assets, list) and len(assets) == 1 and isinstance(assets[0], dict),
            "发布附件数量错误")
    item = assets[0]
    url = f"{SITE}/releases/download/{tag}/design.zip"
    require(item.get("name") == "design.zip" and item.get("state") == "uploaded"
            and item.get("browser_download_url") == url, "发布附件来源错误")
    pin = metadata(f"{RAW}/{tag}/release.json")
    require(pin.get("version") == tag[1:] and pin.get("repository_id") == ID
            and pin.get("file") == "design.zip", "发布清单来源或版本不符")
    for field in ("sha256", "manifest_sha256"):
        require(re.fullmatch(r"[0-9a-f]{64}", str(pin.get(field, ""))), "缺少校验值")
    require(item.get("digest") == "sha256:" + pin["sha256"], "发行附件摘要与标签记录不符")
    return number, url, pin


def run(mode, home, agents):
    target = home / "skills" / "design"
    guard(target)
    current, local = None, "未安装"
    if target.exists():
        data = snapshot(target)
        current = validate(data)
        local = ".".join(map(str, current))
    if mode == "local":
        return "本地 " + local
    require(current or mode != "upgrade", "未安装，请先明确要求安装")
    number, url, pin = latest()
    status = f"本地 {local} · 最新稳定版 {pin['version']}"
    if current == number:
        require(digest(data["MANIFEST.json"]) == pin["manifest_sha256"],
                "同版本清单不同，保留本地")
        return status + " · 文件一致，跳过"
    if current and current > number:
        return status + " · 保留更高的本地版本"
    if mode == "check":
        return status + " · 仅检查，未下载"
    require(mode in ("install", "upgrade"), "未知操作")
    raw = fetch(url, LIMIT)
    require(digest(raw) == pin["sha256"], "整包 SHA-256 不匹配")
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "design.zip"
        path.write_bytes(raw)
        files, _ = read_package(path)
        require(version(files["VERSION"]) == number and
                digest(files["MANIFEST.json"]) == pin["manifest_sha256"], "包内版本或清单不符")
        install(path, home, agents)
        return install(path, home, agents, True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    for mode in ("local", "check", "install", "upgrade"):
        group.add_argument("--" + mode, action="store_const", dest="mode", const=mode)
    args = parser.parse_args()
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").expanduser()
    try:
        print(run(args.mode, home, Path.home() / ".agents" / "skills"))
    except (URLError, TimeoutError):
        parser.exit(1, "官方稳定版暂不可访问（私有、限流或网络异常）。请用可信的离线 ZIP。\n")
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile) as exc:
        parser.exit(1, f"未完成，请核对本地状态和备份。{exc}\n")


if __name__ == "__main__":
    main()
