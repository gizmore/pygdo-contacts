from gdo.base.GDO import GDO
from gdo.base.GDT import GDT
from gdo.contacts.GDT_ContactRelation import GDT_ContactRelation
from gdo.core.GDT_Text import GDT_Text
from gdo.core.GDT_User import GDT_User
from gdo.date.GDT_Created import GDT_Created
from gdo.date.GDT_Timestamp import GDT_Timestamp


class GDO_Contact(GDO):
    """A user on the owner's personal contact list. Archived instead of deleted, so the history stays."""

    def gdo_columns(self) -> list[GDT]:
        return [
            GDT_User('contact_owner').primary(),
            GDT_User('contact_user').primary(),
            GDT_ContactRelation('contact_relation'),
            GDT_Text('contact_address'),
            GDT_Created('contact_created'),
            GDT_Timestamp('contact_archived'),
        ]

    @classmethod
    def for_pair(cls, owner, user) -> 'GDO_Contact|None':
        return cls.table().select().where(
            f"contact_owner={int(owner.get_id())} AND contact_user={int(user.get_id())}"
        ).first().nocache().exec().fetch_object()

    def is_archived(self) -> bool:
        return self.gdo_val('contact_archived') is not None
