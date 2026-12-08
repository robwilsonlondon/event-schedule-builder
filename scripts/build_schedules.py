"""Check the event files, then build one schedule per attendee.

Usage:
    python build_schedules.py check SESSIONS.csv SEGMENTS.csv DINNERS.csv [options]
    python build_schedules.py build SESSIONS.csv SEGMENTS.csv DINNERS.csv OUT.json [options]

Options (take the values from references/rules.md):
    --meetings MEETINGS.csv
    --event "Customer Summit 2027|Edinburgh|10 to 13 May 2027"
    --badge-rooms "Thistle=Harbour Suite,Lighthouse=Mezzanine A,Anchor=Mezzanine B,Stag=Florin Room"
    --badge-hosts "Thistle=Laura Chen,Lighthouse=Priya Nair,Anchor=Sam Okafor,Stag=Mikko Salo"

"check" prints a JSON report of problems and changes nothing.
"build" writes OUT.json for make_schedule_cards.py, plus badges.csv next to it.
"""
import argparse
import csv
import difflib
import json
import os
import re
from collections import defaultdict
from datetime import datetime

GROUPS = [("vip attendees", "VIP"), ("nextgen attendees", "NextGen"),
          ("staff for both events", "Staff"), ("analysts", "Analyst")]
BADGE_RE = re.compile(r"^\s*b[ae]dge\s*-?\s*(.+?)\s*$", re.I)
PLACEHOLDER_EMAIL = re.compile(r"^[a-z]{1,3}@[a-z]{1,3}\.[a-z]{2,3}$", re.I)
NOT_A_CLASH = ("break", "lunch")


def norm(name):
    return re.sub(r"[^a-z]", "", (name or "").lower())


def ts(s):
    return datetime.strptime(s.strip(), "%m/%d/%Y %I:%M:%S %p")


def hhmm(t):
    t = (t or "").strip()
    for f in ("%I:%M %p", "%H:%M", "%I %p"):
        try:
            return datetime.strptime(t, f).strftime("%H:%M")
        except ValueError:
            pass
    return t


def parse_segments(raw):
    out = {"group": None, "badge": None, "badge_raw": None, "hotel": None,
           "early": False, "unassigned": False, "tags": set()}
    for seg in [s.strip() for s in (raw or "").split(",") if s.strip()]:
        low = seg.lower()
        m = BADGE_RE.match(seg)
        if m:
            out["badge"], out["badge_raw"] = m.group(1).strip().title(), seg
        elif low.startswith("hotel"):
            out["hotel"] = seg.split("-", 1)[-1].strip()
        elif low == "early arrivals":
            out["early"] = True
        elif low == "unassigned":
            out["unassigned"] = True
        else:
            for key, name in GROUPS:
                if key in low:
                    out["tags"].add(name)
                    break
    for name in ("Staff", "Analyst", "VIP", "NextGen"):
        if name in out["tags"]:
            out["group"] = name
            break
    return out


def kv(arg):
    pairs = dict(x.split("=", 1) for x in (arg or "").split(",") if "=" in x)
    return {k.strip().title(): v.strip() for k, v in pairs.items()}


def load(a):
    sessions = list(csv.DictReader(open(a.sessions, encoding="utf-8-sig")))
    people = []
    for r in csv.DictReader(open(a.segments, encoding="utf-8-sig")):
        p = parse_segments(r.get("Audience Segments", ""))
        p.update(first=r["First Name"].strip(), last=r["Last Name"].strip(),
                 email=(r.get("Email Address") or "").strip(),
                 job_title=(r.get("Job Title") or "").strip(), company=(r.get("Company") or "").strip(),
                 arrive=(r.get("Arrival Date") or "").strip(), depart=(r.get("Departure Date") or "").strip())
        p["name"] = f'{p["first"]} {p["last"]}'
        COMPANIES[norm(p["name"])] = p["company"]
        people.append(p)
    dinners = list(csv.DictReader(open(a.dinners, encoding="utf-8-sig")))
    for d in dinners:
        d["member_list"] = [m.strip() for m in d.get("members", "").split(";") if m.strip()]
    meetings = []
    if a.meetings:
        meetings = list(csv.DictReader(open(a.meetings, encoding="utf-8-sig")))
        for m in meetings:
            m["who"] = [x.strip() for x in m.get("attendees", "").split(";") if x.strip()]
    return sessions, people, dinners, meetings


COMPANIES = {}  # normalised name -> company, filled by load()


