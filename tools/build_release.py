"""Build the standalone, version-pinned UI Kit release assets from one Git commit.

Run outside Maya. Does not import or execute the component package.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import zipfile

MAX_ARCHIVE = 10 * 1024 * 1024
MAX_EXPANDED = 32 * 1024 * 1024
MAX_FILES = 512
ALLOWED_EXTENSIONS = {".py", ".qss", ".json", ".txt", ".svg", ".png"}
_RESERVED_STEMS = {"CON", "PRN", "AUX", "NUL"} | {f"COM{i}" for i in range(1, 10)} | {f"LPT{i}" for i in range(1, 10)}
_COMPONENT = re.compile(r"^[A-Za-z0-9_.-]+$")


def validate_archive_members(members):
    """Validate release archive membership, Windows-safe names, and Python 3.8 syntax."""
    if not members or len(members) > MAX_FILES:
        raise ValueError("archive file count exceeds schema 1 limit")
    seen_prefixes = {}
    for path, data in members.items():
        pure = PurePosixPath(path)
        if pure.suffix.lower() not in ALLOWED_EXTENSIONS:
            raise ValueError("disallowed archive extension: " + path)
        prefix = ""
        for part in pure.parts:
            if not _COMPONENT.fullmatch(part) or part in (".", "..") or part.endswith("."):
                raise ValueError("unsafe path component in archive: " + path)
            stem = part.split(".", 1)[0].upper()
            if stem in _RESERVED_STEMS:
                raise ValueError("Windows reserved filename in archive: " + path)
            prefix = f"{prefix}/{part}" if prefix else part
            folded = prefix.casefold()
            if folded in seen_prefixes and seen_prefixes[folded] != prefix:
                raise ValueError("case-folding path collision: " + path)
            seen_prefixes[folded] = prefix
        if pure.suffix.lower() == ".py":
            try:
                ast.parse(data.decode("utf-8"), filename=path, feature_version=(3, 8))
            except (UnicodeDecodeError, SyntaxError) as exc:
                raise ValueError("invalid Python 3.8 source: " + path) from exc


def git(repo, *args):
    return subprocess.check_output(["git", "-c", "core.autocrlf=false", "-c", "core.eol=lf", "-C", str(repo), *args])


def build(repo, output, ref="HEAD"):
    repo = Path(repo).resolve()
    output = Path(output).resolve()
    revision = git(repo, "rev-parse", "--verify", ref + "^{commit}").decode().strip()
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("invalid commit SHA")
    source = git(repo, "show", revision + ":zgy_ui/__init__.py").decode("utf-8")
    version = next((ast.literal_eval(n.value) for n in ast.parse(source).body
                    if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name)
                    and t.id == "__version__" for t in n.targets)), None)
    if not isinstance(version, str) or not re.fullmatch(r"1\.(?:0|[1-9][0-9]{0,3})\.(?:0|[1-9][0-9]{0,3})", version):
        raise ValueError("release schema 1 expects a strict 1.x.y version")
    parts = tuple(int(p) for p in version.split("."))
    if parts < (1, 5, 0):
        raise ValueError("release schema 1 requires version >= 1.5.0")
    tag_name = ref[len("refs/tags/"):] if ref.startswith("refs/tags/") else ref
    if re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag_name) and tag_name != "v" + version:
        raise ValueError("tag ref does not match zgy_ui.__version__")
    tree = git(repo, "ls-tree", "-rz", revision, "--", "zgy_ui").split(b"\0")
    expected = set()
    for row in filter(None, tree):
        mode, kind, rest = row.split(b" ", 2)
        _, path = rest.split(b"\t", 1)
        path = path.decode("utf-8")
        if mode not in (b"100644", b"100755") or kind != b"blob":
            raise ValueError("package contains nonregular entries")
        if not path.startswith("zgy_ui/") or "__pycache__" in PurePosixPath(path).parts or path.endswith(".pyc"):
            raise ValueError("unexpected package member")
        expected.add(path)
    if not expected:
        raise ValueError("empty package")
    archive_name = "zgy_ui-" + version + ".zip"
    payload = git(repo, "archive", "--format=zip", revision, "zgy_ui")
    if not 0 < len(payload) <= MAX_ARCHIVE:
        raise ValueError("archive size exceeds schema 1 limit")
    from io import BytesIO
    with zipfile.ZipFile(BytesIO(payload)) as z:
        files = [i for i in z.infolist() if not i.is_dir()]
        if set(i.filename for i in files) != expected or len(files) != len(expected):
            raise ValueError("archive membership differs from Git tree")
        if sum(i.file_size for i in files) > MAX_EXPANDED or z.testzip() is not None:
            raise ValueError("invalid or oversized archive")
        if z.read("zgy_ui/__init__.py") != source.encode("utf-8"):
            raise ValueError("archive version differs from commit")
        if "zgy_ui/resources/design_tokens.json" in expected:
            bundled = json.loads(z.read("zgy_ui/resources/design_tokens.json").decode("utf-8"))
            if bundled.get("version") != version:
                raise ValueError("bundled design_tokens.json version differs from __version__")
        validate_archive_members({i.filename: z.read(i.filename) for i in files})
    manifest = {"schema": 1, "version": version, "commit": revision,
                "archive": archive_name, "sha256": hashlib.sha256(payload).hexdigest(),
                "size": len(payload), "python_min": "3.8",
                "qt": ["PySide2", "PySide6"], "api": 1}
    output.mkdir(parents=True, exist_ok=True)
    # Refuse to overwrite a prior build; release assets are immutable by policy.
    archive = output / archive_name
    metadata = output / "zgy-ui-manifest.json"
    if archive.exists() or metadata.exists():
        raise FileExistsError("release output already exists")
    archive.write_bytes(payload)
    metadata.write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]))
    p.add_argument("--ref", default="HEAD")
    p.add_argument("--output", required=True)
    args = p.parse_args()
    print(json.dumps(build(args.repo, args.output, args.ref), indent=2))
