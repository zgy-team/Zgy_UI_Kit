# -*- coding: utf-8 -*-
"""Explicit, pinned source-cache installer for hosts that cannot run pip."""
import argparse
import ast
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

REPOSITORY="https://github.com/zgy-team/Zgy_UI_Kit.git"


def _git(*args):
    env=dict(os.environ,GIT_TERMINAL_PROMPT="0")
    return subprocess.check_output(["git",*args],env=env,stderr=subprocess.STDOUT,text=True).strip()


def _version(package):
    for node in ast.parse((package/"__init__.py").read_text(encoding="utf-8-sig")).body:
        if isinstance(node,ast.Assign) and any(isinstance(x,ast.Name) and x.id=="__version__" for x in node.targets):
            return ast.literal_eval(node.value)
    raise ValueError("package version missing")


def install(cache_root,version,commit=None,repository=REPOSITORY):
    """Fetch exactly one release tag into its own offline-readable directory.

    Source is not imported or executed by the installer. An existing cache is
    never overwritten. The caller can require an immutable Git commit SHA.
    """
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+",version):
        raise ValueError("version must be x.y.z")
    if commit is not None and not re.fullmatch(r"[0-9a-f]{40}",commit):
        raise ValueError("commit must be a full lowercase Git SHA")
    root=Path(cache_root).expanduser().resolve()
    root.mkdir(parents=True,exist_ok=True)
    destination=root/("v"+version)
    if destination.exists():
        if destination.is_symlink() or not destination.is_dir():
            raise RuntimeError("invalid existing cache")
        metadata=json.loads((destination/"SOURCE.json").read_text(encoding="utf-8"))
        if (metadata.get("version")!=version or metadata.get("repository")!=repository
                or (commit and metadata.get("commit")!=commit)
                or _version(destination/"zgy_ui")!=version):
            raise RuntimeError("existing cache does not match requested release; never overwriting")
        return destination
    with tempfile.TemporaryDirectory(prefix=".zgy-ui-",dir=root) as temporary:
        temporary=Path(temporary)
        checkout=temporary/"checkout"
        _git("-c","core.autocrlf=false","clone","--depth","1","--single-branch","--branch","v"+version,
             repository,str(checkout))
        revision=_git("-C",str(checkout),"rev-parse","HEAD")
        if not re.fullmatch(r"[0-9a-f]{40}",revision) or (commit and revision!=commit):
            raise RuntimeError("release commit mismatch")
        package=checkout/"zgy_ui"
        if not package.is_dir() or package.is_symlink() or _version(package)!=version:
            raise RuntimeError("release does not match requested package version")
        if any(p.is_symlink() for p in package.rglob("*")):
            raise RuntimeError("release contains unsupported symlinks")
        ready=temporary/"ready"
        ready.mkdir()
        shutil.copytree(package,ready/"zgy_ui",ignore=shutil.ignore_patterns("__pycache__","*.pyc"))
        (ready/"SOURCE.json").write_text(json.dumps({"repository":repository,"version":version,
                 "commit":revision},ensure_ascii=False,indent=2),encoding="utf-8")
        if destination.exists():
            raise FileExistsError("cache created by another process; retry to validate")
        # Same volume, single rename; never replace a populated cache.
        os.rename(str(ready),str(destination))
    return destination


if __name__=="__main__":
    parser=argparse.ArgumentParser(description="Install a pinned Zgy UI Kit release into a local cache")
    parser.add_argument("--cache",required=True,help="cache root directory")
    parser.add_argument("--version",required=True,help="release version, e.g. 1.1.0")
    parser.add_argument("--commit",help="optional exact 40-character release SHA")
    args=parser.parse_args()
    path=install(args.cache,args.version,args.commit)
    print(path)
