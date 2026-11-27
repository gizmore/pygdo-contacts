from gdo.base.GDT import GDT
from gdo.base.Method import Method
from gdo.contacts.GDO_Contact import GDO_Contact
from gdo.core.GDT_User import GDT_User
from gdo.date.Time import Time


class remove(Method):
    """contacts.remove <user> - archive a contact: off the list, open notes hidden, history kept."""

    def gdo_parameters(self) -> list[GDT]:
        return [GDT_User('user').not_null().positional()]

    def gdo_execute(self) -> GDT:
        owner, user = self._env_user, self.param_value('user')
        contact = GDO_Contact.for_pair(owner, user)
        if not contact or contact.is_archived():
            return self.reply('err_contacts_not_on_list', (user.get_displayname(),))
        contact.save_val('contact_archived', Time.get_date())
        return self.reply('msg_contacts_removed', (user.get_displayname(),))
