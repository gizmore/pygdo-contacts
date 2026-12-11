from gdo.base.Method import Method
from gdo.core.Connector import Connector


class contacts(Method):
    """contacts - text help: all crm.* commands and the gotchas."""

    @classmethod
    def gdo_trigger(cls) -> str:
        return 'contacts'

    def gdo_connectors(self) -> str:
        return Connector.text_connectors()

    def gdo_execute(self):
        return self.reply('msg_contacts_commands')
