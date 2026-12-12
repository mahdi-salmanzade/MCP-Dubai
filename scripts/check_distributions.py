"""Check the built archives against the checkout before uploading them."""

from pathlib import Path
from tarfile import open as open_tar
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "src" / "mcp_dubai"


def check_distributions(directory: Path) -> None:
    # A release builds exactly one sdist and one pure Python wheel.
    (sdist,) = directory.glob("*.tar.gz")
    (wheel,) = directory.glob("*.whl")
    package_id = sdist.name.removesuffix(".tar.gz")
    expected = {
        file.relative_to(ROOT / "src").as_posix()
        for file in PACKAGE.rglob("*")
        if file.is_file() and file.suffix in {".py", ".json", ".typed"}
    }
    source_paths = {f"src/{name}" for name in expected}
    with open_tar(sdist) as source, ZipFile(wheel) as binary:
        for member in source:
            if member.isdir():
                continue
            path = member.name.removeprefix(f"{package_id}/")
            # Documentation belongs at the root. Nested projects may have
            # identically named files even when Twine accepts the metadata.
            if "/" in path and path not in source_paths:
                raise ValueError(f"Unexpected file in source archive: {member.name}")
        for name in binary.namelist():
            if name not in expected and not name.startswith(f"{package_id}.dist-info/"):
                raise ValueError(f"Unexpected file in wheel: {name}")
        for name in sorted(expected):
            original = (ROOT / "src" / name).read_bytes()
            archived = source.extractfile(f"{package_id}/src/{name}")
            if archived is None or archived.read() != original or binary.read(name) != original:
                raise ValueError(f"Packaged file differs from source: {name}")
    print(f"Verified {len(expected)} package files in both distributions.")


if __name__ == "__main__":
    check_distributions(ROOT / "dist")
