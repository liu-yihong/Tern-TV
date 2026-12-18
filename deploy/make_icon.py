# SPDX-License-Identifier: GPL-3.0-or-later
"""Deploy the Tern TV brand images from the mascot art (no redrawing).

The artwork lives in `mascot/`; this copies the 300x200 EmulationStation image
to `deploy/tern-tv.png` (unpacked to ports_scripts/images/tern-tv.png) and the
64/128/256/512 app icons to `deploy/icons/`.  Run from anywhere:

    python tern-tv/deploy/make_icon.py
"""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "mascot"
DEPLOY = ROOT / "deploy"


def main():
    shutil.copyfile(SRC / "tern-tv.png", DEPLOY / "tern-tv.png")
    icons = DEPLOY / "icons"
    icons.mkdir(exist_ok=True)
    for size in (64, 128, 256, 512):
        shutil.copyfile(SRC / f"tern-tv-icon-{size}.png", icons / f"tern-tv-icon-{size}.png")
    print("mascot images deployed -> deploy/tern-tv.png + deploy/icons/")


if __name__ == "__main__":
    main()
