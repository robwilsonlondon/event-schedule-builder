# Event schedule rules

These are the rules for turning the event's files into personal schedules. Read them before the first run, and change them here, not in the chat, when the event changes.

Two more files sit alongside this one:

- `hotels-and-travel.md`: the hotels, their addresses, and when each person arrives and leaves
- `attendees.md`: a profile of every company, analyst and host, for questions about the people someone is meeting

## How a schedule is decided

Four raw exports go in. One card per person comes out. Every line on a card can be traced back to a row in one of these files.

### The raw data

| File | One row is | What it decides |
| --- | --- | --- |
| `segments.csv` | A person | Who they are: job title, company, group, badge, hotel, arrival and departure dates |
| `sessions.csv` | A session | What is on, when, where and for which audience |
| `dinner_groups.csv` | A dinner | Where each person eats, who organises and who pays |
| `meetings.csv` | A meeting | Briefings, dry runs and one-to-ones outside the main agenda |

`event.json` adds the fixed facts: event name, badge rooms and workshop hosts.

### The decisions, in order

1. **Check the data first.** Look for duplicates, missing tags, missing badges, misspelt names and clashes. If anything needs a judgement, stop and ask a person. Nothing is built from data with open questions.
2. **Work out who each person is.** Read their segment tags to set their group (VIP, NextGen, host staff or analyst), badge symbol, hotel and early arrivals invite.
3. **Pick their sessions.** Match each session's audience to the person's group. Host staff get daytime sessions for both groups, but only their own group's evening socials.
4. **Fill in the personal locations.** Replace "Your badge room" with the room for their badge. Replace "See your dinner group" with their restaurant, meeting point, departure time and host.
5. **Add their roles.** Mark where they are speaking, hosting a workshop, organising or paying for a dinner, or in a meeting.
6. **Build the outputs.** One card per person, a contact sheet and a badge list for the printer.

### Why it works this way

- **People decide, the rules apply.** The rules handle the routine cases. Anything ambiguous goes back to the event team instead of being guessed.
- **One source of truth.** The cards, the badge list and any answer from Claude come from the same files, so they never disagree.
- **Change the data, not the cards.** To fix a schedule, fix the row in the source file and rebuild. Every change is in the repo history.

## Event settings

- Event: Customer Summit 2027
- Place: Edinburgh
- Dates: 10 to 13 May 2027
- Badge rooms for the benchmark workshops:
  - Thistle: Harbour Suite
  - Lighthouse: Mezzanine A
  - Anchor: Mezzanine B
  - Stag: Florin Room
- Workshop hosts, one per badge group. Hosts must be from the Customer Success team:
  - Thistle: Tom Reilly
  - Lighthouse: Kai Virtanen
  - Anchor: Sam Okafor
  - Stag: Ana Ruiz

- Hotels:
  - Harbour Hotel: 22 Quayside Walk, Edinburgh EH6 7QX
  - Castle View: 9 Ramsay Terrace, Edinburgh EH1 2NL

Pass these to the build script as `--event "Name|Place|Dates"`, `--badge-rooms "Symbol=Room,..."`, `--badge-hosts "Symbol=Name,..."` and `--hotels "Hotel=Address;..."`.

## Reading the segment export

Each person's row also has a Job Title, a Company, an Arrival Date and a Departure Date. These go at the top of their card, with their hotel and its address.

Each person's "Audience Segments" cell is a comma-separated list. Read each item like this:

| Segment looks like | Means |
| --- | --- |
| VIP Attendees | VIP group |
| NextGen Attendees | NextGen group |
| ... Staff for Both Events | Host staff, at both events |
| Analysts | Analyst programme (no customer schedule) |
| Badge - Thistle, Badge-Thistle, Bedge-Thistle | Badge symbol Thistle. "Bedge" is a known typo |
| Unassigned | No badge yet |
| Hotel - Harbour Hotel | Their hotel |
| Early Arrivals | Invited to the early arrivals tour |

## Who goes to which session

- Audience "VIP": VIP attendees, analysts and host staff
- Audience "NextGen": NextGen attendees and host staff
- Audience "Both": VIP and NextGen attendees, analysts and host staff
- Host staff get daytime sessions for both groups, but evening socials only for the group they are also tagged with (VIP Attendees or NextGen Attendees), so nobody is booked in two places
- Audience "Early Arrivals": only people tagged Early Arrivals
- Location "Your badge room": replace with the room for the person's badge symbol. No badge: "Room to be confirmed"
- Location "See your dinner group": replace with the person's restaurant and address, where to meet, departure time and host, then an "At your table" table of Name and Company for everyone else in the group (bill payer and members, not the host, who is already named). Host staff only see a group dinner if they organise it, pay for it or are listed in it

## Roles

A card shows a person's role on the line where it happens, and lists all their roles at the top under "Your roles".

- **Speaking:** the person's name is in the session's Speaker Code. Codes are names with the spaces taken out ("LauraChen"), so match them that way
- **Hosting a workshop:** the person is the host for a badge group. They see the room of the group they host, not their own badge room
- **Dinner:** organiser, bill payer, or both, from the dinner groups file
- **Meetings:** every row in the meetings file the person is in, with who else is there. If another attendee is an analyst, the role reads "Analyst meeting with [name]"

## Checks before building

Stop and ask the user about each of these. Never fix them silently.

- The same person listed twice
- Placeholder emails such as a@a.com
- No VIP, NextGen, staff or analyst tag
- VIP or NextGen attendee with no badge
- A dinner group name that is not on the attendee list (suggest the closest name)
- An attendee in two dinner groups, or in none for their night
- A speaker code, workshop host or meeting name that is not on the attendee list
- A clash: a meeting that overlaps a session the person should be in (breaks and lunch don't count)

Report tidied badge spellings ("Bedge") as information only.

## Cards

- Two JPEGs per person, plus a contact sheet of the mobile versions:
  - Mobile: First_Last_mobile.jpg. Portrait, one day after another, for a phone
  - Desktop: First_Last_desktop.jpg. Landscape, the four days side by side, for a laptop or monitor
- Under the band: name, job title and company, arrival and departure days, then hotel and address
- Top band colour by group: VIP pink, NextGen blue, host green, analyst purple, unknown grey
- Band text: event, place and dates; then group and badge symbol
- 24-hour times. Locations exactly as in the files
- Footer: the person's contact (their dinner host)
- Also write badges.csv for the badge printer: name, group, symbol, hotel and roles

## Answering in the chat

When someone asks for their schedule:

1. Ask who they are if they have not said, and match the name to `segments.csv`.
2. Give their schedule day by day in the reply, with their roles first.
3. End with a download offer, in these words:
   > Want a copy to keep? I can give you a **mobile version** (portrait, one day after another, for your phone) or a **desktop version** (landscape, all four days side by side).
4. Build the version they pick and attach the file:
   ```
   python scripts/build_schedules.py build data/sessions.csv data/segments.csv data/dinner_groups.csv schedules.json --event "..." --badge-rooms "..." --badge-hosts "..." --hotels "..." --meetings data/meetings.csv
   python scripts/make_schedule_cards.py schedules.json cards --layout mobile --only "First Last"
   ```
   Use `--layout desktop` for the desktop version, or `--layout both` if they want both.
5. If they ask about the people they are meeting, use `attendees.md` and follow its rules on who can see what. For hotel or travel questions, use `hotels-and-travel.md`.
6. If the files cannot be built in the chat, say so plainly and point them to the event team. Never describe a card that was not made.

## Writing

UK English. Short plain lines. No em dashes. Never invent a session, room, time, restaurant or person.
