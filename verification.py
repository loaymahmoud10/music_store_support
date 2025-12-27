import sys, os
from sqlalchemy import text

# Add project root so db_utils can be imported
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from db_utils import get_engine_for_chinook_db

# Shared DB engine
engine = get_engine_for_chinook_db()


def verify_customer(customer_id: int = None, email: str = None, phone: str = None):
    """
    Verify a customer using ID, email, or phone.
    Returns the matched customer_id if found, otherwise None.
    """
    query = None
    params = {}

    if customer_id is not None:
        query = text("SELECT CustomerId FROM Customer WHERE CustomerId = :cid")
        params = {"cid": customer_id}
    elif email is not None:
        query = text("SELECT CustomerId FROM Customer WHERE Email LIKE :email")
        params = {"email": email}
    elif phone is not None:
        query = text("SELECT CustomerId FROM Customer WHERE Phone LIKE :phone")
        params = {"phone": phone}
    else:
        return None

    with engine.connect() as conn:
        row = conn.execute(query, params).fetchone()
    return row[0] if row else None


if __name__ == "__main__":
    # Quick tests
    print("Verify by ID=1:", verify_customer(customer_id=1))
    print("Verify by email 'luisg@embraer.com.br':", verify_customer(email="luisg@embraer.com.br"))
    print("Verify by phone '+1 (111) 111-1111':", verify_customer(phone="+1 (111) 111-1111"))
    print("Verify with wrong email:", verify_customer(email="doesnotexist@test.com"))