def schedule_for(p, sessions, dinners, meetings, rooms, hosts, analysts):
    hosting = [b for b, h in hosts.items() if norm(h) == norm(p["name"])]
    my_dinners = [d for d in dinners if p["name"] in d["member_list"]
                  or p["name"] in (d.get("organiser"), d.get("bill_payer"))]
    items = []
    for s in sessions:
        aud = s.get("Audience", "").strip()
        g = p["group"]
        if aud == "Early Arrivals":
            ok = p["early"]
        elif g == "Staff":
            # Host staff get daytime content for both groups. Evening socials only
            # for the group(s) they are also tagged with, so nobody is in two places.
            evening = ts(s["Session Start Date/Time"]).hour >= 17
            if aud in ("VIP", "NextGen") and evening:
                ok = aud in p["tags"]
            else:
                ok = aud in ("VIP", "NextGen", "Both")
        elif g == "Analyst":
            ok = aud in ("VIP", "Both")
        elif aud == "Both":
            ok = g in ("VIP", "NextGen")
        else:
            ok = aud == g
        if not ok:
            continue
        start, end = ts(s["Session Start Date/Time"]), ts(s["End Date/Time"])
        where, note, role, guests = s["Session Location"].strip(), "", "", []
        codes = {norm(c) for c in (s.get("Speaker Code") or "").split(",") if c.strip()}
        if norm(p["name"]) in codes:
            role = "You are speaking"
        if where.lower() == "your badge room":
            if hosting:
                where = rooms.get(hosting[0], "Room to be confirmed")
                role = f"You are hosting the {hosting[0]} group"
            elif g in ("Staff", "Analyst"):
                continue
            else:
                where = rooms.get(p["badge"] or "", "Room to be confirmed")
                note = f'{p["badge"]} group' if p["badge"] else ""
        if where.lower() == "see your dinner group":
            night = "VIP" if "VIP" in s["Session Name"] else "NextGen"
            d = next((d for d in my_dinners if d["night"] == night), None)
            if d is None:
                if g in ("Staff", "Analyst"):
                    continue
                where = "Dinner group to be confirmed"
            else:
                where = f'{d["restaurant"]}, {d["address"]}'
                note = f'Meet in the {d["meet_in"]}, leave at {hhmm(d["depart_time"])}. Host: {d["organiser"]}.'
                guests = []
                for n in [d.get("bill_payer", "")] + d["member_list"]:
                    n = (n or "").strip()
                    if n and n != p["name"] and n != d["organiser"] and n not in [g_["name"] for g_ in guests]:
                        guests.append({"name": n, "company": COMPANIES.get(norm(n), "")})
                roles = []
                if p["name"] == d["organiser"]:
                    roles.append("You are the organiser")
                if p["name"] == d.get("bill_payer"):
                    roles.append("you are paying the bill" if roles else "You are paying the bill")
                role = " and ".join(roles)
        items.append({"_s": start, "_e": end, "kind": "session", "start": start.strftime("%H:%M"),
                      "end": end.strftime("%H:%M"), "title": s["Session Name"], "where": where,
                      "note": note, "role": role, "guests": guests})
    for m in meetings:
        if p["name"] not in m["who"]:
            continue
        start, end = ts(m["start"]), ts(m["end"])
        others = [x for x in m["who"] if x != p["name"]]
        with_analyst = [x for x in others if norm(x) in analysts]
        if p["group"] == "Analyst":
            role = "Your meeting"
        elif with_analyst:
            role = "Analyst meeting with " + ", ".join(with_analyst)
        else:
            role = "Meeting"
        items.append({"_s": start, "_e": end, "kind": "meeting", "start": start.strftime("%H:%M"),
                      "end": end.strftime("%H:%M"), "title": m["purpose"], "where": m["room"],
                      "note": "With " + ", ".join(others) if others else "", "role": role})
    items.sort(key=lambda x: x["_s"])
    return items, my_dinners


def check(sessions, people, dinners, meetings, rooms, hosts):
    issues = []
    by_name = defaultdict(list)
    for p in people:
        by_name[p["name"].lower()].append(p)
    names = [p["name"] for p in people]
    known = {norm(n) for n in names}
    analysts = {norm(p["name"]) for p in people if p["group"] == "Analyst"}

    def closest(n):
        c = difflib.get_close_matches(n, names, n=1, cutoff=0.8)
        return f" Did you mean {c[0]}?" if c else ""

    for rows in by_name.values():
        if len(rows) > 1:
            issues.append({"type": "duplicate person", "who": rows[0]["name"], "detail": "; ".join(
                f'{r["email"]} [{", ".join(filter(None, [r["group"], r["badge"], "Unassigned" if r["unassigned"] else None]))}]' for r in rows)})
    for p in people:
        if PLACEHOLDER_EMAIL.match(p["email"]):
            issues.append({"type": "placeholder email", "who": p["name"], "detail": p["email"]})
        if p["group"] is None:
            issues.append({"type": "no attendee group", "who": p["name"], "detail": "Not tagged VIP, NextGen, staff or analyst, so no sessions can be chosen"})
        if p["badge"] is None and p["group"] in ("VIP", "NextGen"):
            issues.append({"type": "no badge", "who": p["name"], "detail": "Unassigned, so no workshop room"})
        if p["badge_raw"] and p["badge_raw"].lower().startswith("bedge"):
            issues.append({"type": "info: badge spelling tidied", "who": p["name"], "detail": f'"{p["badge_raw"]}" read as {p["badge"]}'})
    in_group = defaultdict(list)
    for d in dinners:
        for m in d["member_list"]:
            in_group[m.lower()].append(d["group"])
            if norm(m) not in known:
                issues.append({"type": "dinner name not on attendee list", "who": m, "detail": f'Group {d["group"]}.' + closest(m)})
    for name, groups in in_group.items():
        if len(groups) > 1:
            issues.append({"type": "in two dinner groups", "who": name, "detail": ", ".join(groups)})
    nights = {d["night"] for d in dinners}
    for p in people:
        if p["group"] in nights and p["name"].lower() not in in_group:
            issues.append({"type": "no dinner group", "who": p["name"], "detail": f'{p["group"]} attendee not in any {p["group"]} dinner group'})
    for s in sessions:
        for c in (s.get("Speaker Code") or "").split(","):
            if c.strip() and norm(c) not in known:
                issues.append({"type": "speaker not on attendee list", "who": c.strip(), "detail": s["Session Name"]})
    for b, h in hosts.items():
        if norm(h) not in known:
            issues.append({"type": "workshop host not on attendee list", "who": h, "detail": f"{b} group"})
    for m in meetings:
        for w in m["who"]:
            if norm(w) not in known:
                issues.append({"type": "meeting name not on attendee list", "who": w, "detail": m["purpose"] + "." + closest(w)})
    seen = set()
    for p in people:
        if p["group"] is None or p["name"].lower() in seen:
            continue
        seen.add(p["name"].lower())
        items, _ = schedule_for(p, sessions, dinners, meetings, rooms, hosts, analysts)
        mts = [i for i in items if i["kind"] == "meeting"]
        for m in mts:
            for i in items:
                if i is m or i["title"].lower().startswith(NOT_A_CLASH):
                    continue
                if m["_s"] < i["_e"] and i["_s"] < m["_e"]:
                    issues.append({"type": "clash", "who": p["name"], "detail": f'{m["title"]} ({m["start"]} to {m["end"]}) overlaps {i["title"]} ({i["start"]} to {i["end"]}, {m["_s"].strftime("%a")})'})
    return issues


