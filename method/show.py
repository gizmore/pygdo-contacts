from gdo.base.GDT import GDT
from gdo.base.Method import Method
from gdo.contacts.GDO_Contact import GDO_Contact
from gdo.contacts.GDO_ContactNote import GDO_ContactNote
from gdo.core.GDT_User import GDT_User


class show(Method):
    """contacts.show <user> - the card, open notes and the last 3 done notes."""

    def gdo_parameters(self) -> list[GDT]:
        return [GDT_User('user').not_null().positional()]

    def _notes(self, where: str, order: str, limit: int = 0) -> list[str]:
        q = GDO_ContactNote.table().select().where(where).order(order).nocache()
        if limit:
            q = q.limit(limit)
        res, out = q.exec(), []
        while (n := res.fetch_object()) is not None:
            key = ('contacts_note_done_due' if n.gdo_val('note_due') else 'contacts_note_done') if n.is_done() else 'contacts_note_open'
            args = (n.get_id(), n.gdo_val('note_created')[:10], n.gdo_val('note_text'), n.gdo_val('note_due') or '-')
            args = args[:3] if key == 'contacts_note_done' else args
            out.append(self.t(key, args))
        return out

    def gdo_execute(self) -> GDT:
        owner, user = self._env_user, self.param_value('user')
        contact = GDO_Contact.for_pair(owner, user)
        if not contact:
            return self.reply('err_contacts_not_on_list', (user.get_displayname(),))
        base = f'note_owner={int(owner.get_id())} AND note_user={int(user.get_id())}'
        lines = [self.t('contacts_card', (
            user.get_displayname(),
            contact.gdo_val('contact_relation') or '-',
            contact.gdo_val('contact_address') or '-',
            self.t('contacts_archived') if contact.is_archived() else '',
        ))]
        lines += self._notes(f'{base} AND note_done IS NULL', 'note_due IS NULL, note_due, note_id')
        lines += self._notes(f'{base} AND note_done IS NOT NULL', 'note_done DESC', 3)
        return self.reply('%s', ('\n'.join(lines),))
