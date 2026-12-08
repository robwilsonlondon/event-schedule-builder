"""Draw one schedule card (JPEG) per attendee from a schedules JSON file.

Usage:
    python make_schedule_cards.py schedules.json out_dir                  # both layouts, everyone
    python make_schedule_cards.py schedules.json out_dir --layout desktop # one layout
    python make_schedule_cards.py schedules.json out_dir --only "Laura Chen"

Layouts:
    mobile   portrait, one day after another, for a phone
    desktop  landscape, the days side by side, for a laptop or monitor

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

Writes <First>_<Last>_mobile.jpg and <First>_<Last>_desktop.jpg for each attendee, and
contact_sheet.jpg with small versions of all mobile cards (skipped with --only).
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


def stay_lines(att):
    """Arrival, departure and hotel, for the top of the card."""
    dates = " · ".join(x for x in [
        "Arrive " + att["arrive"] if att.get("arrive") else "",
        "Depart " + att["depart"] if att.get("depart") else ""] if x)
    hotel = ", ".join(x for x in [att.get("hotel"), att.get("hotel_address")] if x)
    return dates, hotel


def guest_table(draw, guests, x, y, width, f_head, f_cell, row_h):
    """Ops for an 'At your table' table: Name | Company. Returns (ops, new_y)."""
    ops = [("text", x, y, "At your table", f_head, TEXT)]
    y += row_h + 4
    split = x + int(width * 0.5)
    ops.append(("text", x, y, "Name", f_head, MUTED))
    ops.append(("text", split, y, "Company", f_head, MUTED))
    y += row_h
    ops.append(("hline", x, y - 4, x + width))
    for g in guests:
        name = wrap(draw, g.get("name", ""), f_cell, split - x - 12)
        comp = wrap(draw, g.get("company", ""), f_cell, x + width - split)
        for i in range(max(len(name), len(comp))):
            if i < len(name):
                ops.append(("text", x, y + 2, name[i], f_cell, TEXT))
            if i < len(comp):
                ops.append(("text", split, y + 2, comp[i], f_cell, MUTED))
            y += row_h
        ops.append(("hline", x, y - 2, x + width))
    return ops, y + 6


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
    dates, hotel = stay_lines(att)
    if dates or hotel:
        y += 18
        for ln in wrap(draw, dates, F["title"], W - 2 * PAD):
            ops.append(("text", PAD, y, ln, F["title"], TEXT)); y += 42
        for ln in wrap(draw, hotel, F["where"], W - 2 * PAD):
            ops.append(("text", PAD, y, ln, F["where"], MUTED)); y += 38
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
            if it.get("guests"):
                t_ops, ty = guest_table(draw, it["guests"], PAD + time_w, ty + 10, W - 2 * PAD - time_w,
                                        F["role"], F["where"], 38)
                ops += t_ops
            y = ty + 22
        y += 10
    ops.append(("rule", y)); y += 30
    foot = []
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
        elif op[0] == "hline":
            d.line([op[1], op[2], op[3], op[2]], fill=RULE, width=1)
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


# Desktop: landscape, one column per day
DW = 2400
DPAD = 56
GAP = 36
DF = {
    "event": font("bold", 28), "badge": font("bold", 30), "name": font("bold", 56),
    "sub": font("regular", 28), "head": font("bold", 30), "roles": font("regular", 24),
    "day": font("bold", 32), "time": font("bold", 23), "title": font("bold", 25),
    "role": font("bold", 22), "where": font("regular", 22), "foot": font("regular", 24),
}


def draw_desktop(event, att, path):
    scratch = ImageDraw.Draw(Image.new("RGB", (DW, 10)))
    badge = (att.get("badge") or "").strip()
    colour = BADGE_COLOURS.get(badge.lower(), UNKNOWN)
    sym = att.get("badge_symbol")
    ops = []

    # Name and job title
    y = 120 + 30
    ops.append(("text", DPAD, y, att.get("name", ""), DF["name"], TEXT)); y += 68
    sub = ", ".join(x for x in [att.get("job_title"), att.get("company")] if x)
    if sub:
        ops.append(("text", DPAD, y, sub, DF["sub"], MUTED)); y += 38
    dates, hotel = stay_lines(att)
    if dates or hotel:
        y += 10
        line = dates
        ops.append(("text", DPAD, y, line, DF["title"], TEXT))
        if hotel:
            x = DPAD + (scratch.textlength(line + "     ", font=DF["title"]) if line else 0)
            ops.append(("text", x, y + 2, hotel, DF["where"], MUTED))
        y += 36
    y += 16

    # Roles, in two columns so they stay short
    roles = att.get("roles") or []
    if roles:
        ops.append(("text", DPAD, y, "Your roles", DF["head"], SIGNAL)); y += 46
        per = (len(roles) + 2) // 3
        colw = (DW - 2 * DPAD - 2 * GAP) // 3
        ys = []
        for c, chunk in enumerate([roles[i:i + per] for i in range(0, len(roles), per)]):
            cy, x = y, DPAD + c * (colw + GAP)
            for r in chunk:
                for ln in wrap(scratch, r, DF["roles"], colw):
                    ops.append(("text", x, cy, ln, DF["roles"], TEXT)); cy += 32
                cy += 6
            ys.append(cy)
        y = max(ys) + 18

    # Days side by side
    days = att.get("days", [])
    n = max(len(days), 1)
    colw = (DW - 2 * DPAD - GAP * (n - 1)) // n
    ops.append(("rule", DPAD, y, DW - DPAD)); y += 28
    top, bottoms = y, []
    for i, day in enumerate(days):
        x, cy = DPAD + i * (colw + GAP), top
        ops.append(("text", x, cy, day.get("label", ""), DF["day"], TEXT)); cy += 54
        for it in day.get("items", []):
            t = it.get("start", "") + ("-" + it["end"] if it.get("end") else "")
            tw = scratch.textlength(t + "  ", font=DF["time"])
            ops.append(("text", x, cy, t, DF["time"], MUTED))
            where = it.get("where", "")
            if it.get("note"):
                where = (where + ". " if where else "") + it["note"]
            wl = wrap(scratch, where, DF["where"], colw - tw)
            ops.append(("text", x + tw, cy + 1, wl[0], DF["where"], MUTED)); cy += 29
            for ln in wrap(scratch, " ".join(wl[1:]), DF["where"], colw) if len(wl) > 1 else []:
                ops.append(("text", x, cy, ln, DF["where"], MUTED)); cy += 27
            for ln in wrap(scratch, it.get("title", ""), DF["title"], colw):
                ops.append(("text", x, cy, ln, DF["title"], TEXT)); cy += 31
            if it.get("role"):
                for ln in wrap(scratch, it["role"], DF["role"], colw):
                    ops.append(("text", x, cy, ln, DF["role"], SIGNAL)); cy += 28
            if it.get("guests"):
                t_ops, cy = guest_table(scratch, it["guests"], x, cy + 8, colw, DF["role"], DF["where"], 29)
                ops += t_ops
            cy += 14
        bottoms.append(cy)
        if i:
            ops.append(("vrule", x - GAP // 2, top))
    y = max(bottoms or [top]) + 10
    ops.append(("rule", DPAD, y, DW - DPAD)); y += 28
    foot = "Your contact: " + att["contact"] if att.get("contact") else ""
    if foot:
        ops.append(("text", DPAD, y + 14, foot, DF["foot"], MUTED))
    h = y + 90

    img = Image.new("RGB", (DW, h), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, DW, 120], fill=colour)
    ev = " · ".join(x for x in [event.get("name"), event.get("place"), event.get("dates")] if x)
    d.text((DPAD, 24), ev, font=DF["event"], fill=TEXT)
    label = (badge or "Badge to be confirmed") + (f" · {sym} badge" if sym else "")
    d.text((DPAD, 66), label.upper(), font=DF["badge"], fill=TEXT)
    for op in ops:
        if op[0] == "rule":
            d.line([op[1], op[2], op[3], op[2]], fill=RULE, width=2)
        elif op[0] == "hline":
            d.line([op[1], op[2], op[3], op[2]], fill=RULE, width=1)
        elif op[0] == "vrule":
            d.line([op[1], op[2], op[1], y - 20], fill=RULE, width=2)
        else:
            _, x, ty, txt, fnt, col = op
            d.text((x, ty), txt, font=fnt, fill=col)
    icon = os.path.join(BRAND, "badges", (sym or "").lower() + ".png")
    if sym and os.path.exists(icon):
        ic = Image.open(icon).convert("RGBA")
        img.paste(ic, (DW - DPAD - ic.width, 150), ic)
    logo = os.path.join(BRAND, "logos", "tallyford-logo-reversed.png")
    if os.path.exists(logo):
        lg = Image.open(logo).convert("RGBA")
        lg.thumbnail((260, 70))
        img.paste(lg, (DW - DPAD - lg.width, h - 70), lg)
    img.save(path, "JPEG", quality=90)
    return img


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("schedules"); ap.add_argument("out")
    ap.add_argument("--layout", choices=["mobile", "desktop", "both"], default="both")
    ap.add_argument("--only", help="build the card for one person, by full name")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    data = json.load(open(a.schedules, encoding="utf-8"))
    people = data["attendees"]
    if a.only:
        people = [p for p in people if p["name"].lower() == a.only.strip().lower()]
        if not people:
            sys.exit(f"No schedule for {a.only}. Check the spelling against segments.csv.")
    thumbs = []
    for att in people:
        safe = "_".join(att["name"].split())
        safe = "".join(c for c in safe if c.isalnum() or c in "_-")
        if a.layout in ("mobile", "both"):
            img = draw_card(data.get("event", {}), att, os.path.join(a.out, safe + "_mobile.jpg"))
            t = img.copy(); t.thumbnail((270, 600)); thumbs.append(t)
        if a.layout in ("desktop", "both"):
            draw_desktop(data.get("event", {}), att, os.path.join(a.out, safe + "_desktop.jpg"))
    if thumbs and not a.only:
        cols = 4
        rows = (len(thumbs) + cols - 1) // cols
        th = max(t.height for t in thumbs)
        sheet = Image.new("RGB", (cols * 280 + 10, rows * (th + 10) + 10), (255, 255, 255))
        for i, t in enumerate(thumbs):
            sheet.paste(t, (10 + (i % cols) * 280, 10 + (i // cols) * (th + 10)))
        sheet.save(os.path.join(a.out, "contact_sheet.jpg"), "JPEG", quality=85)
    print(f"Wrote {len(people)} schedules ({a.layout}) to {a.out}")


if __name__ == "__main__":
    main()
