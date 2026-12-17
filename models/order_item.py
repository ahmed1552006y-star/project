from database import get_db


class OrderItem:
    def __init__(self, row):
        self.id = row["OrderItemID"]
        self.order_id = row["OrderID"]
        self.food_item_id = row["FoodItemID"]
        self.quantity = row["Quantity"]
        self.subtotal = round(float(row["Subtotal"]), 2)
        self.name = row["Name"] if "Name" in row.keys() else ""
        self.unit_price = round(float(row["Price"]), 2) if "Price" in row.keys() else 0.0

    @staticmethod
    def calculate_subtotal(price, quantity):
        return round(price * quantity, 2)

    @classmethod
    def find_by_order(cls, order_id):
        rows = get_db().execute(
            "SELECT oi.*, f.Name, f.Price FROM OrderItem oi "
            "JOIN FoodItem f ON f.FoodItemID = oi.FoodItemID WHERE oi.OrderID = ? "
            "ORDER BY oi.OrderItemID", (order_id,)).fetchall()
        return [cls(r) for r in rows]
