import reflex as rx
from typing import Dict, Any
from datetime import datetime

from honest_tab.aux import safe_float_convert, value_or

class Order(rx.Model, table=True):
    """
    The Order database table.
    Tracks all transactions, signups, and custom items.
    """
    # We keep order_id for the visual UID, though SQL has an internal 'id'
    order_id: str
    user_nick_name: str = rx.Field(index=True)
    
    # Storing time as string (ISO format) to match existing logic's expectations
    time: str 
    
    item: str
    quantity: float = 1.0
    price: float = 0.0
    total: float = 0.0
    
    receiver: str
    diet: str = ""
    allergies: str = ""
    
    # The new field for the "Served" checkbox
    served: bool = False
    
    tax_category: str = "Miscellaneous"
    comment: str = ""

    @staticmethod
    def from_dict(x: Dict[str, Any]) -> "Order":
        """
        Helper to create an Order from dictionary data.
        """
        return Order(
            order_id=x.get('order_id', ''),
            user_nick_name=x.get('user', ''),
            time=x.get('time', datetime.now().isoformat()),
            item=x.get('item', ''),
            quantity=value_or(safe_float_convert(str(x.get('quantity', 1.0))), 1.0),
            price=value_or(safe_float_convert(str(x.get('price', 0.0))), 0.0),
            total=value_or(safe_float_convert(str(x.get('total', 0.0))), 0.0),
            receiver=x.get('receiver', ''),
            diet=x.get('diet', ''),
            allergies=x.get('allergies', ''),
            # Handle 'served' being a string in old data or boolean in new
            served=str(x.get('served', '')).lower() in ["true", "yes", "1"],
            tax_category=x.get('tax_category', 'Miscellaneous'),
            comment=x.get('comment', '')
        )