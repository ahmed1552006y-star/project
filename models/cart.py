"""Shopping cart: lives in the session only (no database table, SRS Section 6.1)."""
from flask import current_app

from .food_item import FoodItem


class CartItem:
    def __init__(self, food_item, quantity):
        self.food_item = food_item
        self.quantity = quantity

    def set_quantity(self, quantity):
        self.quantity = quantity

    def calculate_subtotal(self):
        return round(self.food_item.price * self.quantity, 2)

    @property
    def subtotal(self):
        return self.calculate_subtotal()


class Cart:
    def __init__(self):
        self.items = []          # list of CartItem

    # ---------- persistence in the session ----------
    @classmethod
    def from_session(cls, session):
        cart = cls()
        for entry in session.get("cart", []):
            food = FoodItem.get_details(entry["id"])
            if food and food.is_available:                # disabled/deleted items drop out
                cart.items.append(CartItem(food, int(entry["qty"])))
        return cart

    def save(self, session):
        session["cart"] = [{"id": i.food_item.id, "qty": i.quantity} for i in self.items]
        session.modified = True

    # ---------- operations ----------
    def _find(self, food_item_id):
        for item in self.items:
            if item.food_item.id == food_item_id:
                return item
        return None

    @staticmethod
    def max_quantity():
        return current_app.config["MAX_ITEM_QUANTITY"]

    def add_item(self, food_item, quantity):
        existing = self._find(food_item.id)
        if existing:                                       # same item twice -> add quantities
            existing.set_quantity(min(existing.quantity + quantity, self.max_quantity()))
        else:
            self.items.append(CartItem(food_item, min(quantity, self.max_quantity())))

    def update_quantity(self, food_item_id, quantity):
        item = self._find(food_item_id)
        if item is None:
            return False
        item.set_quantity(quantity)
        return True

    def remove_item(self, food_item_id):
        item = self._find(food_item_id)
        if item is None:
            return False
        self.items.remove(item)
        return True

    def calculate_total(self):
        return round(sum(i.calculate_subtotal() for i in self.items), 2)

    def clear(self):
        self.items = []

    def is_empty(self):
        return len(self.items) == 0

    @property
    def total(self):
        return self.calculate_total()

    @property
    def count(self):
        return sum(i.quantity for i in self.items)
