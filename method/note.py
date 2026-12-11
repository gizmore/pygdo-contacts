from gdo.base.GDT import GDT
from gdo.base.Method import Method
from gdo.contacts.GDO_Contact import GDO_Contact
from gdo.contacts.GDO_ContactNote import GDO_ContactNote
from gdo.contacts.GDT_DueDate import GDT_DueDate
from gdo.core.GDT_RestOfText import GDT_RestOfText
from gdo.core.GDT_String import GDT_String


class note(Method):
    """crm.note <#id|user> <text> [--due=<date>] - add a dated note to one of my cards."""

    @classmethod
    def gdo_trigger(cls) -> str:
        return 'crm.note'

    def gdo_parameters(self) -> list[GDT]:
        return [
            GDT_DueDate('due'),
            GDT_String('contact').not_null().positional(),
            GDT_RestOfText('text').not_null().positional(),
        ]

    def gdo_execute(self) -> GDT:
        owner, ref = GDO_Contact.owner_of(self._env_user), self.param_val('contact')
        contact = GDO_Contact.resolve(owner, ref)
        if not contact or contact.is_archived():
            return self.reply('err_contacts_not_on_list', (ref,))
        n = GDO_ContactNote.blank({
            'note_owner': owner.get_id(), 'note_contact': contact.get_id(),
            'note_text': self.param_val('text').strip(), 'note_due': self.param_val('due'),
        }).insert()
        return self.reply('msg_contacts_noted', (n.get_id(), contact.display_name()))
