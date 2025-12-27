import json
import os

PREFERENCES_FILE = "preferences.json"

def load_preferences(customer_id: int) -> dict:
    """Load a customer's preferences from a JSON file."""
    if not os.path.exists(PREFERENCES_FILE):
        return {}
    
    with open(PREFERENCES_FILE, "r") as f:
        data = json.load(f)
    
    return data.get(str(customer_id), {})

def update_preference(customer_id: int, key: str, value: str) -> None:
    """Update a specific preference for a customer."""
    data = {}
    
    # Load existing data
    if os.path.exists(PREFERENCES_FILE):
        with open(PREFERENCES_FILE, "r") as f:
            data = json.load(f)

    # Ensure the customer's record exists
    if str(customer_id) not in data:
        data[str(customer_id)] = {}

    # Update the key-value pair
    data[str(customer_id)][key] = value

    # Save back to file
    with open(PREFERENCES_FILE, "w") as f:
        json.dump(data, f, indent=4)
