from gdo.base.GDT import GDT
from gdo.base.Method import Method
from gdo.contacts.GDO_Contact import GDO_Contact
from gdo.contacts.GDO_ContactNote import GDO_ContactNote
from gdo.core.GDT_String import GDT_String


class opened(Method):
    """contacts.open [<#id|user>] - my open notes (not done, card not archived), due ones first."""

    @classmethod
    def gdo_trigger(cls) -> str:
        return 'contacts.open'

    def gdo_parameters(self) -> list[GDT]:
        return [GDT_String('contact').positional()]

    def gdo_execute(self) -> GDT:
        owner = GDO_Contact.owner_of(self._env_user)
        where = (f'note_owner={int(owner.get_id())} AND note_done IS NULL AND EXISTS (SELECT 1 FROM gdo_contact c '
                 'WHERE c.contact_address=note_contact AND c.contact_archived IS NULL)')
        if ref := self.param_val('contact'):
            contact = GDO_Contact.resolve(owner, ref)
            if not contact:
                return self.reply('err_contacts_not_on_list', (ref,))
            where += f' AND note_contact={int(contact.get_id())}'
        res = (GDO_ContactNote.table().select().where(where)
               .order('note_due IS NULL ASC, note_due ASC, note_id ASC').nocache().exec())
        names, lines = {}, []
        while (n := res.fetch_object()) is not None:
            cid = n.gdo_val('note_contact')
            if cid not in names:
                c = GDO_Contact.for_card(owner, cid)
                names[cid] = c.display_name() if c else '?'
            lines.append(self.t('contacts_open_row', (n.get_id(), names[cid], n.gdo_val('note_text'), n.gdo_val('note_due') or '-')))
        if not lines:
            return self.reply('msg_contacts_none_open')
        return self.reply('%s', ('\n'.join(lines),))
