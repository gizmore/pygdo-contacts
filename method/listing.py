from gdo.base.GDT import GDT
from gdo.base.Method import Method
from gdo.contacts.GDO_Contact import GDO_Contact
from gdo.contacts.GDT_ContactRelation import GDT_ContactRelation


class listing(Method):
    """contacts.list - my contacts with their number of open notes."""

    @classmethod
    def gdo_trigger(cls) -> str:
        return 'contacts.list'

    def gdo_parameters(self) -> list[GDT]:
        return [GDT_ContactRelation('relation')]

    def gdo_execute(self) -> GDT:
        owner = int(self._env_user.get_id())
        where = f'contact_owner={owner} AND contact_archived IS NULL'
        if rel := self.param_val('relation'):
            where += f" AND contact_relation='{rel}'"  # rel is validated against the enum choices
        res = (GDO_Contact.table().select('contact_user')
               .select('(SELECT COUNT(*) FROM gdo_contactnote n WHERE n.note_owner=contact_owner '
                       'AND n.note_user=contact_user AND n.note_done IS NULL) AS open_notes')
               .select('(SELECT n.note_text FROM gdo_contactnote n WHERE n.note_owner=contact_owner '
                       'AND n.note_user=contact_user AND n.note_done IS NULL '
                       'ORDER BY n.note_due IS NULL, n.note_due, n.note_id LIMIT 1) AS next_note')
               .where(where)
               .order('contact_created ASC').nocache().exec())
        from gdo.core.GDO_User import GDO_User
        lines = []
        while (row := res.fetch_assoc()) is not None:
            user = GDO_User.table().get_by_aid(str(row['contact_user']))
            name = user.get_displayname() if user else '?'
            if row['next_note']:
                lines.append(self.t('contacts_list_row_next', (name, int(row['open_notes'] or 0), row['next_note'])))
            else:
                lines.append(self.t('contacts_list_row', (name,)))
        if not lines:
            return self.reply('msg_contacts_list_empty')
        return self.reply('%s', ('\n'.join(lines),))
