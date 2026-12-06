from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock, patch

from gdo.base.Application import Application
from gdo.contacts.module_contacts import module_contacts


def _note(nid=5, due='2026-11-30'):
    n = Mock(); n.get_id.return_value = str(nid)
    n.gdo_val.side_effect = {'note_owner': '7', 'note_contact': '9', 'note_text': 'call Bob', 'note_due': due}.__getitem__
    return n


class RemindTest(IsolatedAsyncioTestCase):
    async def _run(self, rowcount, connector='Telegram'):
        owner = Mock(); owner.send = AsyncMock(); owner.get_server.return_value.get_connector_name.return_value = connector
        bob = Mock(); bob.display_name.return_value = '#9 Bob'
        with patch.object(Application, 'db') as db, patch('gdo.core.GDO_User.GDO_User.table') as users, \
                patch('gdo.contacts.GDO_Contact.GDO_Contact.for_card', return_value=bob):
            db.return_value.query.return_value.rowcount = rowcount
            users.return_value.get_by_aid.side_effect = lambda aid: owner if aid == '7' else None
            sent = await module_contacts().remind(_note())
        return sent, owner.send

    async def test_claimed_note_pings_owner_once(self):
        sent, send = await self._run(1)
        self.assertTrue(sent)
        send.assert_awaited_once_with('msg_contacts_remind', (5, '#9 Bob', 'call Bob', '2026-11-30', 5))

    async def test_already_claimed_note_is_silent(self):
        sent, send = await self._run(0)
        self.assertFalse(sent); send.assert_not_awaited()

    async def test_web_owner_gets_no_ping(self):
        sent, send = await self._run(1, 'Web')
        self.assertFalse(sent); send.assert_not_awaited()
