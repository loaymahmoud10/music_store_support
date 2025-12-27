import sys, os
from sqlalchemy import text

# Add project root to Python path so db_utils can be imported
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from db_utils import get_engine_for_chinook_db

# Create a single shared engine for queries
engine = get_engine_for_chinook_db()

def get_invoices_by_customer_sorted_by_date(customer_id: int):
    """Return all invoices for a customer sorted by date (most recent first)."""
    query = text("""
        SELECT InvoiceId, InvoiceDate, Total
        FROM Invoice
        WHERE CustomerId = :customer_id
        ORDER BY InvoiceDate DESC
    """)
    with engine.connect() as conn:
        rows = conn.execute(query, {"customer_id": customer_id}).fetchall()
    return [dict(row._mapping) for row in rows]

def get_invoices_sorted_by_unit_price():
    """Return all invoices sorted by highest total."""
    query = text("""
        SELECT InvoiceId, CustomerId, InvoiceDate, Total
        FROM Invoice
        ORDER BY Total DESC
    """)
    with engine.connect() as conn:
        rows = conn.execute(query).fetchall()
    return [dict(row._mapping) for row in rows]

def get_employee_by_invoice_and_customer(invoice_id: int, customer_id: int):
    """
    Return the employee (support rep) assigned to a given invoice and customer.
    """
    query = text("""
        SELECT Employee.FirstName, Employee.LastName, Employee.Title
        FROM Employee
        JOIN Customer ON Employee.EmployeeId = Customer.SupportRepId
        JOIN Invoice ON Customer.CustomerId = Invoice.CustomerId
        WHERE Invoice.InvoiceId = :invoice_id
          AND Customer.CustomerId = :customer_id
    """)
    with engine.connect() as conn:
        row = conn.execute(query, {"invoice_id": invoice_id, "customer_id": customer_id}).fetchone()
    return dict(row._mapping) if row else None

if __name__ == "__main__":
    # Quick tests
    print("Invoices for Customer 1 (sorted by date):", get_invoices_by_customer_sorted_by_date(1)[:3])
    print("Invoices sorted by highest total:", get_invoices_sorted_by_unit_price()[:3])
    print("Employee for Invoice 1, Customer 1:", get_employee_by_invoice_and_customer(1, 1))
