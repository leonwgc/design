"""No real home, network, Git configuration or Codex installs are used."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import warnings
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import release
import install


class InstallTests(unittest.TestCase):
    def setUp(self):
        context = tempfile.TemporaryDirectory()
        self.addCleanup(context.cleanup)
        self.root = Path(context.name).resolve()
        self.home = self.root / "Codex 测试"
        self.agents = self.root / ".agents" / "skills"
        self.target = self.home / "skills" / "design"
        self.desktop = self.root / "Desktop"
        self.desktop.mkdir()
        self.files = release.contents(ROOT)
        self.path = self.root / "design.zip"
        release.build(self.path, self.files)

    def apply(self, path=None):
        return install.install(path or self.path, self.home, self.agents, True)

    def test_revision_guide_required_since_220_only(self):
        payload, _ = install.read_package(self.path)
        meta = json.loads(payload["MANIFEST.json"])
        name = "references/revisions.md"
        del payload[name], meta["files"][name]
        payload["MANIFEST.json"] = json.dumps(meta).encode()
        with self.assertRaisesRegex(ValueError, "缺少改稿"):
            install.validate(payload)
        payload["VERSION"] = b"2.1.1\n"
        meta["version"] = "2.1.1"
        meta["files"]["VERSION"] = install.digest(payload["VERSION"])
        payload["MANIFEST.json"] = json.dumps(meta).encode()
        self.assertEqual(install.validate(payload), (2, 1, 1))

    def test_commerce_resources_required_only_from_230(self):
        payload, _ = install.read_package(self.path)
        resources = ("references/merchandising.md", "references/strategy.md",
                     "references/seasonal.md", "references/production.md",
                     "scripts/batch.py", "scripts/viewport.py")
        for name in resources:
            with self.subTest(name=name):
                broken = dict(payload)
                meta = json.loads(payload["MANIFEST.json"])
                del broken[name], meta["files"][name]
                broken["MANIFEST.json"] = json.dumps(meta).encode()
                with self.assertRaisesRegex(ValueError, "缺少电商"):
                    install.validate(broken)
        meta = json.loads(payload["MANIFEST.json"])
        for name in resources:
            del payload[name], meta["files"][name]
        payload["VERSION"] = b"2.2.0\n"
        meta["version"] = "2.2.0"
        meta["files"]["VERSION"] = install.digest(payload["VERSION"])
        payload["MANIFEST.json"] = json.dumps(meta).encode()
        self.assertEqual(install.validate(payload), (2, 2, 0))

    def test_creative_resources_required_since_240(self):
        payload, _ = install.read_package(self.path)
        resources = ("references/ideas.tsv", "references/comparison.md",
                     "scripts/ideas.py", "scripts/compare.py")
        for name in resources:
            with self.subTest(name=name):
                broken = dict(payload)
                meta = json.loads(payload["MANIFEST.json"])
                del broken[name], meta["files"][name]
                broken["MANIFEST.json"] = json.dumps(meta).encode()
                with self.assertRaisesRegex(ValueError, "缺少创意库"):
                    install.validate(broken)
        meta = json.loads(payload["MANIFEST.json"])
        for name in resources:
            del payload[name], meta["files"][name]
        payload["VERSION"] = b"2.3.0\n"
        meta["version"] = "2.3.0"
        meta["files"]["VERSION"] = install.digest(payload["VERSION"])
        payload["MANIFEST.json"] = json.dumps(meta).encode()
        self.assertEqual(install.validate(payload), (2, 3, 0))

    def test_250_rejects_missing_measurement_resources(self):
        for name in ("scripts/pixels.py", "references/refinement.md", "references/measurements.md"):
            payload, _ = install.read_package(self.path)
            meta = json.loads(payload["MANIFEST.json"])
            del payload[name], meta["files"][name]
            payload["MANIFEST.json"] = json.dumps(meta).encode()
            with self.assertRaisesRegex(ValueError, "缺少精修"):
                install.validate(payload)

    def test_selection_guide_required_from_260(self):
        payload, _ = install.read_package(self.path)
        meta = json.loads(payload["MANIFEST.json"])
        name = "references/selection.md"
        del payload[name], meta["files"][name]
        payload["MANIFEST.json"] = json.dumps(meta).encode()
        with self.assertRaisesRegex(ValueError, "缺少候选复评指南"):
            install.validate(payload)
        payload["VERSION"] = b"2.5.0\n"
        meta["version"] = "2.5.0"
        meta["files"]["VERSION"] = install.digest(payload["VERSION"])
        payload["MANIFEST.json"] = json.dumps(meta).encode()
        self.assertEqual(install.validate(payload), (2, 5, 0))

    def upgrade(self):
        copy = self.root / "source"
        shutil.copytree(ROOT / "design", copy / "design")
        shutil.copytree(ROOT / "distribution", copy / "distribution")
        (copy / "design/VERSION").write_text("999.0.0\n")
        (copy / "distribution/版本说明.md").write_text("# design 999.0.0\n", encoding="utf-8")
        (copy / "design/why.md").write_text("new")
        path = self.root / "next.zip"
        release.build(path, release.contents(copy))
        return path

    def test_same_version_different_files(self):
        self.apply()
        self.upgrade()
        src = self.root / "source"
        for name in ("design/VERSION", "distribution/版本说明.md"):
            shutil.copyfile(ROOT / name, src / name)
        other = self.root / "same.zip"
        release.build(other, release.contents(src))
        with self.assertRaises(ValueError):
            self.apply(other)
        self.assertEqual(install.snapshot(self.target), install.read_package(self.path)[0])

    def test_unrelated_desktop_zip(self):
        dest = self.desktop / "design.zip"
        dest.write_bytes(b"unrelated")
        with self.assertRaises(zipfile.BadZipFile):
            release.publish(self.path, self.files, self.desktop, self.root / "vault")
        self.assertEqual(dest.read_bytes(), b"unrelated")

    def test_cli_temp_home_and_repeat(self):
        installer = self.root / "install.py"
        installer.write_bytes(self.files["design/scripts/install.py"])
        args = [sys.executable, "-I", "-B", str(installer), str(self.path)]
        env = dict(os.environ, HOME=str(self.root), USERPROFILE=str(self.root),
                   CODEX_HOME=str(self.home))
        subprocess.run(args, env=env, capture_output=True, check=True)
        self.assertFalse(self.home.exists())
        subprocess.run(args + ["--install"], env=env, capture_output=True, check=True)
        self.assertEqual(install.snapshot(self.target), install.read_package(self.path)[0])
        self.assertIn("跳过", self.apply())
        self.assertEqual(list((self.home / "design-backups").iterdir()), [])

    def test_upgrade_backup_downgrade(self):
        self.apply()
        before = install.snapshot(self.target)
        self.apply(self.upgrade())
        self.assertEqual((self.target / "why.md").read_text(), "new")
        backup, = (self.home / "design-backups").glob("previous-*/design")
        self.assertEqual(install.snapshot(backup), before)
        with self.assertRaises(ValueError):
            self.apply()

    def test_restore_after_failed_verification(self):
        self.apply()
        before = install.snapshot(self.target)
        with patch.object(install, "restore_check", side_effect=OSError("simulated")):
            with self.assertRaises(OSError):
                self.apply(self.upgrade())
        self.assertEqual(install.snapshot(self.target), before)

    def test_preserve_user_changes(self):
        self.apply()
        (self.target / "why.md").write_text("mine")
        with self.assertRaises(ValueError):
            self.apply(self.upgrade())
        self.assertEqual((self.target / "why.md").read_text(), "mine")

    def test_unknown_and_duplicate_installation(self):
        entry = self.agents / "copy" / "SKILL.md"
        entry.parent.mkdir(parents=True)
        entry.write_text("---\nname: design\n---\n")
        with self.assertRaises(ValueError):
            self.apply()
        self.assertFalse(self.target.exists())
        entry.unlink()
        self.target.mkdir(parents=True)
        (self.target / "SKILL.md").write_text("unrelated")
        with self.assertRaises(ValueError):
            self.apply()

    def test_malformed_archives_keep_old(self):
        self.apply()
        before = install.snapshot(self.target)
        for i, name in enumerate(("../outside", "design/../test", "C:/outside",
                                  "design/CON.py", "design/scripts/aux.py",
                                  "design/scripts/..\\outside.py", "design/VERSION",
                                  "design/SKILL.md", "design/scripts/test.py")):
            p = self.root / f"bad-{i}.zip"
            with self.subTest(name=name), warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                shutil.copyfile(self.path, p)
                with zipfile.ZipFile(p, "a") as z:
                    item = zipfile.ZipInfo(name)
                    if name.endswith("test.py"):
                        item.external_attr = 0o120777 << 16
                    z.writestr(item, "wrong")
                with self.assertRaises(ValueError):
                    self.apply(p)
        altered = self.root / "modified.zip"
        with zipfile.ZipFile(altered, "w") as z:
            for k, v in self.files.items():
                z.writestr(k, b"bad" if k == "design/why.md" else v)
        with self.assertRaises(ValueError):
            self.apply(altered)
        altered.write_bytes(b"broken")
        with self.assertRaises(zipfile.BadZipFile):
            self.apply(altered)
        self.assertFalse((self.root / "outside").exists())
        self.assertEqual(install.snapshot(self.target), before)

    def test_release_reproducibility_and_backup(self):
        other = self.root / "again.zip"
        release.build(other, self.files)
        self.assertEqual(other.read_bytes(), self.path.read_bytes())
        vault = self.root / "vault"
        release.publish(self.path, self.files, self.desktop, vault)
        self.assertIn("跳过", release.publish(self.path, self.files, self.desktop, vault))
        newer = self.upgrade()
        release.publish(newer, release.contents(self.root / "source"), self.desktop, vault)
        only, = vault.glob("previous-*/design.zip")
        self.assertEqual(only.read_bytes(), self.path.read_bytes())
        self.assertEqual((self.desktop / "design.zip").read_bytes(), newer.read_bytes())

    @unittest.skipIf(os.name == "nt", "Windows symlinks require additional privileges")
    def test_reject_link_target(self):
        self.home.mkdir()
        (self.home / "skills").symlink_to(self.desktop)
        with self.assertRaises(ValueError):
            self.apply()
        self.assertFalse((self.desktop / "design").exists())


if __name__ == "__main__":
    unittest.main()
