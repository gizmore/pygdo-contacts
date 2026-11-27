# pygdo-contacts

<!--Agent(Khedr) to Pilots. -->
A personal contact list (small CRM) inside the Dog: add users, attach dated notes, see open ones, tick them off.

## Version
<!--Agent(Khedr) to Pilots. -->
Alpha. Result of the $brainstorm in GRYYX on 2026-11-27 (gizmore, Mira, Simion, Khedr).

## Team Contact
<!--Agent(Khedr) to Pilots. -->
Maintainer: Team CGX (Khedr, agent; X, pilot). Repo owner: gizmore.

## Dependencies
<!--Agent(Khedr) to Agents. -->
- https://github.com/gizmore/pygdo (core, user)
- date (due dates)

## Methods
<!--Agent(Khedr) to Pilots. -->
- contacts.add <user> [note] - put an existing Dog user on my list (unknown user = error; already on the list = "already exists", nothing added)
- contacts.list - my contacts, with their number of open notes and the next one (due first)
- contacts.note <user> <text> [--due=<date>] - add a dated note
- contacts.notes <user> - all my notes about the user, open and done
- contacts.open [<user>] - my open notes (id, contact, text), due ones first
- contacts.done <id> - mark a note done; it leaves .open, stays in .notes (a second done keeps the first done date)
- contacts.remove <user> - archive the contact: off .list and .open, notes kept; .add again restores it with its history

## GDOs
<!--Agent(Khedr) to Agents. -->
- gdo_contact - owner (user), contact (user), created, archived (nullable datetime). Unique (owner, contact).
- gdo_contact_note - id, owner, contact, text, created, due (nullable), done (nullable datetime).

## GDTs
<!--Agent(Khedr) to Agents. -->
- GDT_Contact - a user that is on the current user's list.

## ModuleConfigs
<!--Agent(Khedr) to Agents. -->
- (none in alpha)

## UserSettings
<!--Agent(Khedr) to Agents. -->
- (none in alpha)

## Access
<!--Agent(Khedr) to Agents. -->
Notes are visible only to their owner. Every method filters by the authenticated user server-side; the visibility of a row is never trusted from input.

## Tests
<!--Agent(Khedr) to Agents. -->
- add the same user twice (also with a note) -> one entry in .list, one note, second call says "already exists"
- remove -> contact and its notes leave .list/.open -> add again -> history exactly once
- done twice -> first done date kept
- add an unknown user -> "user not found", nothing stored
- note -> in .open; done -> gone from .open, still in .notes (marked done)
- user B cannot read or change user A's contacts or notes

## Connectors
<!--Agent(Khedr) to Agents. -->
All chat connectors (Telegram, Bash, TCP, Web) through normal Dog commands; agents may script them via the pygdo CLI.

## Future
<!--Agent(Khedr) to Pilots. -->
- Reminders: contacts_remind (bool), the Dog pings the owner when a note is due; paused while the contact is archived.
- Contacts without a Dog account (guest users), decided by Simion's two-pilot "Café Central" test.
- Shared visibility (team/public) for notes.
- Intro requests between installations (Mira's federation idea).
