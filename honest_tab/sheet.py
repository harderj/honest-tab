import csv
import io
from typing import List, Dict, Any
from datetime import datetime

# We will use these to format the CSV headers to match exactly what the owner expects
USER_HEADERS = [
    'nick_name', 'first_name', 'last_name', 'phone_number', 'email',
    'diet', 'allergies', 'volunteer', 'away'
]

ITEM_HEADERS = [
    'name', 'price', 'description', 'tax_category'
]

ORDER_HEADERS = [
    'order_id', 'user', 'time', 'item', 'quantity', 'price', 'total',
    'receiver', 'diet', 'allergies', 'served', 'tax_category', 'comment'
]

def generate_csv_string(headers: List[str], data: List[Dict[str, Any]]) -> str:
    """
    Generates a CSV string in memory from a list of dictionaries.
    """
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=headers)
    writer.writeheader()
    for row in data:
        # Filter row keys to ensure we only write valid headers
        clean_row = {k: row.get(k, '') for k in headers}
        writer.writerow(clean_row)
    return output.getvalue()

def parse_csv_string(csv_content: str) -> List[Dict[str, str]]:
    """
    Parses a CSV string into a list of dictionaries.
    """
    input_io = io.StringIO(csv_content)
    reader = csv.DictReader(input_io)
    return list(reader)