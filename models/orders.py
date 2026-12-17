from database import get_db, now_str
from .order_item import OrderItem
from .transaction import Transaction

STATUSES = ["Pending", "Preparing", "Out for Delivery", "Delivered"]


class Orders:
    def __init__(self, row):
        self.id = row["OrderID"]
        self.customer_id = row["CustomerID"]
        self.handled_by = row["HandledByAdminID"]
        self.total = round(float(row["TotalAmount"]), 2)
        self.status = row["OrderStatus"]
        self.delivery_address = row["DeliveryAddress"]
        self.order_date = row["OrderDate"]
        keys = row.keys()
        self.customer_name = row["CustomerName"] if "CustomerName" in keys else None
        self.payment_method = row["PayMethod"] if "PayMethod" in keys else None
        self.payment_status = row["PayStatus"] if "PayStatus" in keys else None

    _BASE = (
        "SELECT o.*, c.Name AS CustomerName, "
        "(SELECT PaymentMethod FROM \"Transaction\" t WHERE t.OrderID=o.OrderID "
        " ORDER BY t.TransactionID DESC LIMIT 1) AS PayMethod, "
        "(SELECT PaymentStatus FROM \"Transaction\" t WHERE t.OrderID=o.OrderID "
        " ORDER BY t.TransactionID DESC LIMIT 1) AS PayStatus "
        "FROM Orders o JOIN Customer c ON c.CustomerID = o.CustomerID "
    )

    # ---------- creation (UC-04) ----------
    @classmethod
    def create(cls, customer_id, delivery_address, cart):
        """Save the order and its order items atomically with status 'Pending' (NFR-9)."""
        conn = get_db()
        total = cart.calculate_total()
        with conn:                                   # one transaction: all or nothing
            cur = conn.execute(
                "INSERT INTO Orders(CustomerID, TotalAmount, OrderStatus, DeliveryAddress, OrderDate) "
                "VALUES (?,?,?,?,?)", (customer_id, total, "Pending", delivery_address.strip(), now_str()))
            order_id = cur.lastrowid
            for item in cart.items:
                conn.execute(
                    "INSERT INTO OrderItem(OrderID, FoodItemID, Quantity, Subtotal) VALUES (?,?,?,?)",
                    (order_id, item.food_item.id, item.quantity,
                     OrderItem.calculate_subtotal(item.food_item.price, item.quantity)))
        return cls.get(order_id)

    def calculate_total(self):
        return round(sum(i.subtotal for i in OrderItem.find_by_order(self.id)), 2)

    # ---------- queries ----------
    @classmethod
    def get(cls, order_id):
        row = get_db().execute(cls._BASE + "WHERE o.OrderID = ?", (order_id,)).fetchone()
        return cls(row) if row else None

    @classmethod
    def find_by_customer(cls, customer_id):
        rows = get_db().execute(cls._BASE + "WHERE o.CustomerID = ? ORDER BY o.OrderID DESC",
                                (customer_id,)).fetchall()
        return [cls(r) for r in rows]

    @classmethod
    def find_incoming(cls, status=None):
        sql = cls._BASE
        params = []
        if status:
            sql += "WHERE o.OrderStatus = ? "
            params.append(status)
        sql += "ORDER BY o.OrderID DESC"
        return [cls(r) for r in get_db().execute(sql, params).fetchall()]

    def get_details(self):
        """Return the order items and the payment transactions of this order."""
        return OrderItem.find_by_order(self.id), Transaction.find_by_order(self.id)

    # ---------- status (UC-06) ----------
    def update_status(self, status, admin_id):
        conn = get_db()
        with conn:
            conn.execute("UPDATE Orders SET OrderStatus = ?, HandledByAdminID = ? WHERE OrderID = ?",
                         (status, admin_id, self.id))
        self.status = status
        self.handled_by = admin_id

    @property
    def is_paid(self):
        return self.payment_status == "Success"

    @property
    def is_cod(self):
        return self.payment_method == "COD"

    @property
    def can_be_processed(self):
        """An order is processed only when it is paid online or is Cash on Delivery."""
        return self.is_paid or self.is_cod

    @staticmethod
    def count_by_status():
        rows = get_db().execute("SELECT OrderStatus, COUNT(*) FROM Orders GROUP BY OrderStatus").fetchall()
        result = {s: 0 for s in STATUSES}
        result.update({r[0]: r[1] for r in rows})
        return result
