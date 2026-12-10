# Event schedule builder

One source of truth for a customer event. Every attendee gets a personal schedule card showing where they need to be, and what they are doing there: speaking, hosting a workshop, organising a dinner or meeting an analyst.

All data in this repo is invented for demonstration.

## Background

This is a rebuild of a tool I made for Basware's most recent customer event: 200 people over three days, with two customer audiences, analysts, sponsors, a group of prospects and two teams of CSMs.

I also built an event app in Cvent covering the general agenda, but senior Basware stakeholders needed more than that. They had analyst interviews, prospect meetings, speaking rehearsals and hosting duties on top of the main programme, and explaining all of it to each person individually wasn't realistic.

So I built a Claude agent that gave each of them a personal schedule for the three days, downloadable to desktop or mobile, showing where they needed to be, who they were meeting and what they were doing there.

This version is lighter, but the mechanics are the same: several data sets feed into one repo, which is checked, turned into schedule cards and synced to Claude so anyone on the team can ask it questions. It's one example of using AI tactically to solve a specific operational problem.

## How it works

1. The event team keeps four files in `data/`, exported from the event platform and planning sheets:
   - `sessions.csv`: every session, with its audience and speakers
   - `segments.csv`: every person, with their group, badge and hotel
   - `dinner_groups.csv`: restaurants, departure times, organisers, bill payers and members
   - `meetings.csv`: analyst briefings, dry runs and one-to-ones
2. `brand/` holds the Tallyford logo, badge symbols and colours, so every card is on brand.
3. `config/rules.md` explains in plain English how those files become a schedule. `config/hotels-and-travel.md` covers where everyone stays and when, and `config/attendees.md` holds a profile of every attendee for briefing questions. `config/event.json` holds the event name, badge rooms and workshop hosts.
4. Every change to the data runs a GitHub Action:
   - it checks the data first (duplicates, missing badges, misspelt names, clashes)
   - if anything needs a decision, the run fails and the summary lists it
   - when the data is clean, it builds a mobile and a desktop card per person, a contact sheet and a badge list, ready to download from the run
5. The same repo feeds a Claude Project, so anyone on the event team can ask "Where should Laura be at 13:00 on Tuesday?" and get the answer from the same files.

## Why a repo

- **One version of the truth.** The cards, the badge list and Claude's answers all come from the same files.
- **Every change is recorded.** Who moved a dinner group, and when, is in the history.
- **Changes can be reviewed.** A CSM can propose a change and the event lead approves it.
- **It is reusable.** The next event copies the repo and changes the data and the rules, not the code.

## Run it yourself

```
pip install -r requirements.txt
python scripts/run.py           # check, then build into output/
python scripts/run.py --check   # check only
```
