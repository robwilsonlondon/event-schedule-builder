"""Check the event data and, if it is clean, build every schedule card.

Usage (from the repo root):
    python scripts/run.py            # check, then build if there are no open issues
    python scripts/run.py --check    # check only

Reads config/event.json and the four files in data/. Writes output/:
    issues.md        what needs a person's decision (always written)
    schedules.json   every attendee's schedule
    badges.csv       for the badge printer
    cards/           one JPEG per attendee, plus contact_sheet.jpg

Exits with code 1 when there are open issues, so the GitHub Action shows a red cross
until someone fixes the data.
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.join(ROOT, "scripts")
D = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "output")


def files():
    return [os.path.join(D, "sessions.csv"), os.path.join(D, "segments.csv"), os.path.join(D, "dinner_groups.csv")]


def options(cfg):
    rooms = ",".join(f"{k}={v}" for k, v in cfg.get("badge_rooms", {}).items())
    hosts = ",".join(f"{k}={v}" for k, v in cfg.get("badge_hosts", {}).items())
    hotels = ";".join(f"{k}={v}" for k, v in cfg.get("hotels", {}).items())
    opts = ["--event", f'{cfg["name"]}|{cfg["place"]}|{cfg["dates"]}', "--badge-rooms", rooms, "--badge-hosts", hosts,
            "--hotels", hotels]
    meetings = os.path.join(D, "meetings.csv")
    if os.path.exists(meetings):
        opts += ["--meetings", meetings]
    return opts


def main():
    check_only = "--check" in sys.argv
    cfg = json.load(open(os.path.join(ROOT, "config", "event.json"), encoding="utf-8"))
    os.makedirs(OUT, exist_ok=True)
    res = subprocess.run([sys.executable, os.path.join(S, "build_schedules.py"), "check", *files(), *options(cfg)],
                         capture_output=True, text=True, check=True)
    report = json.loads(res.stdout)
    open_issues = [i for i in report["issues"] if not i["type"].startswith("info")]
    info = [i for i in report["issues"] if i["type"].startswith("info")]

    lines = [f'# Data check: {cfg["name"]}', "",
             f'{report["attendees"]} people, {len(open_issues)} open issues, {len(info)} for information.', ""]
    if open_issues:
        lines += ["## Needs a decision", "", "| Who | Issue | Detail |", "| --- | --- | --- |"]
        lines += [f'| {i["who"]} | {i["type"]} | {i["detail"]} |' for i in open_issues]
        lines.append("")
    if info:
        lines += ["## For information", ""] + [f'- {i["who"]}: {i["detail"]}' for i in info] + [""]
    if not open_issues:
        lines.append("All clear. Cards built." if not check_only else "All clear.")
    md = "\n".join(lines)
    open(os.path.join(OUT, "issues.md"), "w", encoding="utf-8").write(md)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        open(summary, "a", encoding="utf-8").write(md + "\n")
    print(md)

    if open_issues:
        sys.exit(1)
    if check_only:
        return
    sched = os.path.join(OUT, "schedules.json")
    subprocess.run([sys.executable, os.path.join(S, "build_schedules.py"), "build", *files(), sched, *options(cfg)], check=True)
    subprocess.run([sys.executable, os.path.join(S, "make_schedule_cards.py"), sched, os.path.join(OUT, "cards")], check=True)


if __name__ == "__main__":
    main()
