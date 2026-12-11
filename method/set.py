from gdo.base.GDT import GDT
from gdo.base.Method import Method
from gdo.contacts.GDO_Contact import GDO_Contact
from gdo.contacts.GDT_ContactRelation import GDT_ContactRelation
from gdo.core.GDT_String import GDT_String
from gdo.core.GDT_Text import GDT_Text


class set(Method):
    """crm.set <#id|user> [--relation=..] [--name=..] [--address=..] [--country=XX] - edit one of my cards."""

    @classmethod
    def gdo_trigger(cls) -> str:
        return 'crm.set'

    def gdo_parameters(self) -> list[GDT]:
        return [
            GDT_ContactRelation('relation'),
            GDT_String('name').maxlen(160),
            GDT_Text('address').maxlen(2000),
            GDT_String('country').maxlen(2),
            GDT_String('contact').not_null().positional(),
        ]

    def gdo_execute(self) -> GDT:
        owner, ref = GDO_Contact.owner_of(self._env_user), self.param_val('contact')
        contact = GDO_Contact.resolve(owner, ref)
        if not contact or contact.is_archived():
            return self.reply('err_contacts_not_on_list', (ref,))
        card_vals = {}
        if (name := self.param_val('name')) is not None and name.strip():
            card_vals['address_name'] = name.strip()
        if (adr := self.param_val('address')) is not None:
            card_vals['address_text'] = adr.strip() or None
        if (cc := self.param_val('country')) is not None:
            cc = cc.strip().upper()
            if cc and not (len(cc) == 2 and cc.isascii() and cc.isalpha()):
                return self.reply('err_contacts_country')
            card_vals['address_country'] = cc or None
        rel = self.param_val('relation')
        if not card_vals and rel is None:
            return self.reply('err_contacts_set_nothing')
        if card_vals:
            contact.card().save_vals(card_vals)
        if rel is not None:
            contact.save_val('contact_relation', rel)
        return self.reply('msg_contacts_card_saved', (contact.display_name(),))
