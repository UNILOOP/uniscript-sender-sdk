import argparse
from pathlib import Path

from . import EXT, FEATURES, build

cli = argparse.ArgumentParser()
cli.add_argument("--sdk", choices=["reference", "all", *EXT], default="reference")
cli.add_argument("--output", type=Path, default=Path("build/docs"))
cli.add_argument("--features", action="store_true")
args = cli.parse_args()
if args.features:
    print("\n".join(sorted(FEATURES)))
else:
    languages = (
        {key: f"../{key}/index.html" for key in ["reference", *EXT]}
        if args.sdk == "all"
        else None
    )
    for lang in languages or [args.sdk]:
        html, md = build(lang, languages=languages)
        dest = args.output / lang
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "index.html").write_text(html)
        (dest / "reference.md").write_text(md)
        print(dest)

    if languages:
        # Pages serves the Python quickstart directly at the project root. Its
        # language links start one directory higher than the offline guides.
        root_links = {key: f"{key}/index.html" for key in languages}
        html, _ = build("python", languages=root_links)
        (args.output / "index.html").write_text(html)
