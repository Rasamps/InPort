"""Draws the e-ink screens as 800 x 480 images.

Everything is drawn in the panel's six pure colours with anti-aliasing off, so
the image goes to the display pixel-for-pixel, with no dithering or grey fuzz.
"""

import os
from datetime import datetime, timezone

from PIL import Image, ImageDraw, ImageFont

from .localtime import fmt_time, fmt_day_time
from .names import flag_name, destination_text
from .models import parse_time

W, H = 800, 480

# The six colours the Spectra 6 panel can show.
WHITE, BLACK = (255, 255, 255), (0, 0, 0)
RED, GREEN, BLUE, YELLOW = (255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0)
PALETTE = [WHITE, BLACK, RED, GREEN, BLUE, YELLOW]

# Roughly how those colours look on the real panel (paper-ish white, muted inks).
# Used only for previews on your PC.
SIMULATED = {WHITE: (232, 230, 222), BLACK: (32, 32, 36), RED: (176, 52, 44),
             GREEN: (58, 112, 74), BLUE: (44, 72, 142), YELLOW: (222, 196, 64)}

FONT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts")
_font_cache = {}

REFERENCE_LENGTH_M = 300  # ships are drawn to one shared scale, so sizes compare


def font(weight, size):
    files = {"regular": "Inter-Regular.otf", "medium": "Inter-Medium.otf",
             "semibold": "Inter-SemiBold.otf", "bold": "Inter-Bold.otf",
             "display": "InterDisplay-Bold.otf", "heavy": "InterDisplay-ExtraBold.otf"}
    key = (weight, size)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(os.path.join(FONT_DIR, files[weight]), size)
    return _font_cache[key]


def new_canvas():
    img = Image.new("RGB", (W, H), WHITE)
    d = ImageDraw.Draw(img)
    d.fontmode = "1"  # no anti-aliasing: crisp pixels on e-ink
    return img, d


def fit(d, text, weight, size, max_w, min_size=12):
    """Largest font size (<= size) at which text fits in max_w; truncates as a last resort."""
    while size > min_size and d.textlength(text, font=font(weight, size)) > max_w:
        size -= 1
    f = font(weight, size)
    if d.textlength(text, font=f) > max_w:
        while text and d.textlength(text + "…", font=f) > max_w:
            text = text[:-1]
        text += "…"
    return text, f


def text_w(d, text, f):
    return d.textlength(text, font=f)


# --- Shared pieces ----------------------------------------------------------------

def header(d, ctx):
    d.rectangle([0, 0, W, 46], fill=BLACK)
    d.text((20, 11), "HALIFAX HARBOUR", font=font("bold", 21), fill=WHITE)
    right = f"{ctx['in_port']} in port"
    if ctx.get("total"):
        right += f"   {ctx['index']}/{ctx['total']}"
    f = font("semibold", 18)
    d.text((W - 20 - text_w(d, right, f), 13), right, font=f, fill=WHITE)


def footer(d, ctx):
    d.line([20, 448, W - 20, 448], fill=BLACK, width=1)
    f = font("regular", 15)
    d.text((20, 455), f"Updated {ctx['updated_local']}", font=f, fill=BLACK)
    src = "Data: Open Waters AIS"
    d.text((W - 20 - text_w(d, src, f), 455), src, font=f, fill=BLACK)


def badge(d, x_right, y, text, colour):
    f = font("bold", 18)
    w = text_w(d, text, f) + 24
    d.rounded_rectangle([x_right - w, y, x_right, y + 32], radius=6, fill=colour)
    d.text((x_right - w + 12, y + 6), text, font=f, fill=WHITE)
    return w


def tag_text(card, now):
    if not card.get("tag"):
        return None
    word = "ARRIVED" if card["tag"] == "ARRIVED" else "DEPARTED"
    when = fmt_day_time(parse_time(card.get("tag_time")), now)
    return f"{word} {when}".upper()


# --- Ship card --------------------------------------------------------------------

