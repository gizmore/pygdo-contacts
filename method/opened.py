from gdo.base.GDT import GDT
from gdo.base.Method import Method
from gdo.contacts.GDO_ContactNote import GDO_ContactNote
from gdo.core.GDT_User import GDT_User


class opened(Method):
    """contacts.open [<user>] - my open notes (not done, contact not archived), due ones first."""

    @classmethod
    def gdo_trigger(cls) -> str:
        return 'contacts.open'

    def gdo_parameters(self) -> list[GDT]:
        return [GDT_User('user').positional()]

    def gdo_execute(self) -> GDT:
        owner = int(self._env_user.get_id())
        where = (f'note_owner={owner} AND note_done IS NULL AND EXISTS (SELECT 1 FROM gdo_contact c '
                 'WHERE c.contact_owner=note_owner AND c.contact_user=note_user AND c.contact_archived IS NULL)')
        if user := self.param_value('user'):
            where += f' AND note_user={int(user.get_id())}'
        res = (GDO_ContactNote.table().select().where(where)
               .order('note_due IS NULL ASC, note_due ASC, note_id ASC').nocache().exec())
        from gdo.core.GDO_User import GDO_User
        lines = []
        while (n := res.fetch_object()) is not None:
            u = GDO_User.table().get_by_aid(n.gdo_val('note_user'))
            lines.append(self.t('contacts_open_row', (n.get_id(), u.get_displayname() if u else '?', n.gdo_val('note_text'), n.gdo_val('note_due') or '-')))
        if not lines:
            return self.reply('msg_contacts_none_open')
        return self.reply('%s', ('\n'.join(lines),))
