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
        install_module('address')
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
        self.assertIn('archived', cli_plug(giz, '$contacts.show contacts_bob'))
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

    ####################
    # Address / assign #
    ####################
    @staticmethod
    def _card_id(out: str) -> int:
        return int(out.split('#')[1].split(' ')[0])

    def _subject(self, aid: int) -> int:
        return self._count(f'SELECT address_subject FROM gdo_address WHERE address_id={aid}')

    def test_08_bob_alice_assign_by_address_id(self):
        """Simion's test: two placeholder cards of one owner; assigning Bob changes only Bob's card."""
        from gdo.contacts.module_contacts import module_contacts
        giz, bob = cli_gizmore(), cli_user('contacts_realbob')
        bot = int(module_contacts.contact_bot().get_id())
        b = self._card_id(cli_plug(giz, '$contacts.new Bob the plumber'))
        a = self._card_id(cli_plug(giz, '$contacts.new Alice'))
        cli_plug(giz, f'$contacts.set --relation=customer #{b}')
        cli_plug(giz, f'$contacts.set --relation=friend #{a}')
        cli_plug(giz, f'$contacts.note #{b} fix the sink')
        cli_plug(giz, f'$contacts.note #{a} birthday cake')
        self.assertEqual(bot, self._subject(b))
        self.assertEqual(bot, self._subject(a))
        self.assertIn('unassigned', cli_plug(giz, f'$contacts.show #{a}'))
        self.assertIn('linked', cli_plug(giz, f'$contacts.assign {b} contacts_realbob'))
        self.assertEqual(int(bob.get_id()), self._subject(b))
        self.assertEqual(bot, self._subject(a), 'Alice must stay on ContactBot')
        owners = {self._count(f'SELECT address_owner FROM gdo_address WHERE address_id={x}') for x in (a, b)}
        self.assertEqual({int(giz.get_id())}, owners, 'both cards keep their owner')
        self.assertIn('fix the sink', cli_plug(giz, '$contacts.notes contacts_realbob'))
        self.assertIn('birthday cake', cli_plug(giz, f'$contacts.notes #{a}'))
        self.assertIn('customer', cli_plug(giz, f'$contacts.show #{b}'))
        self.assertIn('friend', cli_plug(giz, f'$contacts.show #{a}'))
        self.assertIn('already has a user', cli_plug(giz, f'$contacts.assign {b} contacts_realbob'))
        self.assertIn('already have a card', cli_plug(giz, f'$contacts.assign {a} contacts_realbob'))
        self.assertEqual(bot, self._subject(a))

    def test_09_other_owner_cannot_touch_my_card(self):
        giz, eve = cli_gizmore(), cli_user('contacts_eve')
        cli_user('contacts_realbob2')
        c = self._card_id(cli_plug(giz, '$contacts.new Carol'))
        cli_plug(giz, f'$contacts.note #{c} carol secret')
        self.assertIn('not on your contact list', cli_plug(eve, f'$contacts.assign {c} contacts_realbob2'))
        self.assertIn('not on your contact list', cli_plug(eve, f'$contacts.show #{c}'))
        self.assertIn('not on your contact list', cli_plug(eve, f'$contacts.note #{c} hijack'))
        self.assertNotIn('carol secret', cli_plug(eve, '$contacts.open'))
        from gdo.contacts.module_contacts import module_contacts
        self.assertEqual(int(module_contacts.contact_bot().get_id()), self._subject(c))

    def test_10_contactbot_is_not_a_contact(self):
        giz = cli_gizmore()
        self.assertIn('placeholder', cli_plug(giz, '$contacts.add ContactBot'))

