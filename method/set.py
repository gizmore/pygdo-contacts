from gdo.base.GDT import GDT
from gdo.base.Method import Method
from gdo.contacts.GDO_Contact import GDO_Contact
from gdo.contacts.GDT_ContactRelation import GDT_ContactRelation
from gdo.core.GDT_Text import GDT_Text
from gdo.core.GDT_User import GDT_User


class set(Method):
    """contacts.set <user> [--relation=..] [--address=..] - edit the card of a contact on my list."""

    def gdo_parameters(self) -> list[GDT]:
        return [
            GDT_ContactRelation('relation'),
            GDT_Text('address'),
            GDT_User('user').not_null().positional(),
        ]

    def gdo_execute(self) -> GDT:
        owner, user = self._env_user, self.param_value('user')
        contact = GDO_Contact.for_pair(owner, user)
        if not contact or contact.is_archived():
            return self.reply('err_contacts_not_on_list', (user.get_displayname(),))
        vals = {}
        if (rel := self.param_val('relation')) is not None:
            vals['contact_relation'] = rel
        if (adr := self.param_val('address')) is not None:
            vals['contact_address'] = adr.strip() or None
        if not vals:
            return self.reply('err_contacts_set_nothing')
        contact.save_vals(vals)
        return self.reply('msg_contacts_card_saved', (user.get_displayname(),))
