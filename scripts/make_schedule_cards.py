"""Draw one schedule card (JPEG) per attendee from a schedules JSON file.

Usage:
    python make_schedule_cards.py schedules.json out_dir

schedules.json:
{
  "event": {"name": "Customer Summit 2027", "place": "Edinburgh", "dates": "10 to 13 May 2027"},
  "attendees": [
    {
      "name": "Elena Varga", "company": "Brightwater Utilities", "job_title": "Head of Finance Operations",
      "badge": "VIP", "hotel": "Harbour Hotel", "contact": "Sam Okafor",
      "days": [
        {"label": "Monday 10 May", "items": [
          {"start": "18:30", "end": "19:30", "title": "VIP Welcome Reception", "where": "Atrium Bar", "note": ""}
        ]}
      ]
    }
  ]
}

Writes <First>_<Last>.jpg for each attendee and contact_sheet.jpg with small versions of all cards.
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

W = 1080
PAD = 64
# Tallyford brand tokens (see brand/README.md)
BG = (15, 46, 42)          # pine
TEXT = (255, 255, 255)     # on pine
MUTED = (167, 183, 179)    # muted on pine
RULE = (36, 68, 63)        # line
SIGNAL = (242, 169, 59)    # signal: roles only
BADGE_COLOURS = {
    "vip": (200, 67, 90),       # group-vip
    "nextgen": (47, 111, 203),  # group-nextgen
    "host": (35, 131, 95),      # group-host
    "analyst": (122, 87, 184),  # group-analyst
}
UNKNOWN = (82, 98, 95)
BRAND = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "brand")

FONT_CANDIDATES = {
    "regular": ["DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", "Arial.ttf"],
    "bold": ["DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
             "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", "Arial Bold.ttf"],
}


def font(kind, size):
    for path in FONT_CANDIDATES[kind]:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


F = {
    "event": font("bold", 30), "badge": font("bold", 34), "name": font("bold", 64),
    "sub": font("regular", 32), "day": font("bold", 38), "time": font("bold", 30),
    "title": font("bold", 32), "role": font("bold", 28), "where": font("regular", 28), "foot": font("regular", 26),
}


def wrap(draw, text, fnt, width):
    words, lines, line = (text or "").split(), [], ""
    for w in words:
        test = (line + " " + w).strip()
        if draw.textlength(test, font=fnt) <= width:
            line = test
        else:
            if line:
                lines.append(line)
            line = w
    if line:
        lines.append(line)
    return lines or [""]


def layout(att, draw, accent):
    """Return the list of draw operations and the total height."""
    ops, y = [], 0
    ops.append(("band", y)); y += 150
    y += 50
    for ln in wrap(draw, att.get("name", ""), F["name"], W - 2 * PAD - 150):
        ops.append(("text", PAD, y, ln, F["name"], TEXT)); y += 76
    sub = ", ".join(x for x in [att.get("job_title"), att.get("company")] if x)
    for ln in wrap(draw, sub, F["sub"], W - 2 * PAD):
        ops.append(("text", PAD, y, ln, F["sub"], MUTED)); y += 44
    y += 30
    roles = att.get("roles") or []
    if roles:
        ops.append(("text", PAD, y, "Your roles", F["day"], accent)); y += 56
        for r in roles:
            for ln in wrap(draw, r, F["title"], W - 2 * PAD):
                ops.append(("text", PAD, y, ln, F["title"], TEXT)); y += 42
            y += 6
        y += 24
    time_w = 262
    for day in att.get("days", []):
        ops.append(("rule", y)); y += 28
        ops.append(("text", PAD, y, day.get("label", ""), F["day"], TEXT)); y += 64
        for it in day.get("items", []):
            t = it.get("start", "") + (" - " + it["end"] if it.get("end") else "")
            ops.append(("text", PAD, y, t, F["time"], MUTED))
            ty = y
            for ln in wrap(draw, it.get("title", ""), F["title"], W - 2 * PAD - time_w):
                ops.append(("text", PAD + time_w, ty, ln, F["title"], TEXT)); ty += 42
            if it.get("role"):
                for ln in wrap(draw, it["role"], F["role"], W - 2 * PAD - time_w):
                    ops.append(("text", PAD + time_w, ty, ln, F["role"], accent)); ty += 38
            where = it.get("where", "")
            if it.get("note"):
                where = (where + ". " if where else "") + it["note"]
            for ln in wrap(draw, where, F["where"], W - 2 * PAD - time_w):
                ops.append(("text", PAD + time_w, ty, ln, F["where"], MUTED)); ty += 38
            y = ty + 22
        y += 10
    ops.append(("rule", y)); y += 30
    foot = []
    if att.get("hotel"):
        foot.append("Hotel: " + att["hotel"])
    if att.get("contact"):
        foot.append("Your contact: " + att["contact"])
    for ln in foot:
        ops.append(("text", PAD, y, ln, F["foot"], MUTED)); y += 38
    y += PAD
    return ops, y


def draw_card(event, att, path):
    scratch = ImageDraw.Draw(Image.new("RGB", (W, 10)))
    badge = (att.get("badge") or "").strip()
    colour = BADGE_COLOURS.get(badge.lower(), UNKNOWN)
    accent = SIGNAL
    ops, h = layout(att, scratch, accent)
    img = Image.new("RGB", (W, max(h, 800)), BG)
    d = ImageDraw.Draw(img)
    for op in ops:
        if op[0] == "band":
            d.rectangle([0, op[1], W, op[1] + 150], fill=colour)
            ev = " · ".join(x for x in [event.get("name"), event.get("place"), event.get("dates")] if x)
            d.text((PAD, op[1] + 30), ev, font=F["event"], fill=TEXT)
            sym = att.get("badge_symbol")
            label = (badge or "Badge to be confirmed") + (f" · {sym} badge" if sym else "")
            d.text((PAD, op[1] + 80), label.upper(), font=F["badge"], fill=TEXT)
            icon = os.path.join(BRAND, "badges", (sym or "").lower() + ".png")
            if sym and os.path.exists(icon):
                ic = Image.open(icon).convert("RGBA")
                img.paste(ic, (W - PAD - ic.width, op[1] + 190), ic)
        elif op[0] == "rule":
            d.line([PAD, op[1], W - PAD, op[1]], fill=RULE, width=2)
        else:
            _, x, y, txt, fnt, col = op
            d.text((x, y), txt, font=fnt, fill=col)
    logo = os.path.join(BRAND, "logos", "tallyford-logo-reversed.png")
    if os.path.exists(logo):
        lg = Image.open(logo).convert("RGBA")
        lg.thumbnail((300, 80))
        img.paste(lg, (W - PAD - lg.width, img.height - PAD - lg.height + 10), lg)
    img.save(path, "JPEG", quality=90)
    return img


def main():
    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    data = json.load(open(src, encoding="utf-8"))
    thumbs = []
    for att in data["attendees"]:
        safe = "_".join(att["name"].split())
        safe = "".join(c for c in safe if c.isalnum() or c in "_-")
        img = draw_card(data.get("event", {}), att, os.path.join(out, safe + ".jpg"))
        t = img.copy(); t.thumbnail((270, 600)); thumbs.append(t)
    if thumbs:
        cols = 4
        rows = (len(thumbs) + cols - 1) // cols
        th = max(t.height for t in thumbs)
        sheet = Image.new("RGB", (cols * 280 + 10, rows * (th + 10) + 10), (255, 255, 255))
        for i, t in enumerate(thumbs):
            sheet.paste(t, (10 + (i % cols) * 280, 10 + (i // cols) * (th + 10)))
        sheet.save(os.path.join(out, "contact_sheet.jpg"), "JPEG", quality=85)
    print(f"Wrote {len(thumbs)} cards to {out}")


if __name__ == "__main__":
    main()
