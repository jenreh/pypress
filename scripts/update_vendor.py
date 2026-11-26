"""Download the pinned third-party browser assets into pypress/static.

Dev-only helper. Every package is fetched from the npm registry as a tarball,
checked against its pinned sha512 integrity, and only the listed files are
copied. Run it after changing a pin, then update static/vendor/VENDOR.md.

    uv run python scripts/update_vendor.py
"""

import base64
import hashlib
import io
import tarfile
import urllib.request
from dataclasses import dataclass
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "pypress" / "static"
REGISTRY = "https://registry.npmjs.org"


@dataclass(frozen=True)
class Package:
    name: str
    version: str
    integrity: str
    target: str
    files: dict[str, str]  # path in tarball (below package/) -> file name

    @property
    def tarball_url(self) -> str:
        base = self.name.rsplit("/", 1)[-1]
        return f"{REGISTRY}/{self.name}/-/{base}-{self.version}.tgz"


PACKAGES = (
    Package(
        "markdown-it",
        "15.0.3",
        "sha512-+Az7Ojz3iRGu8KYMvJ6xVhvrxP3eE+vEtJX75Ow88XBpcQNV/0lGX5ZynIIBftREo4DC2jsveAMDaeltmm8QvQ==",
        "vendor/markdown-it",
        {
            "dist/browser/markdown-it.umd.min.js": "markdown-it.min.js",
            "LICENSE": "LICENSE",
        },
    ),
    Package(
        "markdown-it-container",
        "4.0.0",
        "sha512-HaNccxUH0l7BNGYbFbjmGpf5aLHAMTinqRZQAEQbMr2cdD3z91Q6kIo1oUn1CQndkT03jat6ckrdRYuwwqLlQw==",
        "vendor/markdown-it-container",
        {
            "dist/markdown-it-container.min.js": "markdown-it-container.min.js",
            "LICENSE": "LICENSE",
        },
    ),
    Package(
        "@highlightjs/cdn-assets",
        "11.12.0",
        "sha512-KvOKXODaiFmId9xaq3xc5xCL66wVLUuOngDbO9B/kewbFTqdGbn2nJxNhN3H5R1cgDTVj6R8vH0zgiNDEGjpDw==",
        "vendor/highlight",
        {
            "highlight.min.js": "highlight.min.js",
            "languages/dockerfile.min.js": "dockerfile.min.js",
            "LICENSE": "LICENSE",
        },
    ),
    Package(
        "@fontsource-variable/inter",
        "5.3.0",
        "sha512-OupL48va4JNofb97w6NYeF9S7W/kHNKM0Er8Dem5nqi4jeOLrVJDoE8tZEpnMJmtkvNbB1EIPPwHcdkF6b1oUA==",
        "fonts/inter",
        {
            "files/inter-latin-wght-normal.woff2": "inter-latin-wght-normal.woff2",
            "files/inter-latin-ext-wght-normal.woff2": (
                "inter-latin-ext-wght-normal.woff2"
            ),
            "files/inter-latin-wght-italic.woff2": "inter-latin-wght-italic.woff2",
            "LICENSE": "LICENSE",
        },
    ),
    Package(
        "@fontsource-variable/jetbrains-mono",
        "5.3.0",
        "sha512-F32xpS2NsGYoQi2ADSkKTgpJj7ozajsGgDJ8woTnqjmIB+dxDIqImjl4pXZVEExu8UFZ2ndhmX18EBS/hdz3Lw==",
        "fonts/jetbrains-mono",
        {
            "files/jetbrains-mono-latin-wght-normal.woff2": (
                "jetbrains-mono-latin-wght-normal.woff2"
            ),
            "files/jetbrains-mono-latin-ext-wght-normal.woff2": (
                "jetbrains-mono-latin-ext-wght-normal.woff2"
            ),
            "LICENSE": "LICENSE",
        },
    ),
)


def _download(url: str) -> bytes:
    if not url.startswith(REGISTRY):
        raise ValueError(f"refusing to download from {url}")
    with urllib.request.urlopen(url, timeout=60) as response:  # noqa: S310
        return response.read()


def _verify(package: Package, data: bytes) -> None:
    digest = base64.b64encode(hashlib.sha512(data).digest()).decode()
    if f"sha512-{digest}" != package.integrity:
        raise ValueError(f"integrity mismatch for {package.name}@{package.version}")


def _extract(package: Package, data: bytes) -> None:
    target = STATIC / package.target
    target.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        for member_path, file_name in package.files.items():
            member = archive.extractfile(f"package/{member_path}")
            if member is None:
                raise ValueError(f"{member_path} missing in {package.name}")
            (target / file_name).write_bytes(member.read())
            print(f"  {package.target}/{file_name}")


def main() -> None:
    for package in PACKAGES:
        print(f"{package.name}@{package.version}")
        data = _download(package.tarball_url)
        _verify(package, data)
        _extract(package, data)


if __name__ == "__main__":
    main()
