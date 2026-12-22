"""Build a tagged release from tracked files without modifying the source tree."""
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
BASE = "0.1.0"
LATEST = 'tag=$(gh release view -R "$repo" --json tagName --jq .tagName)'


def version(tag):
    if not re.fullmatch(r"v(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)", tag):
        raise ValueError("Expected a stable tag such as v1.2.3")
    return tag[1:]


def stamp(root, v):
    sdk = root / "sdks"
    for name in (
        "ruby/lib/uniscript/version.rb", "python/pyproject.toml", "go/client.go",
        "java/pom.xml", "java/build", "java/test", "java/driver",
        "java/tools/check_examples.py",
        "dotnet/src/Uniscript.Sender.csproj",
    ):
        path = sdk / name
        text = path.read_text()
        if BASE not in text:
            raise ValueError(f"Missing base version in {name}")
        path.write_text(text.replace(BASE, v))
    for name in ("package.json", "package-lock.json"):
        path = sdk / "node" / name
        data = json.loads(path.read_text())
        data["version"] = v
        if name == "package-lock.json":
            data["packages"][""]["version"] = v
        path.write_text(json.dumps(data, indent=2))
    composer = sdk / "php/composer.json"
    composer.write_text(json.dumps({**json.loads(composer.read_text()), "version": v}, indent=4))
    for guide in sdk.glob("*/README.md"):
        text = guide.read_text().replace(BASE, v).replace(LATEST, f"tag=v{v}")
        guide.write_text(text)


def collect(root, out, v):
    packages = root / "build/packages"
    files = {
        "uniscript-sender.gem": f"uniscript-sender-{v}.gem",
        "uniscript-sender-go.tar.gz": f"uniscript-sender-go-{v}.tar.gz",
        "uniscript-sender-php.zip": f"uniscript-sender-php-{v}.zip",
        f"uniscript_sender-{v}-py3-none-any.whl": None,
        f"uniscript-sender-{v}.jar": None,
        f"uniscript-sender-{v}.tgz": None,
        f"Uniscript.Sender.{v}.nupkg": None,
    }
    if {p.name for p in packages.iterdir()} != set(files):
        raise ValueError(f"Unexpected package set: {sorted(p.name for p in packages.iterdir())}")
    for name, target in files.items():
        shutil.copyfile(packages / name, out / (target or name))
    shutil.copyfile(root / "sdks/java/pom.xml", out / f"uniscript-sender-{v}.pom")
    docs = root / "build/sender-docs.zip"
    with ZipFile(docs) as archive:
        for lang in ("reference", "ruby", "python", "go", "java", "node", "php", "dotnet"):
            page = archive.read(f"{lang}/index.html")
            if lang != "reference" and f"tag=v{v}".encode() not in page:
                raise ValueError(f"Missing installation instructions for {lang}")
    shutil.copyfile(docs, out / f"uniscript-sender-docs-{v}.zip")
    sums = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in sorted(out.iterdir())]
    (out / "SHA256SUMS").write_text("".join(sums))


def build(tag):
    v = version(tag)
    dest = ROOT / "build/release" / tag
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        raise FileExistsError(f"Move the existing {dest} before rebuilding")
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        root = Path(tmp) / "source"
        paths = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
        for name in filter(None, paths):
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / name, root / name)
        stamp(root, v)
        subprocess.run(["make", "packages", "docs-archive"], cwd=root, check=True)
        out = Path(tmp) / "assets"
        out.mkdir()
        collect(root, out, v)
        out.rename(dest)
    print(dest)


if __name__ == "__main__":
    build(sys.argv[1])
