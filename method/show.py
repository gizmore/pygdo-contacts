from gdo.base.GDT import GDT
from gdo.base.Method import Method
from gdo.contacts.GDO_Contact import GDO_Contact
from gdo.contacts.GDO_ContactNote import GDO_ContactNote
from gdo.contacts.method.notes import note_line
from gdo.core.GDT_String import GDT_String


class show(Method):
    """crm.show <#id|user> - the card, open notes and the last 3 done notes."""

    @classmethod
    def gdo_trigger(cls) -> str:
        return 'crm.show'

    def gdo_parameters(self) -> list[GDT]:
        return [GDT_String('contact').not_null().positional()]

    def _notes(self, where: str, order: str, limit: int = 0) -> list[str]:
        q = GDO_ContactNote.table().select().where(where).order(order).nocache()
        if limit:
            q = q.limit(limit)
        res, out = q.exec(), []
        while (n := res.fetch_object()) is not None:
            out.append(note_line(self, n))
        return out

    def gdo_execute(self) -> GDT:
        owner, ref = GDO_Contact.owner_of(self._env_user), self.param_val('contact')
        contact = GDO_Contact.resolve(owner, ref)
        if not contact:
            return self.reply('err_contacts_not_on_list', (ref,))
        card = contact.card()
        lines = [self.t('contacts_card', (
            contact.display_name(),
            contact.gdo_val('contact_relation') or '-',
            ' '.join(v for v in (card.gdo_val('address_text'), card.gdo_val('address_country')) if v) or '-',
            self.t('contacts_unassigned', ()) if contact.subject() is None else '',
            self.t('contacts_archived', ()) if contact.is_archived() else '',
        ))]
        base = f'note_owner={int(owner.get_id())} AND note_contact={int(contact.get_id())}'
        lines += self._notes(f'{base} AND note_done IS NULL', 'note_due IS NULL, note_due, note_id')
        lines += self._notes(f'{base} AND note_done IS NOT NULL', 'note_done DESC', 3)
        return self.reply('%s', ('\n'.join(lines),))
