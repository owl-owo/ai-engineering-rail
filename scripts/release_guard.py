"""Bind each release to the main SHA checked by this workflow run."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from typing import Any
from urllib.parse import quote

PENDING = "autorelease: pending"
TAGGED = "autorelease: tagged"
BRANCH = "release-please--branches--main"
Record = dict[str, Any]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def api(path: str, *, pages: bool = False, method: str = "GET", **payload: object) -> Any:
    args = ["gh", "api", "-X", method, f"repos/{os.environ['GITHUB_REPOSITORY']}/{path}"]
    if pages:
        args.extend(["--paginate", "--slurp"])
    if payload:
        args.extend(["--input", "-"])
    result = subprocess.run(
        args,
        input=json.dumps(payload) if payload else None,
        text=True,
        stdout=subprocess.PIPE,
        check=True,
        timeout=90,
    )
    return json.loads(result.stdout)


def records(path: str) -> list[Record]:
    pages = api(path, pages=True)
    require(isinstance(pages, list) and bool(pages), "Missing GitHub response pages")
    rows: list[Record] = []
    for page in pages:
        require(isinstance(page, list), "Invalid GitHub response page")
        for row in page:
            require(isinstance(row, dict), "Invalid GitHub record")
            rows.append(row)
    return rows


def main_sha() -> str:
    ref = api("git/ref/heads/main")["object"]
    require(ref["type"] == "commit", "Invalid main ref")
    return checked_sha(ref["sha"])


def checked_sha(value: str) -> str:
    require(bool(re.fullmatch(r"[0-9a-f]{40}", value)) and value != "0" * 40, "Invalid SHA")
    return value


def labels(pr: Record) -> set[str]:
    require(isinstance(pr["labels"], list), "Missing PR labels")
    names = {item["name"] for item in pr["labels"]}
    require(all(isinstance(name, str) and name for name in names), "Invalid PR label")
    return names


def validate_pr(pr: Record, sha: str) -> None:
    number = pr["number"]
    require(type(number) is int and number > 0, "Invalid PR number")
    require(
        isinstance(pr["merged_at"], str)
        and bool(pr["merged_at"])
        and pr["base"]["ref"] == "main"
        and pr["user"]["login"] == "github-actions[bot]"
        and pr["head"]["repo"]["full_name"] == os.environ["GITHUB_REPOSITORY"]
        and pr["head"]["ref"] == BRANCH,
        f"Unexpected release PR #{number}",
    )
    merge = checked_sha(pr["merge_commit_sha"])
    require(merge == sha, f"PR #{number} merged at {merge}, checked {sha}")


def decide(sha: str) -> tuple[str, Record | None]:
    if main_sha() != sha:
        return "skip", None
    pending = []
    for pr in records("pulls?state=closed&base=main&per_page=100"):
        if pr["merged_at"] is None:
            continue
        names = labels(pr)
        if PENDING in names or (TAGGED in names and pr["merge_commit_sha"] == sha):
            pending.append(pr)
    if not pending:
        return "candidate", None
    require(len(pending) == 1, "Multiple release PRs require inspection")
    pr = pending[0]
    validate_pr(pr, sha)
    return ("publish" if PENDING in labels(pr) else "complete"), pr


def at_commit(sha: str, path: str) -> str:
    return subprocess.run(
        ["git", "show", f"{sha}:{path}"],
        text=True,
        stdout=subprocess.PIPE,
        check=True,
        timeout=15,
    ).stdout


def release_spec(pr: Record, sha: str) -> Record:
    version = json.loads(at_commit(sha, ".release-please-manifest.json"))["."]
    require(bool(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version)), "Invalid manifest version")
    require(pr["title"] == f"chore(main): release {version}", "PR and manifest disagree")
    log = at_commit(sha, "CHANGELOG.md")
    sections = re.split(r"(?m)(?=^## )", log)[1:]
    heading = re.compile(r"^## \[" + re.escape(version) + r"\]\(")
    matches = [section for section in sections if heading.match(section)]
    require(len(matches) == 1 and matches[0] == sections[0], "Missing or ambiguous release notes")
    notes = matches[0].strip()
    require(bool(notes.partition("\n")[2].strip()), "Empty release notes")
    tag = f"v{version}"
    return {
        "tag_name": tag,
        "target_commitish": sha,
        "name": tag,
        "body": notes,
        "draft": False,
        "prerelease": False,
    }


def tag_exists(tag: str, sha: str) -> bool:
    # List exact matches so an HTTP error can never be mistaken for an absent tag.
    refs = records(f"git/matching-refs/tags/{tag}")
    matches = [ref["object"] for ref in refs if ref["ref"] == f"refs/tags/{tag}"]
    if not matches:
        return False
    require(
        len(matches) == 1 and matches[0]["type"] == "commit" and matches[0]["sha"] == sha,
        f"Conflicting tag {tag}, expected commit {sha}",
    )
    return True


def release_exists(spec: Record) -> bool:
    tag = spec["tag_name"]
    matches = [r for r in records("releases?per_page=100") if r["tag_name"] == tag]
    if not matches:
        return False
    require(len(matches) == 1, f"Multiple releases for {tag}")
    for key, value in spec.items():
        actual = matches[0][key]
        if key == "body" and isinstance(actual, str):
            actual = actual.replace("\r\n", "\n").strip()
        require(type(actual) is type(value) and actual == value, f"Conflicting {tag} release {key}")
    return True


def verify(spec: Record, *, just_created: bool = False) -> None:
    tag = spec["tag_name"]
    # A successful create can precede visibility in the releases list.
    delays = (0, 1, 2, 4) if just_created else (0,)
    for delay in delays:
        if delay:
            print(f"Release {tag} not visible yet, retrying in {delay}s", flush=True)
            time.sleep(delay)
        require(tag_exists(tag, spec["target_commitish"]), f"Missing tag {tag}")
        if release_exists(spec):
            return
    raise ValueError(f"Missing release {tag}")


def publish(pr: Record, sha: str, spec: Record) -> None:
    tag = spec["tag_name"]
    tagged = tag_exists(tag, sha)
    released = release_exists(spec)
    require(not released or tagged, f"Release {tag} has no tag")
    number = pr["number"]

    def current_pr() -> set[str]:
        current = api(f"pulls/{number}")
        validate_pr(current, sha)
        require(current["number"] == number and current["title"] == pr["title"], "PR changed")
        return labels(current)

    def before_write() -> set[str]:
        names = current_pr()
        require(PENDING in names, f"PR #{number} no longer pending")
        require(main_sha() == sha, f"main moved after validation of {sha}")
        return names

    if not tagged:
        before_write()
        api("git/refs", method="POST", ref=f"refs/tags/{tag}", sha=sha)
    if not released:
        before_write()
        # GitHub ignores target_commitish when the tag already exists.
        require(tag_exists(tag, sha), f"Missing tag {tag}")
        api("releases", method="POST", **spec, make_latest="true")
    verify(spec, just_created=not released)

    # Add first: even if the next call fails the PR remains discoverable on retry.
    path = f"issues/{number}/labels"
    if TAGGED not in current_pr():
        api(path, method="POST", labels=[TAGGED])
    require(TAGGED in current_pr(), f"PR #{number} missing tagged label")
    api(f"{path}/{quote(PENDING, safe='')}", method="DELETE")
    final = current_pr()
    require(TAGGED in final and PENDING not in final, f"PR #{number} status incomplete")
    print(f"Verified {tag} at {sha} for PR #{number}")


def main() -> int:
    try:
        sha = checked_sha(os.environ["GITHUB_SHA"])
        mode, pr = decide(sha)
        if pr is not None:
            spec = release_spec(pr, sha)
            if mode == "publish":
                publish(pr, sha, spec)
            else:
                verify(spec)
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            print(f"mode={mode}", file=output)
        print(f"Release decision for {sha}: {mode}")
        return 0
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
        print(f"[RELEASE BLOCKED] {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
