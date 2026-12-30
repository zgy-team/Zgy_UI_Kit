# -*- coding: utf-8 -*-
"""Verify all 5 dual-renderer GitHub Release assets against their SHA256 manifests.

Usage:
    python tools/verify_release_assets.py --dir <downloaded_release_dir>
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

_VERSION_RE = re.compile(r"^1\.(?:0|[1-9][0-9]{0,3})\.(?:0|[1-9][0-9]{0,3})$")
_COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _resolve_expected_asset(base_dir: Path, archive_name: object, expected_name: str) -> Path:
    if not isinstance(archive_name, str) or archive_name != expected_name:
        raise ValueError(f"Unexpected archive filename '{archive_name}'; expected '{expected_name}'")
    candidate = base_dir / archive_name
    if candidate.is_symlink():
        raise ValueError(f"Refusing symlink release asset: {candidate}")
    resolved = candidate.resolve()
    if resolved.parent != base_dir or not resolved.is_file():
        raise ValueError(f"Release asset missing or escapes directory: {archive_name}")
    return resolved


def _validate_entry_fields(entry: dict, label: str):
    size = entry.get("size")
    sha = entry.get("sha256")
    if type(size) is not int or size <= 0:
        raise ValueError(f"Invalid size in {label}: {size!r}")
    if not isinstance(sha, str) or not _SHA256_RE.fullmatch(sha):
        raise ValueError(f"Invalid lowercase SHA256 in {label}: {sha!r}")
    return size, sha


def verify_dir(release_dir: Path) -> dict:
    base_dir = Path(release_dir).resolve()
    py_manifest_path = base_dir / "zgy-ui-manifest.json"
    web_manifest_path = base_dir / "zgy-ui-web-manifest.json"
    if not py_manifest_path.is_file() or py_manifest_path.is_symlink():
        raise FileNotFoundError(f"Missing Python manifest: {py_manifest_path}")
    if not web_manifest_path.is_file() or web_manifest_path.is_symlink():
        raise FileNotFoundError(f"Missing Web manifest: {web_manifest_path}")

    py_manifest = json.loads(py_manifest_path.read_text(encoding="utf-8"))
    web_manifest = json.loads(web_manifest_path.read_text(encoding="utf-8"))

    if py_manifest.get("schema") != 1 or web_manifest.get("schema") != 1:
        raise ValueError(
            f"Unsupported manifest schema: python={py_manifest.get('schema')!r}, web={web_manifest.get('schema')!r}"
        )

    version = py_manifest.get("version")
    commit = py_manifest.get("commit")
    if not isinstance(version, str) or not _VERSION_RE.fullmatch(version):
        raise ValueError(f"Invalid manifest version: {version!r}")
    if not isinstance(commit, str) or not _COMMIT_RE.fullmatch(commit):
        raise ValueError(f"Invalid manifest commit SHA: {commit!r}")
    if web_manifest.get("version") != version:
        raise ValueError(
            f"Version mismatch between manifests: python={version}, web={web_manifest.get('version')!r}"
        )
    if web_manifest.get("commit") != commit:
        raise ValueError(
            f"Commit mismatch between manifests: python={commit}, web={web_manifest.get('commit')!r}"
        )

    checked = []
    # Python ZIP
    expected_py_name = f"zgy_ui-{version}.zip"
    py_expected_size, py_expected_sha = _validate_entry_fields(py_manifest, "zgy-ui-manifest.json")
    py_zip = _resolve_expected_asset(base_dir, py_manifest.get("archive"), expected_py_name)
    py_size = py_zip.stat().st_size
    py_sha = _sha256_file(py_zip)
    if py_size != py_expected_size or py_sha != py_expected_sha:
        raise ValueError(f"Python archive integrity mismatch: {py_zip.name}")
    checked.append({"archive": py_zip.name, "size": py_size, "sha256": py_sha})

    # Web tarballs
    packages = web_manifest.get("packages")
    if not isinstance(packages, dict):
        raise ValueError("Missing 'packages' object in zgy-ui-web-manifest.json")
    expected_web = {
        "@zgy-ui/tokens": f"zgy-ui-tokens-{version}.tgz",
        "@zgy-ui/vue": f"zgy-ui-vue-{version}.tgz",
    }
    for pkg_name, expected_name in expected_web.items():
        entry = packages.get(pkg_name)
        if not isinstance(entry, dict):
            raise ValueError(f"Missing package entry '{pkg_name}' in {web_manifest_path.name}")
        expected_size, expected_sha = _validate_entry_fields(entry, pkg_name)
        tgz = _resolve_expected_asset(base_dir, entry.get("archive"), expected_name)
        size = tgz.stat().st_size
        sha = _sha256_file(tgz)
        if size != expected_size or sha != expected_sha:
            raise ValueError(f"Web archive integrity mismatch: {tgz.name}")
        checked.append({"archive": tgz.name, "size": size, "sha256": sha})

    return {
        "version": version,
        "commit": commit,
        "verified": checked,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", required=True, help="Directory containing the 5 downloaded release assets.")
    args = parser.parse_args()
    result = verify_dir(Path(args.dir))
    print(json.dumps(result, indent=2))
    print("ALL_5_RELEASE_ASSETS_VERIFIED_OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
