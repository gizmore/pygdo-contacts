import os

from gdo.base.Application import Application
from gdo.base.ModuleLoader import ModuleLoader
from gdo.contacts.module_contacts import module_contacts
from gdotest.TestUtil import cli_plug, reinstall_module, cli_gizmore, cli_user, GDOTestCase, WebPlug, install_module


class module_contacts_Test(GDOTestCase):
    """The test cases from the README (alpha, 2026-11-27)."""

    async def asyncSetUp(self):
        await super().asyncSetUp()
        Application.init(os.path.dirname(__file__ + "/../../../../"))
        loader = ModuleLoader.instance()
        install_module('contacts')
        loader.load_modules_db(True)
        WebPlug.COOKIES = {}
        Application.init_cli()
        loader.init_modules(True, True)
        loader.init_cli()

    def test_00_reinstall(self):
        reinstall_module('contacts')
        self.assertIs(type(module_contacts.instance()), module_contacts, "Cannot re-install module contacts.")

    def test_01_add_twice_is_one_contact_one_note(self):
        giz, bob = cli_gizmore(), cli_user('contacts_bob')
        cli_plug(giz, '$contacts.add contacts_bob hello')
        out = cli_plug(giz, '$contacts.add contacts_bob hello')
        self.assertIn('already', out)
        self.assertEqual(1, cli_plug(giz, '$contacts.list').count('contacts_bob'))
        self.assertEqual(1, cli_plug(giz, '$contacts.notes contacts_bob').count('hello'))

    @staticmethod
    def _count(sql: str) -> int:
        return int(Application.db().select(sql, False).fetch_row()[0])

    def test_02_unknown_user_stores_nothing(self):
        giz = cli_gizmore()
        before = self._count('SELECT COUNT(*) FROM gdo_contact') + self._count('SELECT COUNT(*) FROM gdo_contactnote')
        out = cli_plug(giz, '$contacts.add contacts_nobody_xyz hello')
        after = self._count('SELECT COUNT(*) FROM gdo_contact') + self._count('SELECT COUNT(*) FROM gdo_contactnote')
        self.assertNotIn('now on your contact list', out)
        self.assertEqual(before, after, 'an unknown user must not create rows')

    def test_03_done_leaves_open_stays_in_history(self):
        giz, bob = cli_gizmore(), cli_user('contacts_bob')
        cli_plug(giz, '$contacts.add contacts_bob')
        out = cli_plug(giz, '$contacts.note contacts_bob call back friday')
        nid = out.split('#')[1].split(' ')[0]
        self.assertIn('call back friday', cli_plug(giz, '$contacts.open'))
        cli_plug(giz, f'$contacts.done {nid}')
        self.assertNotIn('call back friday', cli_plug(giz, '$contacts.open'))
        self.assertIn('call back friday', cli_plug(giz, '$contacts.notes contacts_bob'))
        first = Application.db().select(f'SELECT note_done FROM gdo_contactnote WHERE note_id={int(nid)}', False).fetch_row()[0]
        self.assertIn('already done', cli_plug(giz, f'$contacts.done {nid}'))
        again = Application.db().select(f'SELECT note_done FROM gdo_contactnote WHERE note_id={int(nid)}', False).fetch_row()[0]
        self.assertEqual(first, again, 'a second done must keep the first timestamp')

    def test_04_other_user_cannot_read_or_close(self):
        giz, eve = cli_gizmore(), cli_user('contacts_eve')
        cli_user('contacts_bob')
        cli_plug(giz, '$contacts.add contacts_bob')
        out = cli_plug(giz, '$contacts.note contacts_bob secret plan')
        nid = out.split('#')[1].split(' ')[0]
        self.assertNotIn('secret plan', cli_plug(eve, '$contacts.open'))
        self.assertNotIn('secret plan', cli_plug(eve, '$contacts.notes contacts_bob'))
        self.assertIn('no note', cli_plug(eve, f'$contacts.done {nid}'))
        self.assertIn('secret plan', cli_plug(giz, '$contacts.open'))

    def test_05_remove_archives_and_add_restores(self):
        giz = cli_gizmore()
        cli_user('contacts_bob')
        cli_plug(giz, '$contacts.add contacts_bob')
        cli_plug(giz, '$contacts.note contacts_bob keep me')
        cli_plug(giz, '$contacts.remove contacts_bob')
        self.assertNotIn('contacts_bob', cli_plug(giz, '$contacts.list'))
        self.assertNotIn('keep me', cli_plug(giz, '$contacts.open'))
        self.assertIn('back on your contact list', cli_plug(giz, '$contacts.add contacts_bob'))
        self.assertEqual(1, cli_plug(giz, '$contacts.notes contacts_bob').count('keep me'))

    def test_06_due_date_sorts_first(self):
        giz = cli_gizmore()
        cli_user('contacts_bob')
        cli_plug(giz, '$contacts.add contacts_bob')
        cli_plug(giz, '$contacts.note contacts_bob no date')
        cli_plug(giz, '$contacts.note --due=2026-12-01 contacts_bob with date')
        out = cli_plug(giz, '$contacts.open')
        self.assertLess(out.index('with date'), out.index('no date'))

    def test_07_card_set_show_and_relation_filter(self):
        giz = cli_gizmore()
        cli_user('contacts_bob')
        cli_plug(giz, '$contacts.add contacts_bob')
        self.assertIn('Nothing to change', cli_plug(giz, '$contacts.set contacts_bob'))
        cli_plug(giz, '$contacts.set --relation=customer --address=Main_Street_1 contacts_bob')
        card = cli_plug(giz, '$contacts.show contacts_bob')
        self.assertIn('customer', card)
        self.assertIn('Main_Street_1', card)
        self.assertIn('contacts_bob', cli_plug(giz, '$contacts.list --relation=customer'))
        self.assertNotIn('contacts_bob', cli_plug(giz, '$contacts.list --relation=family'))
        self.assertIn('Invalid', cli_plug(giz, '$contacts.set --relation=boss contacts_bob'))
