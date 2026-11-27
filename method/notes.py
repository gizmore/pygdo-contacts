from gdo.base.GDT import GDT
from gdo.base.Method import Method
from gdo.contacts.GDO_ContactNote import GDO_ContactNote
from gdo.core.GDT_User import GDT_User


class notes(Method):
    """contacts.notes <user> - all my notes about a user, open and done (history)."""

    def gdo_parameters(self) -> list[GDT]:
        return [GDT_User('user').not_null().positional()]

    def gdo_execute(self) -> GDT:
        owner, user = int(self._env_user.get_id()), self.param_value('user')
        res = (GDO_ContactNote.table().select()
               .where(f'note_owner={owner} AND note_user={int(user.get_id())}')
               .order('note_created ASC, note_id ASC').nocache().exec())
        lines = []
        while (n := res.fetch_object()) is not None:
            key = ('contacts_note_done_due' if n.gdo_val('note_due') else 'contacts_note_done') if n.is_done() else 'contacts_note_open'
            args = (n.get_id(), n.gdo_val('note_created')[:10], n.gdo_val('note_text'), n.gdo_val('note_due') or '-')
            args = args[:3] if key == 'contacts_note_done' else args
            lines.append(self.t(key, args))
        if not lines:
            return self.reply('msg_contacts_no_notes', (user.get_displayname(),))
        return self.reply('%s', ('\n'.join(lines),))
