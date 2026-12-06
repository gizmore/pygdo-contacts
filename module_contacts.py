from __future__ import annotations

from gdo.base.Application import Application
from gdo.base.GDO_Module import GDO_Module
from gdo.base.Logger import Logger
from gdo.base.GDO import GDO
from gdo.base.GDT import GDT
from gdo.ui.GDT_Link import GDT_Link

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from gdo.ui.GDT_Page import GDT_Page


class module_contacts(GDO_Module):

    def gdo_dependencies(self) -> list:
        return ['address', 'date', 'table', 'user']

    def gdo_classes(self) -> list[type[GDO]]:
        from gdo.contacts.GDO_Contact import GDO_Contact
        from gdo.contacts.GDO_ContactNote import GDO_ContactNote
        return [GDO_Contact, GDO_ContactNote]

    async def gdo_install(self):
        self.contact_bot()

    @staticmethod
    def contact_bot():
        """The one placeholder subject of unassigned cards. System type: never logs in, gets no pings, not a real user."""
        from gdo.contacts.GDO_Contact import GDO_Contact
        from gdo.core.GDO_Server import GDO_Server
        from gdo.core.GDO_User import GDO_User
        from gdo.core.GDT_UserType import GDT_UserType
        bash = GDO_Server.get_by_connector('bash')
        vals = {'user_server': bash.get_id(), 'user_name': GDO_Contact.BOT_NAME}
        if bot := GDO_User.table().get_by_vals(vals):
            return bot
        return GDO_User.blank({**vals, 'user_type': GDT_UserType.SYSTEM, 'user_displayname': GDO_Contact.BOT_NAME}).insert()

    def gdo_module_config(self) -> list[GDT]:
        return []

    def gdo_user_config(self) -> list[GDT]:
        return []

    def gdo_user_settings(self) -> list[GDT]:
        return []

    def gdo_init(self):
        pass

    def gdo_subscribe_events(self):
        Application.EVENTS.add_timer_async(60.0, self.remind_timer, Application.EVENTS.FOREVER)

    ##########
    # Remind #
    ##########
    async def remind_timer(self):
        """Dog only: ping each owner once per open note that is due (due <= today, UTC)."""
        if not Application.IS_DOG:
            return
        try:
            for note in self.due_notes():
                await self.remind(note)
        except Exception as ex:
            Logger.exception(ex, 'contacts.remind_timer')

    def due_notes(self) -> list:
        from gdo.contacts.GDO_ContactNote import GDO_ContactNote
        from gdo.date.Time import Time
        today = Time.get_date()[:10]
        where = (f"note_done IS NULL AND note_reminded IS NULL AND note_due IS NOT NULL AND note_due <= '{today}' "
                 'AND EXISTS (SELECT 1 FROM gdo_contact c WHERE c.contact_address=note_contact '
                 'AND c.contact_archived IS NULL)')
        res = GDO_ContactNote.table().select().where(where).order('note_id ASC').nocache().exec()
        notes = []
        while (n := res.fetch_object()) is not None:
            notes.append(n)
        return notes

    async def remind(self, note) -> bool:
        """Claim the note (one ping, even with two Dogs), then ping its owner if their server can chat."""
        from gdo.core.GDO_User import GDO_User
        from gdo.date.Time import Time
        nid = int(note.get_id())
        cur = Application.db().query(f"UPDATE gdo_contactnote SET note_reminded='{Time.get_date()}' "
                                     f"WHERE note_id={nid} AND note_reminded IS NULL AND note_done IS NULL")
        Application.db().commit()
        if cur.rowcount != 1:
            return False
        from gdo.contacts.GDO_Contact import GDO_Contact
        owner = GDO_User.table().get_by_aid(note.gdo_val('note_owner'))
        if not owner or owner.get_server().get_connector_name() == 'Web':
            return False
        contact = GDO_Contact.for_card(owner, note.gdo_val('note_contact'))
        await owner.send('msg_contacts_remind', (nid, contact.display_name() if contact else '?',
                                                 note.gdo_val('note_text'), note.gdo_val('note_due'), nid))
        return True

    def gdo_load_scripts(self, page: 'GDT_Page'):
        self.add_js('js/pygdo-contacts.js')
        self.add_css('css/pygdo-contacts.css')

    def gdo_init_sidebar(self, page: 'GDT_Page'):
        page._left_bar.add_field(GDT_Link().href(self.href('listing')).text('module_contacts'))
