from gdo.address.GDO_Address import GDO_Address
from gdo.base.Application import Application
from gdo.base.GDT import GDT
from gdo.base.Method import Method
from gdo.contacts.GDO_Contact import GDO_Contact
from gdo.contacts.GDO_ContactNote import GDO_ContactNote
from gdo.core.GDT_RestOfText import GDT_RestOfText
from gdo.core.GDT_User import GDT_User


class add(Method):
    """crm.add <user> [note] - a card for an existing user. Idempotent; restores an archived card."""

    @classmethod
    def gdo_trigger(cls) -> str:
        return 'crm.add'

    def gdo_parameters(self) -> list[GDT]:
        return [
            GDT_User('user').not_null().positional(),
            GDT_RestOfText('note').positional(),
        ]

    def gdo_execute(self) -> GDT:
        owner, user = GDO_Contact.owner_of(self._env_user), self.param_value('user')
        name = user.get_displayname()
        if GDO_Contact.is_bot(user):
            return self.reply('err_contacts_bot')
        if contact := GDO_Contact.for_pair(owner, user):
            if contact.is_archived():
                contact.save_val('contact_archived', None)
                return self.reply('msg_contacts_restored', (contact.display_name(),))
            return self.reply('msg_contacts_exists', (contact.display_name(),))
        contact = create_card(owner, name, user, (self.param_val('note') or '').strip())
        return self.reply('msg_contacts_added', (contact.display_name(),))


def create_card(owner, name: str, subject, note: str) -> GDO_Contact:
    """Address card + contact + first note: all or nothing."""
    db = Application.db()
    db.begin()
    try:
        card = GDO_Address.blank({'address_owner': owner.get_id(), 'address_subject': subject.get_id(),
                                  'address_name': name[:160]}).insert()
        contact = GDO_Contact.blank({'contact_address': card.get_id()}).insert()
        if note:
            GDO_ContactNote.blank({'note_owner': owner.get_id(), 'note_contact': card.get_id(), 'note_text': note}).insert()
        db.commit()
    except Exception:
        db.rollback()
        raise
    contact._card = card
    return contact