def day_label(d):
    try:
        return datetime.strptime(d, "%m/%d/%Y").strftime("%A %-d %B")
    except ValueError:
        return d


def build(sessions, people, dinners, meetings, event, rooms, hosts, hotels=None):
    hotels = hotels or {}
    seen, out = set(), []
    analysts = {norm(p["name"]) for p in people if p["group"] == "Analyst"}
    for p in people:
        if p["name"].lower() in seen or p["group"] is None:
            continue
        seen.add(p["name"].lower())
        items, my_dinners = schedule_for(p, sessions, dinners, meetings, rooms, hosts, analysts)
        days = defaultdict(list)
        for it in items:
            days[it["_s"].strftime("%A %-d %B")].append({k: v for k, v in it.items() if not k.startswith("_")})
        roles = [f'{it["_s"].strftime("%a")} {it["start"]}: {it["role"]}, {it["title"]}'
                 for it in items if it["role"]]
        contact = next((d["organiser"] for d in my_dinners if d["organiser"] != p["name"]), None)
        label = {"VIP": "VIP", "NextGen": "NextGen", "Staff": "Host", "Analyst": "Analyst"}[p["group"]]
        out.append({"name": p["name"], "company": p.get("company", ""), "job_title": p.get("job_title", ""), "group": p["group"],
                    "badge": label, "badge_symbol": p["badge"] or "To be confirmed",
                    "hotel": p["hotel"], "hotel_address": hotels.get(p["hotel"] or "", ""),
                    "arrive": day_label(p.get("arrive", "")), "depart": day_label(p.get("depart", "")),
                    "contact": contact, "roles": roles,
                    "days": [{"label": k, "items": v} for k, v in days.items()]})
    return {"event": event, "attendees": out}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["check", "build"])
    ap.add_argument("sessions"); ap.add_argument("segments"); ap.add_argument("dinners")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--meetings")
    ap.add_argument("--event", default="Customer event||")
    ap.add_argument("--badge-rooms", default="")
    ap.add_argument("--badge-hosts", default="")
    ap.add_argument("--hotels", default="", help='"Hotel=Address;Hotel=Address"')
    a = ap.parse_args()
    sessions, people, dinners, meetings = load(a)
    rooms, hosts = kv(a.badge_rooms), kv(a.badge_hosts)
    if a.mode == "check":
        rep = check(sessions, people, dinners, meetings, rooms, hosts)
        print(json.dumps({"attendees": len({p['name'].lower() for p in people}), "rows": len(people),
                          "issues": rep}, indent=2, ensure_ascii=False))
        return
    name, place, dates = (a.event.split("|") + ["", "", ""])[:3]
    data = build(sessions, people, dinners, meetings, {"name": name, "place": place, "dates": dates}, rooms, hosts,
                 {k.strip(): v.strip() for k, v in (x.split("=", 1) for x in a.hotels.split(";") if "=" in x)})
    json.dump(data, open(a.out, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    with open(os.path.join(os.path.dirname(os.path.abspath(a.out)), "badges.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["name", "badge", "symbol", "hotel", "roles"])
        for att in data["attendees"]:
            w.writerow([att["name"], att["badge"], att["badge_symbol"], att["hotel"] or "", "; ".join(att["roles"])])
    print(f'Built {len(data["attendees"])} schedules into {a.out}')


if __name__ == "__main__":
    main()
