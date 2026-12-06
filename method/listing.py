from gdo.base.GDT import GDT
from gdo.base.Method import Method
from gdo.contacts.GDO_Contact import GDO_Contact
from gdo.contacts.GDT_ContactRelation import GDT_ContactRelation


class listing(Method):
    """contacts.list [--relation=..] - my cards (#address id + name) with their number of open notes."""

    @classmethod
    def gdo_trigger(cls) -> str:
        return 'contacts.list'

    def gdo_parameters(self) -> list[GDT]:
        return [GDT_ContactRelation('relation')]

    def gdo_execute(self) -> GDT:
        owner = GDO_Contact.owner_of(self._env_user)
        where = (f'contact_archived IS NULL AND EXISTS (SELECT 1 FROM gdo_address a '
                 f'WHERE a.address_id=contact_address AND a.address_owner={int(owner.get_id())})')
        if rel := self.param_val('relation'):
            where += f" AND contact_relation='{rel}'"  # rel is validated against the enum choices
        res = (GDO_Contact.table().select('contact_address')
               .select('(SELECT COUNT(*) FROM gdo_contactnote n WHERE n.note_contact=contact_address '
                       'AND n.note_done IS NULL) AS open_notes')
               .select('(SELECT n.note_text FROM gdo_contactnote n WHERE n.note_contact=contact_address '
                       'AND n.note_done IS NULL ORDER BY n.note_due IS NULL, n.note_due, n.note_id LIMIT 1) AS next_note')
               .where(where)
               .order('contact_created ASC, contact_address ASC').nocache().exec())
        lines = []
        while (row := res.fetch_assoc()) is not None:
            contact = GDO_Contact.for_card(owner, row['contact_address'])
            name = contact.display_name() if contact else '?'
            if row['next_note']:
                lines.append(self.t('contacts_list_row_next', (name, int(row['open_notes'] or 0), row['next_note'])))
            else:
                lines.append(self.t('contacts_list_row', (name,)))
        if not lines:
            return self.reply('msg_contacts_list_empty')
        return self.reply('%s', ('\n'.join(lines),))
