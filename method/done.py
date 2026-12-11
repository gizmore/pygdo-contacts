from gdo.base.Application import Application
from gdo.base.GDT import GDT
from gdo.base.Method import Method
from gdo.contacts.GDO_ContactNote import GDO_ContactNote
from gdo.core.GDT_UInt import GDT_UInt
from gdo.date.Time import Time


class done(Method):
    """crm.done <id> - mark one of MY notes done. A second done keeps the first date."""

    @classmethod
    def gdo_trigger(cls) -> str:
        return 'crm.done'

    def gdo_parameters(self) -> list[GDT]:
        return [GDT_UInt('id').not_null().positional()]

    def gdo_execute(self) -> GDT:
        nid, owner = int(self.param_value('id')), int(self._env_user.get_effective_user().get_id())
        n = GDO_ContactNote.table().select().where(f'note_id={nid} AND note_owner={owner}').first().nocache().exec().fetch_object()
        if n is None:  # someone else's note looks exactly like a missing one
            return self.reply('err_contacts_note_unknown', (nid,))
        if n.is_done():
            return self.reply('msg_contacts_already_done', (nid, n.gdo_val('note_done')[:16]))
        cur = Application.db().query(
            f"UPDATE gdo_contactnote SET note_done='{Time.get_date()}' "
            f"WHERE note_id={nid} AND note_owner={owner} AND note_done IS NULL")
        if cur.rowcount == 0:  # a parallel done won the race: report its (first) date
            n = GDO_ContactNote.table().select().where(f'note_id={nid}').first().nocache().exec().fetch_object()
            return self.reply('msg_contacts_already_done', (nid, n.gdo_val('note_done')[:16]))
        return self.reply('msg_contacts_done', (nid,))
