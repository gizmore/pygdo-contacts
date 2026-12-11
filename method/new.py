from gdo.base.GDT import GDT
from gdo.base.Method import Method
from gdo.contacts.GDO_Contact import GDO_Contact
from gdo.contacts.method.add import create_card
from gdo.contacts.module_contacts import module_contacts
from gdo.core.GDT_RestOfText import GDT_RestOfText


class new(Method):
    """crm.new <name> - a card for someone without an account (subject = ContactBot until contacts.assign)."""

    @classmethod
    def gdo_trigger(cls) -> str:
        return 'crm.new'

    def gdo_parameters(self) -> list[GDT]:
        return [GDT_RestOfText('name').not_null().positional()]

    def gdo_execute(self) -> GDT:
        owner = GDO_Contact.owner_of(self._env_user)
        name = self.param_val('name').strip()
        if not name or len(name) > 160:
            return self.reply('err_contacts_name')
        contact = create_card(owner, name, module_contacts.contact_bot(), '')
        return self.reply('msg_contacts_new', (contact.display_name(), contact.get_id()))
