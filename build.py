#!/usr/bin/env python3
"""Build modSynth 2: wavetables, panel, presets, preview, package.

    python build.py            write modSynth/ and docs/panel.png, then check them
    python build.py --check    build elsewhere and compare with what is committed
    python build.py --package  also write dist/modSynth-<version>.dslibrary
"""

import argparse
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import instrument  # noqa: E402
import panel  # noqa: E402
import preview  # noqa: E402
import validate  # noqa: E402
import wavetables  # noqa: E402

LIBRARY = ROOT / "modSynth"
SHOWN = 520  # panel rows left visible above the player's keyboard at full size


def build(library, picture):
    library.mkdir(parents=True, exist_ok=True)
    wavetables.build(library)
    panel.build(library)
    instrument.build(library)
    drawn = preview.render(library / "modSynth 2.dspreset")
    drawn = drawn.crop((0, 0, drawn.width, SHOWN * preview.SCALE))
    # Cover: the filter, square, straight from the panel.
    left = 450 * preview.SCALE
    side = 250 * preview.SCALE
    drawn.crop((left, 6, left + side, 6 + side)).resize((500, 500), Image.LANCZOS).save(library / "Images" / "cover.png")
    picture.parent.mkdir(parents=True, exist_ok=True)
    drawn.save(picture)


def files(folder):
    return {p.relative_to(folder).as_posix(): p for p in sorted(folder.rglob("*")) if p.is_file()}


def same(a, b):
    if a.suffix == ".png":
        one, two = (np.asarray(Image.open(p).convert("RGBA"), int) for p in (a, b))
        return one.shape == two.shape and np.abs(one - two).max() <= 2
    if a.suffix == ".wav":
        one, two = (np.frombuffer(p.read_bytes()[44:], "<i2").astype(int) for p in (a, b))
        return one.shape == two.shape and np.abs(one - two).max() <= 1
    return a.read_bytes() == b.read_bytes()


def drift():
    with tempfile.TemporaryDirectory() as folder:
        fresh = Path(folder)
        build(fresh / "modSynth", fresh / "docs" / "panel.png")
        built = files(fresh)
        kept = {f"modSynth/{name}": path for name, path in files(LIBRARY).items()}
        kept["docs/panel.png"] = ROOT / "docs" / "panel.png"
        found = [f"{name}: not committed" for name in built.keys() - kept.keys()]
        found += [f"{name}: no longer built" for name in kept.keys() - built.keys()]
        found += [f"{name}: differs from the build" for name in built.keys() & kept.keys() if not same(built[name], kept[name])]
        return sorted(found)


def package():
    target = ROOT / "dist" / f"modSynth-{instrument.VERSION}.dslibrary"
    target.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, path in files(LIBRARY).items():
            entry = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = 0o644 << 16
            archive.writestr(entry, path.read_bytes())
        archive.writestr(zipfile.ZipInfo("LICENSE", (2026, 1, 1, 0, 0, 0)), (ROOT / "LICENSE").read_bytes())
    return target


def main():
    options = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    options.add_argument("--check", action="store_true")
    options.add_argument("--package", action="store_true")
    chosen = options.parse_args()

    if not chosen.check:
        build(LIBRARY, ROOT / "docs" / "panel.png")
    problems = (drift() if chosen.check else []) + validate.check_library(LIBRARY)
    for problem in problems:
        print(problem, file=sys.stderr)
    if problems:
        return 1
    print(f"{len(files(LIBRARY))} files checked against the Decent Sampler {validate.GUIDE} guide")
    if chosen.package:
        print(package().relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
