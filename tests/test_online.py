import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import release
import publish
import update


class OnlineTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name).resolve()
        self.home, self.agents = self.dir / "codex", self.dir / "agents"
        self.files = release.contents(ROOT)
        self.version = self.files["design/VERSION"].decode().strip()
        path = self.dir / "design.zip"
        self.sha = release.build(path, self.files)
        self.zip = path.read_bytes()
        self.asset_url = update.SITE + "/releases/download/v" + self.version + "/design.zip"
        self.info = {"draft": False, "prerelease": False, "published_at": "2026",
                     "tag_name": "v" + self.version, "assets": [
                         {"name": "design.zip", "browser_download_url": self.asset_url,
                          "digest": "sha256:" + self.sha, "state": "uploaded"}]}
        self.pin = {"sha256": self.sha, "version": self.version, "repository_id": update.ID,
                    "file": "design.zip", "manifest_sha256": release.digest(self.files[release.MANIFEST])}
        self.repo = {"full_name": update.REPO, "id": update.ID, "private": False}
        self.urls = {update.API: self.repo, update.API + "/releases/latest": self.info,
                     update.RAW + "/v" + self.version + "/release.json": self.pin}
        stub = patch.object(update, "fetch", self.fetch)
        stub.start()
        self.addCleanup(stub.stop)
        self.calls = []

    def fetch(self, url, *args):
        self.calls.append(url)
        if url == self.asset_url:
            return self.zip
        return json.dumps(self.urls[url]).encode()

    def task(self, mode):
        return update.run(mode, self.home, self.agents)

    def test_queries_never_install(self):
        self.assertIn("未安装", self.task("local"))
        self.assertEqual(self.calls, [])
        self.assertIn("仅检查", self.task("check"))
        self.assertNotIn(self.asset_url, self.calls)
        self.assertFalse(self.home.exists())
        with self.assertRaises(ValueError):
            self.task("upgrade")

    def test_install_and_skip(self):
        self.assertIn("首装成功", self.task("install"))
        self.assertIn("一致", self.task("upgrade"))
        self.assertEqual(self.calls.count(self.asset_url), 1)
        self.assertIn(self.version, self.task("local"))
        (self.home / "skills/design/why.md").write_text("user edit")
        with self.assertRaises(ValueError):
            self.task("upgrade")

    def test_update_with_backup(self):
        files = self.files.copy()
        files["design/VERSION"] = b"2.0.0\n"
        files["版本说明.md"] = b"# design 2.0.0\n"
        meta = json.loads(files[release.MANIFEST])
        meta["version"] = "2.0.0"
        meta["files"]["VERSION"] = release.digest(files["design/VERSION"])
        meta["docs"]["版本说明.md"] = release.digest(files["版本说明.md"])
        files[release.MANIFEST] = json.dumps(meta).encode()
        old = self.dir / "old.zip"
        release.build(old, files)
        update.install(old, self.home, self.agents, True)
        self.assertIn("升级成功", self.task("upgrade"))
        previous, = (self.home / "design-backups").glob("previous-*/design/VERSION")
        self.assertEqual(previous.read_text().strip(), "2.0.0")

    def test_untrusted_release(self):
        for record, name, wrong in [
                (self.info, "prerelease", True), (self.info, "draft", True),
                (self.info, "tag_name", "v2.1.0-rc1"), (self.repo, "id", 1),
                (self.repo, "private", True), (self.info, "assets", []),
                (self.info["assets"][0], "browser_download_url", "https://example.org/design.zip"),
                (self.pin, "sha256", "a" * 64), (self.pin, "manifest_sha256", "f" * 64)]:
            with self.subTest(name=name), patch.dict(record, {name: wrong}):
                with self.assertRaises(ValueError):
                    self.task("install")
                self.assertFalse(self.home.exists())

    def test_corrupt_download_and_redirect(self):
        self.zip += b"changed"
        with self.assertRaises(ValueError):
            self.task("install")
        self.assertFalse(self.home.exists())
        req = urllib.request.Request(self.asset_url)
        with self.assertRaises(ValueError):
            update.Redirects().redirect_request(req, None, 302, "", {}, "https://example.org/a")

    def test_no_release_clobber(self):
        tag = "v" + self.version
        existing = [{"tagName": tag, "isDraft": False, "isPrerelease": False}]
        self.assertEqual(publish.plan(None, [], tag, "digest", "sha"), "create")
        info = dict(sha="sha", checksum="digest")
        self.assertEqual(publish.plan(info, existing, tag, "digest", "sha"), "skip")
        with self.assertRaises(ValueError):
            publish.plan(info, existing, tag, "different", "sha")
        with self.assertRaises(ValueError):
            publish.plan(info, [], tag, "digest", "sha")
        with self.assertRaises(ValueError):
            publish.plan(None, existing, "v1.0.0", "digest", "sha")
        existing[0]["isDraft"] = True
        with self.assertRaises(ValueError):
            publish.plan(info, existing, tag, "digest", "sha")


class LanguageTests(unittest.TestCase):
    def test_public_install_and_upgrade_docs(self):
        primary = ("README.md", "INSTALL.md", "design/README.md",
                   "distribution/安装说明.txt", "distribution/使用教程.md")
        for name in (*primary, "design/updates.md", "distribution/版本说明.md",
                     "distribution/常用生图指令.md"):
            with self.subTest(name=name):
                text = (ROOT / name).read_text(encoding="utf-8")
                self.assertNotRegex(text, r"私有(?:仓库|期|状态)|仓库为私有|公开发布后")
                if name in primary:
                    opening = text[:650]
                    for phrase in ("无需 GitHub 账号", "一句话安装", "一句话升级",
                                   "帮我安装 https://github.com/leonwgc/design 里的 design Skill",
                                   "升级 design"):
                        self.assertIn(phrase, opening)
                if name in ("README.md", "INSTALL.md", "distribution/安装说明.txt"):
                    self.assertIn("https://github.com/leonwgc/design/releases/latest/download/design.zip",
                                  text)
                    self.assertIn("安装这个 Skill", text)

    def test_natural_examples_and_routing(self):
        docs = [ROOT / "README.md", ROOT / "design/README.md", *list((ROOT / "distribution").glob("*"))]
        for p in docs:
            self.assertNotIn("$design", p.read_text(encoding="utf-8"))
        prompt = (ROOT / "design/SKILL.md").read_text(encoding="utf-8")
        labels = (ROOT / "design/agents/openai.yaml").read_text(encoding="utf-8")
        self.assertIn("allow_implicit_invocation: true", labels)
        for term in ("帮我做一张电商主图", "只改标题", "先别改图", "检查更新", "普通合照", "编程"):
            self.assertIn(term, prompt)
        for doc in docs[:2] + [ROOT / "distribution/使用教程.md"]:
            for term in ("产品再大一点", "先别改图", "升级 design"):
                self.assertIn(term, doc.read_text(encoding="utf-8"))
        self.assertIn("帮我安装 https://github.com/leonwgc/design 里的 design Skill",
                      docs[0].read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
