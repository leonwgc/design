"""Publish only a tested, pinned master revision from the official GitHub workflow."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

from release import ROOT, contents, require, verify, version

REPO = "leonwgc/design"
ID = 1519066480


def gh(*args):
    return subprocess.check_output(["gh", *args, "--repo", REPO], text=True).strip()


def api(path):
    return json.loads(subprocess.check_output(["gh", "api", "repos/" + REPO + path]))


def plan(info, previous, tag, checksum, sha):
    versions = []
    for row in previous:
        if row["tagName"] == tag:
            require(not row["isDraft"] and not row["isPrerelease"] and
                    info and info["sha"] == sha and info["checksum"] == checksum,
                    "Tag or draft conflicts with candidate, preserving existing release")
            return "skip"
        if not row["isDraft"] and not row["isPrerelease"]:
            require(row["tagName"].startswith("v"), "Unexpected release tag")
            versions.append(version(row["tagName"][1:].encode()))
    require(not info, "Existing tag will not be replaced")
    require(not versions or version(tag[1:].encode()) > max(versions), "Refusing older release")
    return "create"


def asset_digest(item):
    assets = item["assets"]
    require(len(assets) == 1 and assets[0]["name"] == "design.zip" and
            assets[0]["state"] == "uploaded", "Expected one uploaded ZIP")
    return assets[0]["digest"]


def main():
    env = os.environ
    sha = env["GITHUB_SHA"]
    require(env["GITHUB_REPOSITORY"] == REPO and env["GITHUB_REF"] == "refs/heads/master"
            and env["GITHUB_EVENT_NAME"] in ("push", "workflow_dispatch"), "Unexpected workflow")
    require(api("")["id"] == ID and api("/commits/master")["sha"] == sha,
            "Unexpected repo or superseded commit")
    pin = json.loads((ROOT / "release.json").read_bytes())
    tag = "v" + pin["version"]
    package = Path(env["RUNNER_TEMP"]) / "package" / "design.zip"
    checksum = verify(package, contents(ROOT))
    require(checksum == pin["sha256"], "Pinned checksum mismatch")
    previous = json.loads(gh("release", "list", "--limit", "1000",
                             "--json", "tagName,isDraft,isPrerelease"))
    require(len(previous) < 1000, "Review pagination before publishing")
    tags = api("/git/matching-refs/tags/" + tag)
    info = None
    for ref in tags:
        if ref["ref"] == "refs/tags/" + tag:
            info = {"sha": ref["object"]["sha"], "checksum": None}
            if any(r["tagName"] == tag and not r["isDraft"] for r in previous):
                info["checksum"] = asset_digest(api("/releases/tags/" + tag))
    if plan(info, previous, tag, "sha256:" + checksum, sha) == "skip":
        print("Already published, identical commit and digest")
        return
    notes = (ROOT / "distribution/版本说明.md").read_text(encoding="utf-8").split("\n## ")[0]
    notes += f"\n\nCommit `{sha}` · [release.json](https://github.com/{REPO}/blob/{sha}/release.json)"
    notes += f"\n\nSHA-256 (design.zip) `{checksum}`"
    gh("release", "create", tag, str(package), "--draft", "--target", sha,
       "--title", "design " + tag, "--notes", notes)
    matches = [d for d in api("/releases?per_page=100") if d["tag_name"] == tag]
    require(len(matches) == 1 and matches[0]["draft"] and
            matches[0]["target_commitish"] == sha, "Draft changed")
    base = "/releases/" + str(matches[0]["id"])
    require(asset_digest(api(base)) == "sha256:" + checksum, "Draft asset mismatch")
    require(api("/commits/master")["sha"] == sha, "New master, draft retained")
    gh("release", "edit", tag, "--draft=false", "--latest")
    result = api("/releases/tags/" + tag)
    require(not result["draft"] and not result["prerelease"] and
            asset_digest(result) == "sha256:" + checksum and
            api("/commits/" + tag)["sha"] == sha and api("/releases/latest")["id"] == result["id"],
            "Published state must be inspected before retry")
    with tempfile.TemporaryDirectory() as folder:
        gh("release", "download", tag, "--pattern", "design.zip", "--dir", folder)
        require(verify(Path(folder) / "design.zip", contents(ROOT)) == checksum, "Download mismatch")
    print(result["html_url"], checksum)


if __name__ == "__main__":
    main()
