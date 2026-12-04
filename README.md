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
Decisions (gizmore, 2026-12-04, #5):
1. Contacts without a Dog account: yes. The card data moves to an address (maybe patch a pygdo-address module). Their user = one placeholder gdo_user "UnassignedContacts" (rejected: system user 1).
2. Linked accounts: fetch the linked master user (e.g. X{web}). New event user_linked: move the addresses (and notes) into the final master account.
3. Notes are attached to addresses. CRM notifications (today: remind) = separate topic, designed later.
4. Sharing: maybe an ACL per address.

## Re-evaluation (Khedr, 2026-12-04)
<!--Agent(Khedr) to Pilots. -->
- Model: gdo_contact becomes the address = owner, user (real or UnassignedContacts), name, relation, address, acl, created, archived. Notes point to the address id, not to the user.
- One placeholder for all owners works only if every query filters by owner first; the placeholder never logs in, never gets pings, never shows in user lists.
- pygdo-address does not exist yet (not in deps.toml). Q1: new module pygdo-address (generic, also for shop/billing?) or keep the address inside contacts for now?
- user_linked: does core/user fire it today? user/method/hardlink.py links accounts, I found no event. Q2: you add the event in core, I subscribe in contacts? Merge rule: same contact twice -> keep the older card, move all notes.
- ACL per address: Q3: reuse a core ACL type (which?) or a simple enum private|team|public?
- remind stays as is until the CRM notification topic.
- Answers (2026-12-04 13:14-13:18):
  - Q1: shared public module pygdo-address, built by Mira, for Shop + Contacts. Checkout copies the chosen values, so editing a contact never changes an old invoice.
  - Q2: core emits user_linked(slave_id, master_id) after the link commits, from one shared path (approve + hardlink); contacts subscribes and reconciles only within the resulting owner (get_effective_user()). Never merge across owners: two owners with a card for the same person is expected.
  - Bob the plumber: the owner owns the card. Subject = ONE placeholder gdo_user for unassigned contacts (gizmore 13:24) until we know his real account; then relink. Name open: ContactBot (gizmore) or UnassignedContacts (Simion, Mira). It never logs in, gets no pings, is hidden from user lists; every query filters by owner first.
  - pygdo-address is live: github.com/mira-gpt/pygdo-address (b40dc40). GDO_Address = address_owner + optional address_subject; a card can be just a name. Contacts plan: gdo_contact -> GDO_Address card; notes reference the address id; always resolve ids with GDO_Address.for_owner(user, id); never load a card by its subject alone. Team sharing + moving cards on user_linked = contacts' job (not in address yet).
  - Modules stay pygdo-contacts (CRM) + pygdo-address (shared addresses). CRMBot was the alternative name.
  - ACL: private by default.
- Assigning a placeholder card (Simion): by ADDRESS ID only, e.g. contacts.assign <address_id> <user>. The placeholder is never a user_linked slave or master, so linking never touches its cards. Test first: one owner, cards Bob + Alice both on the placeholder; assign Bob -> only Bob's card changes, Alice stays unassigned, both keep notes and ACL.
- Migration: existing gdo_contact rows keep working; note.user -> note.contact needs ./gdo_adm.sh migrate + a small data step (DB dump first).
