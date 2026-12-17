from database import get_db, now_str
from services.payment_gateway_service import PaymentGatewayService

METHODS = ["Credit Card", "Digital Wallet", "COD"]


class Transaction:
    def __init__(self, row):
        self.id = row["TransactionID"]
        self.order_id = row["OrderID"]
        self.method = row["PaymentMethod"]
        self.status = row["PaymentStatus"]
        self.amount = round(float(row["Amount"]), 2)
        self.date = row["TransactionDate"]

    # ---------- payment (UC-04) ----------
    @classmethod
    def process_payment(cls, order, method, details):
        """Create the payment record of an order.

        COD: no online payment, record is 'Pending' until the cash is collected.
        Credit Card / Digital Wallet: charged through the Payment Gateway; the record is
        'Success' if approved or 'Failed' if declined (FR-08.6).
        Returns (transaction, gateway_message).
        """
        message = ""
        if method == "COD":
            status = "Pending"
            message = "Pay in cash when your order arrives."
        else:
            result = PaymentGatewayService().charge(method, order.total, details)
            status = "Success" if result["approved"] else "Failed"
            message = result["message"]
        conn = get_db()
        with conn:
            cur = conn.execute(
                "INSERT INTO \"Transaction\"(OrderID, PaymentMethod, PaymentStatus, Amount, TransactionDate) "
                "VALUES (?,?,?,?,?)", (order.id, method, status, order.total, now_str()))
        return cls.get(cur.lastrowid), message

    @classmethod
    def record_cash_collected(cls, order_id):
        """Cash on Delivery: Pending -> Success once the Admin confirms the cash was collected."""
        conn = get_db()
        with conn:
            cur = conn.execute(
                "UPDATE \"Transaction\" SET PaymentStatus='Success', TransactionDate=? "
                "WHERE OrderID=? AND PaymentMethod='COD' AND PaymentStatus='Pending'",
                (now_str(), order_id))
        return cur.rowcount > 0

    # ---------- queries (UC-09) ----------
    @classmethod
    def get(cls, tx_id):
        row = get_db().execute("SELECT * FROM \"Transaction\" WHERE TransactionID=?", (tx_id,)).fetchone()
        return cls(row) if row else None

    @classmethod
    def find_by_order(cls, order_id):
        rows = get_db().execute(
            "SELECT * FROM \"Transaction\" WHERE OrderID=? ORDER BY TransactionID", (order_id,)).fetchall()
        return [cls(r) for r in rows]

    @classmethod
    def find_all(cls):
        rows = get_db().execute("SELECT * FROM \"Transaction\" ORDER BY TransactionDate DESC, TransactionID DESC").fetchall()
        return [cls(r) for r in rows]

    @classmethod
    def find_by_date(cls, date_from, date_to):
        """Transactions from date_from 00:00:00 up to date_to 23:59:59 (inclusive)."""
        rows = get_db().execute(
            "SELECT * FROM \"Transaction\" WHERE TransactionDate >= ? AND TransactionDate <= ? "
            "ORDER BY TransactionDate DESC, TransactionID DESC",
            (f"{date_from} 00:00:00", f"{date_to} 23:59:59")).fetchall()
        return [cls(r) for r in rows]

    @staticmethod
    def calculate_revenue(transactions):
        """Revenue = sum of the successful payments (failed and pending ones are not revenue)."""
        return round(sum(t.amount for t in transactions if t.status == "Success"), 2)
