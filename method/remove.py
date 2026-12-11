from gdo.base.GDT import GDT
from gdo.base.Method import Method
from gdo.contacts.GDO_Contact import GDO_Contact
from gdo.core.GDT_String import GDT_String
from gdo.date.Time import Time


class remove(Method):
    """crm.remove <#id|user> - archive a card: off the list, open notes hidden, history kept."""

    @classmethod
    def gdo_trigger(cls) -> str:
        return 'crm.remove'

    def gdo_parameters(self) -> list[GDT]:
        return [GDT_String('contact').not_null().positional()]

    def gdo_execute(self) -> GDT:
        owner, ref = GDO_Contact.owner_of(self._env_user), self.param_val('contact')
        contact = GDO_Contact.resolve(owner, ref)
        if not contact or contact.is_archived():
            return self.reply('err_contacts_not_on_list', (ref,))
        contact.save_val('contact_archived', Time.get_date())
        return self.reply('msg_contacts_removed', (contact.display_name(),))