def draw_hull(d, card, top, bottom):
    length, beam = card.get("length"), card.get("beam")
    if not length:
        f = font("medium", 20)
        d.text((20, top + 30), "Size not broadcast", font=f, fill=BLACK)
        return
    scale = (W - 60) / max(REFERENCE_LENGTH_M, length)
    L = length * scale
    B = max((beam or length / 7) * scale, 10)
    x0 = 30
    cy = top + (bottom - top - 40) / 2 + 4

    # Hull outline from above: square transom aft (left), pointed bow (right).
    shoulder = x0 + L * 0.84
    pts = [(x0, cy - B / 2), (shoulder, cy - B / 2)]
    steps = 12
    for i in range(1, steps + 1):  # curved bow
        t = i / steps
        pts.append((shoulder + (x0 + L - shoulder) * t, cy - B / 2 * (1 - t * t)))
    for i in range(steps - 1, 0, -1):
        t = i / steps
        pts.append((shoulder + (x0 + L - shoulder) * t, cy + B / 2 * (1 - t * t)))
    pts += [(shoulder, cy + B / 2), (x0, cy + B / 2)]
    d.polygon(pts, fill=BLUE, outline=BLACK)

    # Bridge and GPS antenna, from the antenna offsets the ship broadcasts.
    to_stern, to_port = card.get("to_stern"), card.get("to_port")
    if to_stern is not None and to_stern < length:
        ax = x0 + to_stern * scale
        bw = max(8, L * 0.035)
        d.rectangle([ax - bw / 2, cy - B * 0.38, ax + bw / 2, cy + B * 0.38], fill=WHITE, outline=BLACK)
        ay = cy - B / 2 + to_port * scale if to_port is not None and beam else cy
        r = 5
        d.ellipse([ax - r, ay - r, ax + r, ay + r], fill=RED, outline=BLACK)

    # Dimension line.
    y = cy + B / 2 + 14
    d.line([x0, y, x0 + L, y], fill=BLACK, width=2)
    d.line([x0, y - 6, x0, y + 6], fill=BLACK, width=2)
    d.line([x0 + L, y - 6, x0 + L, y + 6], fill=BLACK, width=2)
    label = f"{length:.0f} m long" + (f"  ·  {beam:.0f} m beam" if beam else "")
    f = font("semibold", 18)
    lw = text_w(d, label, f)
    lx = min(max(x0, x0 + L / 2 - lw / 2), W - 20 - lw)
    d.rectangle([lx - 6, y - 2, lx + lw + 6, y + 24], fill=WHITE)
    d.text((lx, y + 1), label, font=f, fill=BLACK)

    note = "to scale"
    nf = font("regular", 14)
    d.text((W - 20 - text_w(d, note, nf), top - 2), note, font=nf, fill=BLACK)


def cell(d, x, y, w, label, value):
    d.text((x, y), label.upper(), font=font("bold", 14), fill=BLUE)
    value = value or "—"
    text, f = fit(d, value, "bold", 26, w - 12, min_size=16)
    d.text((x, y + 20), text, font=f, fill=BLACK)


def fmt_eta(eta, now=None):
    """AIS ETA 'MM-DD HH:MM' (UTC) -> '10 Dec 20:30 UTC'.

    AIS ETAs have no year, and crews often leave an old one set after arriving,
    so an ETA more than 12 hours in the past is hidden.
    """
    try:
        md, hm = eta.split()
        month, day = (int(x) for x in md.split("-"))
        hour, minute = (int(x) for x in hm.split(":"))
        if not (1 <= month <= 12 and 1 <= day <= 31 and hour < 24 and minute < 60):
            return ""
        if now is not None:
            when = None
            for year in (now.year, now.year + 1):  # December ETA for January
                try:
                    cand = datetime(year, month, day, hour, minute, tzinfo=timezone.utc)
                except ValueError:
                    continue
                if (cand - now).total_seconds() > -12 * 3600:
                    when = cand
                    break
            if when is None or (when - now).days > 60:
                return ""
        months = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
        return f"{day} {months[month - 1]} {hm} UTC"
    except (ValueError, AttributeError):
        return ""


def render_ship(card, ctx):
    img, d = new_canvas()
    header(d, ctx)
    now = ctx["now"]

    # Name, with the arrived/departed badge on the right.
    tag = tag_text(card, now)
    name_max = W - 40
    if tag:
        bw = badge(d, W - 20, 62, tag, GREEN if card["tag"] == "ARRIVED" else RED)
        name_max -= bw + 16
    name, f = fit(d, card.get("name") or f"MMSI {card['mmsi']}", "heavy", 52, name_max, 30)
    d.text((20, 54), name, font=f, fill=BLACK)

    # Type and flag.
    y = 120
    tf = font("bold", 22)
    type_name = card.get("type_name", "")
    d.text((20, y), type_name, font=tf, fill=BLUE)
    flag = flag_name(card.get("flag"))
    if flag:
        x = 20 + text_w(d, type_name, tf)
        d.text((x, y), f"   ·   {flag}", font=font("medium", 22), fill=BLACK)

    draw_hull(d, card, 162, 300)

    # Details grid.
    status = card.get("status_name", "")
    if card.get("tag") == "DEPARTED":
        status = "Departed"
    top = 312
    col = (W - 40) / 3
    cell(d, 20, top, col, "Status", status)
    cell(d, 20 + col, top, col * 2, "Destination", destination_text(card.get("destination")))
    top += 66
    draught = card.get("draught")
    cell(d, 20, top, col, "ETA", fmt_eta(card.get("eta", ""), now))
    cell(d, 20 + col, top, col, "Draught", f"{draught:.1f} m" if draught else "")
    ids = f"IMO {card['imo']}" if card.get("imo") else f"MMSI {card['mmsi']}"
    cell(d, 20 + col * 2, top, col, "Call sign / ID", " · ".join(
        x for x in [card.get("callsign"), ids] if x))

    footer(d, ctx)
    return img


