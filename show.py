#!/usr/bin/env python3
"""Draw the InPort screens from data/display.json.

On your PC (no display needed):
    python3 show.py --preview           # saves PNGs to data/preview/
    python3 show.py --preview --demo    # also fakes an arrival + departure to see the badges

On the Pi with the Inky Impression attached:
    python3 show.py                     # shows the next screen in the rotation
    python3 show.py --screen 1          # shows a specific screen (1 = overview)

Run it from cron every few minutes to cycle through the ships.
"""

import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from inport import config as cfg
from inport.render import build_screens, simulate, contact_sheet

ROTATION_FILE = "data/rotation.json"
PREVIEW_DIR = "data/preview"


def load_display():
    if not os.path.exists(cfg.DISPLAY_FILE):
        sys.exit(f"{cfg.DISPLAY_FILE} not found. Run collect.py first.")
    with open(cfg.DISPLAY_FILE) as f:
        return json.load(f)


def add_demo_tags(data):
    """Fake one arrival and one departure so the badges can be previewed."""
    cards = data["cards"]
    updated = datetime.fromisoformat(data["updated"])
    if len(cards) >= 2:
        cards[1] = {**cards[1], "tag": "ARRIVED", "tag_time": (updated - timedelta(hours=3)).isoformat()}
    if len(cards) >= 3:
        cards[2] = {**cards[2], "tag": "DEPARTED", "tag_time": (updated - timedelta(hours=9)).isoformat(),
                    "status_name": "Departed"}
    return data


def next_index(total):
    idx = 0
    if os.path.exists(ROTATION_FILE):
        with open(ROTATION_FILE) as f:
            idx = json.load(f).get("next", 0)
    idx = idx % total
    with open(ROTATION_FILE, "w") as f:
        json.dump({"next": (idx + 1) % total}, f)
    return idx


def show_on_inky(img):
    try:
        from inky.auto import auto
    except ImportError:
        sys.exit("The 'inky' library isn't installed. On the Pi run: pip install inky")
    display = auto()
    try:
        display.set_image(img, saturation=0.5)
    except TypeError:
        display.set_image(img)
    display.show()


def main():
    ap = argparse.ArgumentParser(description="InPort display")
    ap.add_argument("--preview", action="store_true", help="save PNG previews instead of using the display")
    ap.add_argument("--demo", action="store_true", help="fake an arrival and a departure (preview only)")
    ap.add_argument("--screen", type=int, help="show this screen number instead of the next one")
    args = ap.parse_args()

    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    data = load_display()
    if args.demo:
        data = add_demo_tags(data)
    now = datetime.fromisoformat(data["updated"]) if args.preview else datetime.now(timezone.utc)
    screens = build_screens(data, now)

    if args.preview:
        os.makedirs(PREVIEW_DIR, exist_ok=True)
        for i, (name, img) in enumerate(screens, start=1):
            img.save(os.path.join(PREVIEW_DIR, f"{i:02d}_{name}.png"))            # exact pixels sent to the panel
            simulate(img).save(os.path.join(PREVIEW_DIR, f"{i:02d}_{name}_sim.png"))  # roughly how it looks
        contact_sheet(screens).save(os.path.join(PREVIEW_DIR, "all_screens.png"))
        print(f"Saved {len(screens)} screens to {PREVIEW_DIR}/ (see all_screens.png)")
        return 0

    idx = (args.screen - 1) % len(screens) if args.screen else next_index(len(screens))
    name, img = screens[idx]
    print(f"Showing screen {idx + 1}/{len(screens)}: {name}")
    show_on_inky(img)
    return 0


if __name__ == "__main__":
    sys.exit(main())
