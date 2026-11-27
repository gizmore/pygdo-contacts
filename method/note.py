from gdo.base.GDT import GDT
from gdo.base.Method import Method
from gdo.contacts.GDO_Contact import GDO_Contact
from gdo.contacts.GDO_ContactNote import GDO_ContactNote
from gdo.core.GDT_RestOfText import GDT_RestOfText
from gdo.core.GDT_User import GDT_User
from gdo.contacts.GDT_DueDate import GDT_DueDate


class note(Method):
    """contacts.note <user> <text> [--due=<date>] - add a dated note about a contact on my list."""

    def gdo_parameters(self) -> list[GDT]:
        return [
            GDT_DueDate('due'),
            GDT_User('user').not_null().positional(),
            GDT_RestOfText('text').not_null().positional(),
        ]

    def gdo_execute(self) -> GDT:
        owner, user = self._env_user, self.param_value('user')
        contact = GDO_Contact.for_pair(owner, user)
        if not contact or contact.is_archived():
            return self.reply('err_contacts_not_on_list', (user.get_displayname(),))
        n = GDO_ContactNote.blank({
            'note_owner': owner.get_id(), 'note_user': user.get_id(),
            'note_text': self.param_val('text').strip(), 'note_due': self.param_val('due'),
        }).insert()
        return self.reply('msg_contacts_noted', (n.get_id(), user.get_displayname()))