# --- Overview ----------------------------------------------------------------------

def render_overview(cards, ctx):
    img, d = new_canvas()
    header(d, ctx)
    now = ctx["now"]
    in_port = [c for c in cards if c.get("tag") != "DEPARTED"]
    departed = [c for c in cards if c.get("tag") == "DEPARTED"]

    if in_port:
        d.text((20, 56), "In port now", font=font("heavy", 36), fill=BLACK)
    else:
        d.text((20, 56), "No large ships in port", font=font("heavy", 36), fill=BLACK)

    cols = [(20, "SHIP"), (320, "TYPE"), (500, "SIZE"), (610, "STATUS")]
    y = 112
    for x, label in cols:
        d.text((x, y), label, font=font("bold", 14), fill=BLUE)
    y += 22

    def row(c, colour):
        nonlocal y
        name, nf = fit(d, c.get("name") or f"MMSI {c['mmsi']}", "bold", 22, 280, 16)
        d.text((20, y), name, font=nf, fill=colour)
        t, tf = fit(d, (c.get("type_name") or "").split(" (")[0], "medium", 19, 170, 14)
        d.text((320, y + 2), t, font=tf, fill=colour)
        size = f"{c['length']:.0f} m" if c.get("length") else "—"
        d.text((500, y + 2), size, font=font("medium", 19), fill=colour)
        if c.get("tag") == "ARRIVED":
            status = "New " + fmt_day_time(parse_time(c.get("tag_time")), now).split()[-1]
            sw = text_w(d, status, font("bold", 17)) + 16
            d.rounded_rectangle([610, y + 1, 610 + sw, y + 27], radius=5, fill=GREEN)
            d.text((618, y + 4), status, font=font("bold", 17), fill=WHITE)
        elif c.get("tag") == "DEPARTED":
            d.text((610, y + 2), "Left " + fmt_day_time(parse_time(c.get("tag_time")), now),
                   font=font("medium", 19), fill=colour)
        else:
            d.text((610, y + 2), c.get("status_name", ""), font=font("medium", 19), fill=colour)
        y += 34

    max_rows = 8
    shown = 0
    for c in in_port:
        if shown == max_rows - (1 if departed else 0):
            break
        row(c, BLACK)
        shown += 1
    if len(in_port) > shown:
        d.text((20, y), f"+ {len(in_port) - shown} more", font=font("medium", 18), fill=BLACK)
        y += 30

    if departed and y < 400:
        y += 8
        d.text((20, y), "DEPARTED IN THE LAST 24 HOURS", font=font("bold", 14), fill=RED)
        y += 22
        for c in departed:
            if y > 410:
                break
            row(c, RED)

    footer(d, ctx)
    return img


# --- Putting it together ------------------------------------------------------------

def build_screens(display_data, now=None):
    """Return a list of (name, Image): the overview first, then one card per ship."""
    now = now or datetime.now(timezone.utc)
    cards = display_data.get("cards", [])
    updated = parse_time(display_data.get("updated")) or now
    in_port = sum(1 for c in cards if c.get("tag") != "DEPARTED")
    total = 1 + len(cards)
    base = {"now": now, "in_port": in_port, "updated_local": fmt_time(updated), "total": total}

    screens = [("overview", render_overview(cards, {**base, "index": 1}))]
    for i, c in enumerate(cards, start=2):
        slug = "".join(ch for ch in (c.get("name") or str(c["mmsi"])).lower() if ch.isalnum())
        screens.append((slug, render_ship(c, {**base, "index": i})))
    return screens


def simulate(img):
    """How the image will roughly look on the e-ink panel (for PC previews)."""
    out = img.copy()
    px = out.load()
    for yy in range(out.height):
        for xx in range(out.width):
            px[xx, yy] = SIMULATED.get(px[xx, yy], px[xx, yy])
    return out


def contact_sheet(screens, simulated=True, cols=2, gap=16):
    rows = (len(screens) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * W + (cols + 1) * gap, rows * H + (rows + 1) * gap), (90, 90, 90))
    for i, (_, img) in enumerate(screens):
        r, c = divmod(i, cols)
        sheet.paste(simulate(img) if simulated else img, (gap + c * (W + gap), gap + r * (H + gap)))
    return sheet
