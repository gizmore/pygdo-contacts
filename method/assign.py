from gdo.base.GDT import GDT
from gdo.base.Method import Method
from gdo.contacts.GDO_Contact import GDO_Contact
from gdo.core.GDT_UInt import GDT_UInt
from gdo.core.GDT_User import GDT_User


class assign(Method):
    """crm.assign <address_id> <user> - give ONE unassigned card its real user. By address id only."""

    @classmethod
    def gdo_trigger(cls) -> str:
        return 'crm.assign'

    def gdo_parameters(self) -> list[GDT]:
        return [
            GDT_UInt('id').not_null().positional(),
            GDT_User('user').not_null().positional(),
        ]

    def gdo_execute(self) -> GDT:
        owner, user, aid = GDO_Contact.owner_of(self._env_user), self.param_value('user'), self.param_val('id')
        contact = GDO_Contact.for_card(owner, aid)
        if contact is None:
            return self.reply('err_contacts_not_on_list', (f'#{aid}',))
        if GDO_Contact.is_bot(user):
            return self.reply('err_contacts_bot')
        if contact.subject() is not None:
            return self.reply('err_contacts_assigned', (contact.display_name(),))
        if other := GDO_Contact.for_pair(owner, user):
            return self.reply('err_contacts_has_card', (user.get_displayname(), other.display_name()))
        contact.card().save_val('address_subject', user.get_id())  # this one card only; notes and relation stay
        return self.reply('msg_contacts_assigned', (contact.display_name(),))
