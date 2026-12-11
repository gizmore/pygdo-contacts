from gdo.base.GDT import GDT
from gdo.base.Method import Method
from gdo.contacts.GDO_Contact import GDO_Contact
from gdo.contacts.GDO_ContactNote import GDO_ContactNote
from gdo.core.GDT_String import GDT_String


def note_line(method: Method, n) -> str:
    key = ('contacts_note_done_due' if n.gdo_val('note_due') else 'contacts_note_done') if n.is_done() else 'contacts_note_open'
    args = (n.get_id(), n.gdo_val('note_created')[:10], n.gdo_val('note_text'), n.gdo_val('note_due') or '-')
    return method.t(key, args[:3] if key == 'contacts_note_done' else args)


class notes(Method):
    """crm.notes <#id|user> - all my notes on a card, open and done (history, also when archived)."""

    @classmethod
    def gdo_trigger(cls) -> str:
        return 'crm.notes'

    def gdo_parameters(self) -> list[GDT]:
        return [GDT_String('contact').not_null().positional()]

    def gdo_execute(self) -> GDT:
        owner, ref = GDO_Contact.owner_of(self._env_user), self.param_val('contact')
        contact = GDO_Contact.resolve(owner, ref)
        if not contact:
            return self.reply('err_contacts_not_on_list', (ref,))
        res = (GDO_ContactNote.table().select()
               .where(f'note_owner={int(owner.get_id())} AND note_contact={int(contact.get_id())}')
               .order('note_created ASC, note_id ASC').nocache().exec())
        lines = []
        while (n := res.fetch_object()) is not None:
            lines.append(note_line(self, n))
        if not lines:
            return self.reply('msg_contacts_no_notes', (contact.display_name(),))
        return self.reply('%s', ('\n'.join(lines),))
