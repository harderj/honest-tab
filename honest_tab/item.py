import reflex as rx
from typing import Dict, Any

from honest_tab.aux import value_or, safe_float_convert

class Item(rx.Model, table=True):
    """
    The Item database table.
    """
    # Name is the unique identifier for items in the original logic
    name: str = rx.Field(index=True, unique=True)
    price: float = 0.0
    description: str = ""
    tax_category: str = "Miscellaneous"

    @staticmethod
    def from_dict(x: Dict[str, Any]) -> "Item":
        """
        Helper to create an Item from dictionary data.
        """
        return Item(
            name=x['name'],
            price=value_or(safe_float_convert(str(x.get('price', 0))), 0.0),
            description=x.get('description', ''),
            tax_category=x.get('tax_category', 'Miscellaneous')
        )