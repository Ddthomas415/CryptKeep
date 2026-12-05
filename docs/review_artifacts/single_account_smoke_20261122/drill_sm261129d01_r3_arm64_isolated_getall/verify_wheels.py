"""Verify/generate the ARM64 lock locally; does not install or import wheels."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from email.parser import BytesParser
import hashlib
import json
from pathlib import Path
import re
import ssl
from urllib.parse import urlparse
from urllib.request import urlopen
from zipfile import ZipFile

from pip._vendor import certifi
from pip._vendor.packaging.requirements import Requirement
from pip._vendor.packaging.specifiers import SpecifierSet
from pip._vendor.packaging.tags import compatible_tags, cpython_tags
from pip._vendor.packaging.utils import canonicalize_name, parse_wheel_filename
from pip._vendor.packaging.version import Version

PLATFORMS = [f"manylinux_2_{n}_aarch64" for n in range(39, 16, -1)] + ["manylinux2014_aarch64"]
TAGS = set(cpython_tags((3, 12), ("cp312",), PLATFORMS)) | set(compatible_tags((3, 12), "cp312", PLATFORMS))
ENV = dict(implementation_name="cpython", implementation_version="3.12.3", os_name="posix",
           platform_machine="aarch64", platform_python_implementation="CPython",
           platform_system="Linux", python_full_version="3.12.3", python_version="3.12",
           sys_platform="linux")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def upstream(row):
    wheel, name, version, digest = row
    endpoint = f"https://pypi.org/pypi/{name}/{version}/json"
    with urlopen(endpoint, context=ssl.create_default_context(cafile=certifi.where()), timeout=15) as response:
        require(response.geturl() == endpoint, f"unexpected PyPI metadata destination: {name}")
        data = json.load(response)
    files = [x for x in data["urls"] if x["filename"] == wheel]
    require(len(files) == 1, f"missing or ambiguous PyPI artifact: {wheel}")
    entry = files[0]
    url = urlparse(entry["url"])
    require(entry["digests"]["sha256"] == digest and not entry["yanked"]
            and url.scheme == "https" and url.netloc == "files.pythonhosted.org",
            f"PyPI digest, status or origin mismatch: {wheel}")
    return f"{digest}  {wheel}  {entry['url']}"


def verify(original, wheelhouse):
    pins = {}
    for line in (original / "requirements-hashed-cp312-linux_x86_64.txt").read_text().splitlines():
        pin, digest = line.split(" --hash=sha256:")
        name, version = pin.split("==")
        normalized = canonicalize_name(name)
        require(normalized not in pins and re.fullmatch("[0-9a-f]{64}", digest), f"invalid original pin: {pin}")
        pins[normalized] = (pin, Version(version), digest)
    portable = {}
    for line in (original / "WHEELHOUSE_SHA256SUMS").read_text().splitlines():
        digest, wheel = line.split()
        if wheel.endswith("-any.whl"):
            portable[wheel] = digest

    names, dependencies, sums, native = {}, {}, [], []
    floor = 17
    for path in sorted(wheelhouse.iterdir()):
        require(path.is_file() and not path.is_symlink(), f"unexpected wheelhouse entry: {path.name}")
        name, version, _, tags = parse_wheel_filename(path.name)
        compatible = TAGS.intersection(tags)
        require(name in pins and name not in names and version == pins[name][1] and compatible,
                f"wheel not in reviewed pins or incompatible with target: {path.name}")
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        with ZipFile(path) as archive:
            fields = [f for f in archive.namelist() if re.fullmatch(r"[^/]+\.dist-info/METADATA", f)]
            require(len(fields) == 1, f"missing or ambiguous wheel metadata: {path.name}")
            metadata = BytesParser().parsebytes(archive.read(fields[0]))
        require(canonicalize_name(metadata["Name"]) == name and Version(metadata["Version"]) == version,
                f"internal wheel identity mismatch: {path.name}")
        require(Version("3.12.3") in SpecifierSet(metadata.get("Requires-Python", "")),
                f"Python version rejected: {path.name}")
        names[name] = digest
        dependencies[name] = [Requirement(x) for x in metadata.get_all("Requires-Dist", [])]
        sums.append(f"{digest}  {path.name}")
        if path.name in portable:
            require(digest == portable[path.name] == pins[name][2], f"portable wheel changed: {path.name}")
        else:
            require(all(tag.platform in PLATFORMS for tag in tags), f"wheel is not native ARM64: {path.name}")
            native.append((path.name, name, version, digest))
            floor = max(floor, min(int(tag.platform.split("_")[2]) if tag.platform.startswith("manylinux_") else 17
                                   for tag in compatible))

    require(set(names) == set(pins) and len(names) == 83, "wheelhouse does not match all 83 original pins")
    require(len(native) == 28 and len(portable) == 55, "unexpected native/portable split")
    pending = [(name, "") for name in names]
    visited = set()
    while pending:
        name, extra = pending.pop()
        if (name, extra) in visited:
            continue
        visited.add((name, extra))
        for req in dependencies[name]:
            if req.marker is not None:
                require(not re.search(r"\bplatform_(release|version)\b", str(req.marker)),
                        f"unobserved host marker in {name}: {req}")
                if not req.marker.evaluate(environment={**ENV, "extra": extra}):
                    continue
            target = canonicalize_name(req.name)
            require(req.url is None and target in pins and req.specifier.contains(pins[target][1], prereleases=True),
                    f"missing or incompatible ARM64 dependency of {name}: {req}")
            pending.extend((target, x) for x in req.extras)
    lock = [f"{pin} --hash=sha256:{names[name]}" for name, (pin, _, _) in pins.items()]
    return lock, sums, native, floor


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("original", type=Path)
    parser.add_argument("wheelhouse", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    lock, sums, native, floor = verify(args.original, args.wheelhouse)
    with ThreadPoolExecutor(max_workers=6) as workers:
        provenance = list(workers.map(upstream, native))
    for name, rows in (
        ("requirements-hashed-cp312-linux_aarch64.txt", lock),
        ("WHEELHOUSE_SHA256SUMS", sums),
        ("PYPI_ARM64_PROVENANCE.txt", provenance),
    ):
        with (args.output / name).open("x") as stream:
            stream.write("\n".join(rows) + "\n")
    print(f"{len(lock)} unchanged pins, {len(native)} PyPI hashes, {len(sums)-len(native)} unchanged portable hashes")
    print(f"Mandatory dependencies closed for Linux ARM64 CPython 3.12.3; glibc floor: 2.{floor}")


if __name__ == "__main__":
    main()
