from gdo.core.GDT_Enum import GDT_Enum


class GDT_ContactRelation(GDT_Enum):
    """How the owner knows a contact."""

    RELATIONS = ('friend', 'family', 'colleague', 'customer', 'lead', 'other')

    def __init__(self, name: str):
        super().__init__(name)
        self.choices({r: r for r in self.RELATIONS})
