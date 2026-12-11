from gdo.base.GDO import GDO
from gdo.base.GDT import GDT
from gdo.base.Query import Query
from gdo.base.Render import Mode
from gdo.contacts.GDO_Contact import GDO_Contact
from gdo.contacts.GDT_ContactRelation import GDT_ContactRelation
from gdo.table.MethodQueryTable import MethodQueryTable


class listing(MethodQueryTable):
    """crm.list [--relation=..] [page] - my cards (#address id + name) with their number of open notes."""

    @classmethod
    def gdo_trigger(cls) -> str:
        return 'crm.list'

    def gdo_needs_authentication(self) -> bool:
        return True

    def gdo_parameters(self) -> list[GDT]:
        return [GDT_ContactRelation('relation')]

    def gdo_table(self) -> GDO:
        return GDO_Contact.table()

    def gdo_table_headers(self) -> list[GDT]:
        t = self.gdo_table()
        return [t.column('contact_address'), t.column('contact_relation'), t.column('contact_created')]

    def gdo_order_default(self):
        return 'contact_created ASC'

    def gdo_filtered(self) -> bool:
        return False

    def gdo_searched(self) -> bool:
        return False

    def gdo_table_query(self) -> Query:
        """Only the owner's own, not archived cards; open notes counted, next open note (due first) attached."""
        owner = GDO_Contact.owner_of(self._env_user)
        query = (super().gdo_table_query()
                 .select('(SELECT COUNT(*) FROM gdo_contactnote n WHERE n.note_contact=contact_address '
                         'AND n.note_done IS NULL) AS open_notes')
                 .select('(SELECT n.note_text FROM gdo_contactnote n WHERE n.note_contact=contact_address '
                         'AND n.note_done IS NULL ORDER BY n.note_due IS NULL, n.note_due, n.note_id LIMIT 1) AS next_note')
                 .where(f'contact_archived IS NULL AND EXISTS (SELECT 1 FROM gdo_address a '
                        f'WHERE a.address_id=contact_address AND a.address_owner={int(owner.get_id())})')
                 .nocache())
        if rel := self.param_val('relation'):
            query.where(f"contact_relation='{rel}'")  # rel is validated against the enum choices
        return query

    def gdo_execute(self) -> GDT:
        if self.get_num_results() == 0:
            return self.reply('msg_contacts_list_empty')
        return super().gdo_execute()

    def render_gdo(self, gdo: GDO, mode: Mode):
        if mode == Mode.render_json:
            return {'id': gdo.get_id(), 'relation': gdo.gdo_val('contact_relation'),
                    'open_notes': int(gdo.gdo_val('open_notes') or 0), 'next_note': gdo.gdo_val('next_note')}
        name = gdo.display_name()
        if gdo.gdo_val('next_note'):
            return self.t('contacts_list_row_next', (name, int(gdo.gdo_val('open_notes') or 0), gdo.gdo_val('next_note')))
        return self.t('contacts_list_row', (name,))
