from gdo.base.GDO import GDO
from gdo.base.GDT import GDT
from gdo.contacts.GDO_Contact import GDO_Contact
from gdo.contacts.GDT_DueDate import GDT_DueDate
from gdo.core.GDT_AutoInc import GDT_AutoInc
from gdo.core.GDT_Object import GDT_Object
from gdo.core.GDT_Text import GDT_Text
from gdo.core.GDT_User import GDT_User
from gdo.date.GDT_Created import GDT_Created
from gdo.date.GDT_Timestamp import GDT_Timestamp


class GDO_ContactNote(GDO):
    """A dated note of one owner about one contact card (address id). Open until done; done notes stay in the history."""

    def gdo_columns(self) -> list[GDT]:
        return [
            GDT_AutoInc('note_id'),
            GDT_User('note_owner').not_null(),
            GDT_Object('note_contact').table(GDO_Contact.table()).not_null().cascade_delete(),
            GDT_Text('note_text').not_null(),
            GDT_Created('note_created'),
            GDT_DueDate('note_due'),
            GDT_Timestamp('note_done'),
            GDT_Timestamp('note_reminded'),
        ]

    def is_done(self) -> bool:
        return self.gdo_val('note_done') is not None
