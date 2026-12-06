import re

from gdo.address.GDO_Address import GDO_Address
from gdo.base.GDO import GDO
from gdo.base.GDT import GDT
from gdo.contacts.GDT_ContactRelation import GDT_ContactRelation
from gdo.core.GDT_Object import GDT_Object
from gdo.date.GDT_Created import GDT_Created
from gdo.date.GDT_Timestamp import GDT_Timestamp


class GDO_Contact(GDO):
    """CRM data of one address card (pygdo-address): owner and subject live on the card.
    Subject = a real user, or ContactBot while unassigned. Archived instead of deleted, so the history stays."""

    BOT_NAME = 'ContactBot'

    def gdo_columns(self) -> list[GDT]:
        return [
            GDT_Object('contact_address').table(GDO_Address.table()).primary().cascade_delete(),
            GDT_ContactRelation('contact_relation'),
            GDT_Created('contact_created'),
            GDT_Timestamp('contact_archived'),
        ]

    @classmethod
    def is_bot(cls, user) -> bool:
        return user.is_system() and user.get_name() == cls.BOT_NAME

    @staticmethod
    def _scalar(sql: str) -> str | None:
        from gdo.base.Application import Application
        row = Application.db().select(sql, False).fetch_row()
        return str(row[0]) if row and row[0] is not None else None

    ##########
    # Lookup #
    ##########
    @staticmethod
    def owner_of(user):
        """Every query filters by this owner first (linked accounts share the master's cards)."""
        return user.get_effective_user()

    @classmethod
    def for_card(cls, owner, address_id) -> 'GDO_Contact|None':
        """Resolve an address id the owner typed: only the owner's own cards, only cards that are contacts."""
        card = GDO_Address.for_owner(owner, address_id)
        if card is None:
            return None
        contact = cls.table().select().where(f'contact_address={int(card.get_id())}').first().nocache().exec().fetch_object()
        if contact:
            contact._card = card
        return contact

    @classmethod
    def for_pair(cls, owner, user) -> 'GDO_Contact|None':
        """The owner's card for a real user (one per pair); never for ContactBot."""
        if user is None or cls.is_bot(user):
            return None
        owner = cls.owner_of(owner)
        row = cls._scalar(
            f"SELECT a.address_id FROM gdo_contact c JOIN gdo_address a ON a.address_id=c.contact_address "
            f"WHERE a.address_owner={int(owner.get_id())} AND a.address_subject={int(user.get_id())} "
            f"ORDER BY a.address_id LIMIT 1")
        return cls.for_card(owner, row) if row else None

    @classmethod
    def resolve(cls, owner, ref: str) -> 'GDO_Contact|None':
        """'#12' = address id 12 of the owner; anything else = a user name (GDT_User rules)."""
        ref = (ref or '').strip()
        if m := re.fullmatch(r'#([1-9][0-9]{0,19})', ref):
            return cls.for_card(cls.owner_of(owner), m.group(1))
        from gdo.core.GDT_User import GDT_User
        users = GDT_User('user').query_gdos(ref)
        return cls.for_pair(owner, users[0]) if len(users) == 1 else None

    ########
    # Card #
    ########
    def card(self) -> GDO_Address:
        if not hasattr(self, '_card'):
            self._card = GDO_Address.table().get_by_aid(self.gdo_val('contact_address'))
        return self._card

    def subject(self):
        """The real user of this card, or None while it sits on ContactBot."""
        from gdo.core.GDO_User import GDO_User
        sid = self.card().gdo_val('address_subject')
        user = GDO_User.table().get_by_aid(sid) if sid else None
        return None if user is None or self.is_bot(user) else user

    def display_name(self) -> str:
        user = self.subject()
        return f"#{self.get_id()} {user.get_displayname() if user else self.card().gdo_val('address_name')}"

    def is_archived(self) -> bool:
        return self.gdo_val('contact_archived') is not None

