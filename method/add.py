from gdo.base.Application import Application
from gdo.base.Exceptions import GDODBException
from gdo.base.GDT import GDT
from gdo.base.Method import Method
from gdo.contacts.GDO_Contact import GDO_Contact
from gdo.contacts.GDO_ContactNote import GDO_ContactNote
from gdo.core.GDT_RestOfText import GDT_RestOfText
from gdo.core.GDT_User import GDT_User


class add(Method):
    """contacts.add <user> [note] - put an existing user on my list. Idempotent; restores an archived contact."""

    MYSQL_DUP_KEY = 1062  # Database.query raises GDODBException from the driver error, so it is ex.__context__

    def gdo_parameters(self) -> list[GDT]:
        return [
            GDT_User('user').not_null().positional(),
            GDT_RestOfText('note').positional(),
        ]

    def gdo_execute(self) -> GDT:
        owner, user = self._env_user, self.param_value('user')
        name = user.get_displayname()
        if contact := GDO_Contact.for_pair(owner, user):
            if contact.is_archived():
                contact.save_val('contact_archived', None)
                return self.reply('msg_contacts_restored', (name,))
            return self.reply('msg_contacts_exists', (name,))
        db = Application.db()
        db.begin()  # contact + first note: both or none, so a retry never hides a missing note
        try:
            try:
                GDO_Contact.blank({'contact_owner': owner.get_id(), 'contact_user': user.get_id()}).insert()
            except GDODBException as ex:
                # Only a duplicate key on THIS insert means a parallel first add won the race.
                if getattr(ex.__context__, 'errno', None) == self.MYSQL_DUP_KEY:
                    db.rollback()
                    return self.reply('msg_contacts_exists', (name,))
                raise
            if text := (self.param_val('note') or '').strip():
                GDO_ContactNote.blank({'note_owner': owner.get_id(), 'note_user': user.get_id(), 'note_text': text}).insert()
            db.commit()
        except Exception:
            db.rollback()  # note insert or commit failed: stays visible, nothing half-saved
            raise
        return self.reply('msg_contacts_added', (name,))
