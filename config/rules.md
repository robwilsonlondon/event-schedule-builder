# Event schedule rules

These are the rules for turning the event's files into personal schedules. Read them before the first run, and change them here, not in the chat, when the event changes.

## Event settings

- Event: Customer Summit 2027
- Place: Edinburgh
- Dates: 10 to 13 May 2027
- Badge rooms for the benchmark workshops:
  - Thistle: Harbour Suite
  - Lighthouse: Mezzanine A
  - Anchor: Mezzanine B
  - Stag: Florin Room
- Workshop hosts, one per badge group:
  - Thistle: Laura Chen
  - Lighthouse: Priya Nair
  - Anchor: Sam Okafor
  - Stag: Mikko Salo

Pass these to the build script as `--event "Name|Place|Dates"`, `--badge-rooms "Symbol=Room,..."` and `--badge-hosts "Symbol=Name,..."`.

## Reading the segment export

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
- Location "See your dinner group": replace with the person's restaurant and address, where to meet, departure time and host. Host staff only see a group dinner if they organise it, pay for it or are listed in it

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

- One JPEG per person, named First_Last.jpg, plus a contact sheet
- Top band colour by group: VIP pink, NextGen blue, host green, analyst purple, unknown grey
- Band text: event, place and dates; then group and badge symbol
- 24-hour times. Locations exactly as in the files
- Footer: hotel and the person's contact (their dinner host)
- Also write badges.csv for the badge printer: name, group, symbol, hotel and roles

## Writing

UK English. Short plain lines. No em dashes. Never invent a session, room, time, restaurant or person.
