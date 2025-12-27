# inspect_db.py
from db_utils import get_engine_for_chinook_db
from sqlalchemy import text

# Create a shared engine
engine = get_engine_for_chinook_db()

with engine.connect() as conn:
    # ---- STEP 1: Check if FavoriteGenre column exists, add it if missing ----
    print("Checking for 'FavoriteGenre' column in Customer table...")

    # Fetch current table schema
    existing_columns = [row[1] for row in conn.execute(text("PRAGMA table_info(Customer);")).fetchall()]

    if "FavoriteGenre" not in existing_columns:
        print("Adding FavoriteGenre column to Customer table...")
        conn.execute(text("ALTER TABLE Customer ADD COLUMN FavoriteGenre NVARCHAR(40);"))
        conn.commit()
        print("FavoriteGenre column added successfully!")
    else:
        print("FavoriteGenre column already exists, skipping creation.")

    # ---- STEP 2: Show table schema ----
    print("\nCustomer Table Columns:")
    schema_result = conn.execute(text("PRAGMA table_info(Customer);")).fetchall()
    for col in schema_result:
        print(col)

    # ---- STEP 3: Display current customers including FavoriteGenre ----
    print("\nCurrent Customers with FavoriteGenre data (if exists):")
    try:
        customers = conn.execute(
            text("SELECT CustomerId, FirstName, LastName, Email, Country, FavoriteGenre FROM Customer")
        ).fetchall()

        for row in customers:
            print(row)
    except Exception as e:
        print("Error fetching customers:", e)
