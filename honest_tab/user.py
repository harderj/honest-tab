import reflex as rx
from typing import Dict, Any

from honest_tab.aux import lower_non_alpha_num
from honest_tab.constants import true_values

class User(rx.Model, table=True):
    """
    The User database table.
    Inheriting from rx.Model automatically creates a SQL table for this class.
    """
    # nick_name is indexed for fast lookups and must be unique
    nick_name: str = rx.Field(index=True, unique=True)
    first_name: str
    last_name: str
    email: str
    phone_number: str
    
    # These are now strict Booleans in the database
    volunteer: bool = False
    away: bool = False
    
    diet: str
    allergies: str = ""

    @staticmethod
    def from_dict(x: Dict[str, Any]) -> "User":
        """
        Helper to create a User object from a dictionary (useful for CSV importing).
        Handles the conversion of string 'yes'/'true' to boolean.
        """
        return User(
            nick_name=x['nick_name'],
            first_name=x['first_name'],
            last_name=x['last_name'],
            email=x['email'],
            phone_number=x['phone_number'],
            # Convert string "yes"/"true" to Python Boolean
            volunteer=lower_non_alpha_num(str(x.get('volunteer', ''))) in true_values,
            diet=x['diet'],
            allergies=x.get('allergies', ''),
            away=lower_non_alpha_num(str(x.get('away', ''))) in true_values
        )