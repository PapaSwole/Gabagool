#!/usr/bin/env python3
"""Check out every cursor/vegas-* branch plus the pipeline branch and validate."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from validate_vegas import validate_tree  # noqa: E402

ROOT = Path(__file__).resolve().parents[6]
WORK = Path("/tmp/vegas-qa-worktrees")
SPARSE = [
    "Assets/_Project/City",
    "Assets/_Project/Interiors",
    "Assets/_Project/Landmarks",
    "Assets/_Project/Homes",
    "Assets/_Project/Art",
    "Assets/_Project/Docs",
    "Tools/CityPipeline",
    "tools",
    "config",
    "Docs",
]


def git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(root), *args], check=check, capture_output=True, text=True)


def list_branches(root: Path) -> list[str]:
    git(root, "fetch", "origin", "--prune", check=False)
    out = git(root, "branch", "-r").stdout.splitlines()
    names = []
    for line in out:
        name = line.strip()
        if (
            name.startswith("origin/cursor/vegas-")
            or name == "origin/cursor/la-city-pipeline"
            or name == "origin/cursor/fabio-la-int-8-lighting-qa-1414"
        ):
            names.append(name)
    return sorted(set(names))


def add_worktree(root: Path, ref: str) -> Path:
    WORK.mkdir(parents=True, exist_ok=True)
    slug = ref.replace("origin/", "").replace("/", "_")
    dest = WORK / slug
    if dest.exists():
        git(root, "worktree", "remove", "--force", str(dest), check=False)
        shutil.rmtree(dest, ignore_errors=True)
    git(root, "worktree", "add", "--detach", "--no-checkout", str(dest), ref)
    git(dest, "sparse-checkout", "init", "--cone")
    git(dest, "sparse-checkout", "set", *SPARSE)
    git(dest, "checkout")
    return dest


def remove_worktree(root: Path, dest: Path) -> None:
    git(root, "worktree", "remove", "--force", str(dest), check=False)
    shutil.rmtree(dest, ignore_errors=True)


def slim(report: dict) -> dict:
    out = dict(report)
    for check in out.get("checks") or []:
        check.pop("raw", None)
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--out", default=str(ROOT / "Assets/_Project/City/Data/vegas/qa"))
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--include-head", action="store_true")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    out_dir = Path(args.out)
    branch_dir = out_dir / "branches"
    branch_dir.mkdir(parents=True, exist_ok=True)

    refs = list_branches(root)
    if args.limit:
        refs = refs[: args.limit]

    results = []
    if args.include_head:
        head = git(root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        sha = git(root, "rev-parse", "HEAD").stdout.strip()
        report = slim(validate_tree(root, allow_pipeline=True))
        report["branch"] = head
        report["sha"] = sha
        (branch_dir / "HEAD.json").write_text(json.dumps(report, indent=2) + "\n")
        results.append(
            {
                "branch": head,
                "sha": sha,
                "status": report["summary"]["status"],
                "counts": report["summary"]["counts"],
                "georef": report["georef"],
            }
        )

    for ref in refs:
        dest = None
        sha = git(root, "rev-parse", ref).stdout.strip()
        subject = git(root, "log", "-1", "--format=%s", ref).stdout.strip()
        try:
            dest = add_worktree(root, ref)
            report = slim(validate_tree(dest, allow_pipeline=True))
            report["branch"] = ref
            report["sha"] = sha
            report["subject"] = subject
            slug = ref.replace("origin/", "").replace("/", "_")
            (branch_dir / f"{slug}.json").write_text(json.dumps(report, indent=2) + "\n")
            results.append(
                {
                    "branch": ref,
                    "sha": sha,
                    "subject": subject,
                    "status": report["summary"]["status"],
                    "counts": report["summary"]["counts"],
                    "georef": report["georef"],
                    "failMessages": [f["message"] for f in report["findings"] if f["severity"] == "FAIL"][:12],
                    "warnMessages": [f["message"] for f in report["findings"] if f["severity"] == "WARN"][:12],
                    "buildings": {
                        k: v
                        for k, v in next((c for c in report["checks"] if c.get("name") == "buildings"), {}).items()
                        if k != "raw"
                    },
                    "registry": {
                        k: v
                        for k, v in next((c for c in report["checks"] if c.get("name") == "registry"), {}).items()
                        if k != "findings"
                    },
                }
            )
            print(f"{report['summary']['status']}: {ref} {sha[:10]} {subject}")
        except Exception as exc:  # noqa: BLE001
            results.append({"branch": ref, "sha": sha, "status": "ERROR", "error": str(exc)})
            print(f"ERROR: {ref} {exc}")
        finally:
            if dest is not None:
                remove_worktree(root, dest)

    summary = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "branchCount": len(results),
        "results": results,
    }
    (out_dir / "sweep.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(f"wrote {out_dir / 'sweep.json'} ({len(results)} branches)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
