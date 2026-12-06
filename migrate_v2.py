"""One-time migration of pygdo-contacts v1 (gdo_contact owner+user, notes by user) to v2 (cards on pygdo-address).
Usage, from the pygdo root, AFTER a DB dump:  python3 gdo/contacts/migrate_v2.py [protected/config.toml]
Renames the old tables to *_v1 (kept as backup), installs the new ones, copies every card and note (note ids kept)."""
import asyncio
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.insert(0, ROOT)


def main(config: str):
    from gdo.base.Application import Application
    from gdo.base.ModuleLoader import ModuleLoader
    from gdo.install.Installer import Installer
    Application.init(ROOT + '/', config)
    Application.init_common()
    loader = ModuleLoader.instance()
    loader.load_modules_db()
    loader.init_modules(True, True)
    db = Application.db()

    def cols(table: str) -> set:
        res = db.select(f"SELECT COLUMN_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='{table}'", False)
        out = set()
        while (row := res.fetch_row()) is not None:
            out.add(row[0])
        return out

    if 'contact_owner' in cols('gdo_contact'):
        if cols('gdo_contact_v1'):
            sys.exit('gdo_contact_v1 already exists: an earlier run stopped half-way. Check by hand.')
        db.query('RENAME TABLE gdo_contactnote TO gdo_contactnote_v1, gdo_contact TO gdo_contact_v1')
        print('old tables renamed to gdo_contact_v1, gdo_contactnote_v1')
    elif not cols('gdo_contact_v1'):
        sys.exit('nothing to migrate (no v1 tables)')
    # FK names are unique per database: free them for the new tables (the *_v1 copies are plain backups)
    res = db.select("SELECT TABLE_NAME, CONSTRAINT_NAME FROM information_schema.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA=DATABASE() "
                    "AND TABLE_NAME IN ('gdo_contact_v1','gdo_contactnote_v1') AND CONSTRAINT_TYPE='FOREIGN KEY'", False)
    fks = []
    while (row := res.fetch_row()) is not None:
        fks.append(row)
    for table, name in fks:
        db.query(f'ALTER TABLE {table} DROP FOREIGN KEY {name}')

    asyncio.run(Installer.install_modules([loader.load_module_fs('address'), loader.load_module_fs('contacts')]))
    from gdo.address.GDO_Address import GDO_Address
    from gdo.contacts.GDO_Contact import GDO_Contact
    from gdo.contacts.GDO_ContactNote import GDO_ContactNote
    from gdo.core.GDO_User import GDO_User
    missing = [c for c in ('note_contact',) if c not in cols('gdo_contactnote')]
    fk = db.select("SELECT COUNT(*) FROM information_schema.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA=DATABASE() "
                   "AND TABLE_NAME='gdo_contactnote' AND CONSTRAINT_TYPE='FOREIGN KEY'", False).fetch_row()[0]
    if missing or int(fk) < 2:
        sys.exit(f'new tables incomplete (missing {missing}, {fk} FKs on gdo_contactnote): check the install log')
    if int(db.select('SELECT COUNT(*) FROM gdo_contact', False).fetch_row()[0]):
        sys.exit('new gdo_contact is not empty: already migrated?')

    db.begin()
    try:
        cards, notes = {}, 0
        res = db.select('SELECT contact_owner, contact_user, contact_relation, contact_address, contact_created, contact_archived '
                        'FROM gdo_contact_v1 ORDER BY contact_created, contact_owner, contact_user', False)
        rows = []
        while (row := res.fetch_row()) is not None:
            rows.append(row)
        for owner, user, rel, adr, created, archived in rows:
            u = GDO_User.table().get_by_aid(str(user))
            card = GDO_Address.blank({'address_owner': str(owner), 'address_subject': str(user),
                                      'address_name': (u.get_displayname() if u else f'user {user}')[:160],
                                      'address_text': adr}).insert()
            GDO_Contact.blank({'contact_address': card.get_id(), 'contact_relation': rel,
                               'contact_created': str(created), 'contact_archived': str(archived) if archived else None}).insert()
            db.query(f"UPDATE gdo_contact SET contact_created='{created}' WHERE contact_address={int(card.get_id())}")
            cards[(int(owner), int(user))] = card.get_id()
        res = db.select('SELECT note_id, note_owner, note_user, note_text, note_created, note_due, note_done, note_reminded '
                        'FROM gdo_contactnote_v1 ORDER BY note_id', False)
        rows = []
        while (row := res.fetch_row()) is not None:
            rows.append(row)
        for nid, owner, user, text, created, due, done, reminded in rows:
            cid = cards.get((int(owner), int(user)))
            if cid is None:
                raise RuntimeError(f'note #{nid} has no card (owner {owner}, user {user})')
            GDO_ContactNote.blank({'note_id': str(nid), 'note_owner': str(owner), 'note_contact': cid, 'note_text': text,
                                   'note_created': str(created), 'note_due': str(due) if due else None,
                                   'note_done': str(done) if done else None,
                                   'note_reminded': str(reminded) if reminded else None}).insert()
            db.query(f"UPDATE gdo_contactnote SET note_created='{created}' WHERE note_id={int(nid)}")
            notes += 1
        db.commit()
    except Exception:
        db.rollback()
        raise
    print(f'migrated {len(cards)} cards, {notes} notes. Backup tables gdo_contact_v1 / gdo_contactnote_v1 kept.')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'protected/config.toml')
