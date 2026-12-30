# -*- coding: utf-8 -*-
"""Verify all 5 dual-renderer GitHub Release assets against their SHA256 manifests.

Usage:
    python tools/verify_release_assets.py --dir <downloaded_release_dir>
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_dir(release_dir: Path) -> dict:
    release_dir = Path(release_dir)
    py_manifest_path = release_dir / "zgy-ui-manifest.json"
    web_manifest_path = release_dir / "zgy-ui-web-manifest.json"
    if not py_manifest_path.is_file():
        raise FileNotFoundError(f"Missing Python manifest: {py_manifest_path}")
    if not web_manifest_path.is_file():
        raise FileNotFoundError(f"Missing Web manifest: {web_manifest_path}")

    py_manifest = json.loads(py_manifest_path.read_text(encoding="utf-8"))
    web_manifest = json.loads(web_manifest_path.read_text(encoding="utf-8"))

    if py_manifest.get("version") != web_manifest.get("version"):
        raise ValueError(
            f"Version mismatch between manifests: python={py_manifest.get('version')}, web={web_manifest.get('version')}"
        )
    if py_manifest.get("commit") != web_manifest.get("commit"):
        raise ValueError(
            f"Commit mismatch between manifests: python={py_manifest.get('commit')}, web={web_manifest.get('commit')}"
        )

    checked = []
    # Python ZIP
    py_zip = release_dir / py_manifest["archive"]
    if not py_zip.is_file():
        raise FileNotFoundError(f"Missing Python archive: {py_zip}")
    py_size = py_zip.stat().st_size
    py_sha = _sha256_file(py_zip)
    if py_size != py_manifest["size"] or py_sha != py_manifest["sha256"]:
        raise ValueError(f"Python archive integrity mismatch: {py_zip.name}")
    checked.append({"archive": py_zip.name, "size": py_size, "sha256": py_sha})

    # Web tarballs
    packages = web_manifest.get("packages", {})
    for pkg_name in ("@zgy-ui/tokens", "@zgy-ui/vue"):
        if pkg_name not in packages:
            raise ValueError(f"Missing package entry '{pkg_name}' in {web_manifest_path.name}")
        entry = packages[pkg_name]
        tgz = release_dir / entry["archive"]
        if not tgz.is_file():
            raise FileNotFoundError(f"Missing Web archive: {tgz}")
        size = tgz.stat().st_size
        sha = _sha256_file(tgz)
        if size != entry["size"] or sha != entry["sha256"]:
            raise ValueError(f"Web archive integrity mismatch: {tgz.name}")
        checked.append({"archive": tgz.name, "size": size, "sha256": sha})

    return {
        "version": py_manifest["version"],
        "commit": py_manifest["commit"],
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
