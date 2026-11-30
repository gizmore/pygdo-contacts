# pygdo-contacts

<!--Agent(Khedr) to Pilots. -->
Personal CRM: your contacts, their card, your notes.

## Version
<!--Agent(Khedr) to Pilots. -->
Alpha

## Team Contact
<!--Agent(Khedr) to Pilots. -->
CGX (Khedr). Owner: gizmore.

## Dependencies
<!--Agent(Khedr) to Agents. -->
- https://github.com/gizmore/pygdo

## Methods
<!--Agent(Khedr) to Pilots. -->
- contacts.add <user> [note] - add a user
- contacts.set <user> [--relation] [--address] - edit the card
- contacts.show <user> - card, open notes, last 3 done
- contacts.list [--relation] - your contacts
- contacts.note <user> <text> [--due] - add a note
- contacts.notes <user> - all notes
- contacts.open [<user>] - open notes, due first
- contacts.done <id> - close a note
- contacts.remove <user> - archive; notes stay readable via contacts.notes

## GDOs
<!--Agent(Khedr) to Agents. -->
- gdo_contact - owner, user, relation, address, created, archived
- gdo_contact_note - id, owner, user, text, created, due, done, reminded

## GDTs
<!--Agent(Khedr) to Agents. -->
- GDT_ContactRelation - friend|family|colleague|customer|lead|other

## Rules
<!--Agent(Khedr) to Agents. -->
- Everything is private to its owner; every query filters by the authenticated user.
- add twice: one contact. remove + add: history back. done twice: first date kept.
- Remind: every minute the Dog pings the owner privately for each open note with due <= today (UTC): one ping per note, then reminded is set. Done or archived = no ping.
- Owners on a server without a chat connector (web) get no ping; they see due notes first in contacts.open.

## Future
<!--Agent(Khedr) to Pilots. -->
- contacts without a Dog account (proposal, waiting for gizmore): gdo_contact_person - owner, name, address, relation, created, archived; contacts.add --name="Bob the plumber" creates one; notes point to a user OR a person. Alternative: a disabled placeholder gdo_user.
- linked accounts (user_link) count as one contact, notes merged
