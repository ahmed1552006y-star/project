import re

from database import get_db


class FoodItem:
    def __init__(self, row):
        self.id = row["FoodItemID"]
        self.managed_by = row["ManagedByAdminID"]
        self.name = row["Name"]
        self.category = row["Category"]
        self.price = round(float(row["Price"]), 2)
        self.description = row["Description"] or ""
        self.ingredients = row["Ingredients"] or ""
        self.image_url = row["ImageURL"] or ""
        self.is_available = bool(row["IsAvailable"])

    @property
    def ingredient_list(self):
        return [i.strip() for i in re.split(r"[,\n]", self.ingredients) if i.strip()]

    # ---------- queries ----------
    @classmethod
    def find_all(cls):
        rows = get_db().execute(
            "SELECT * FROM FoodItem ORDER BY Category COLLATE NOCASE, Name COLLATE NOCASE").fetchall()
        return [cls(r) for r in rows]

    @classmethod
    def find_available_by_category(cls, category=None):
        """Only enabled items are returned (FR-04.2)."""
        sql = "SELECT * FROM FoodItem WHERE IsAvailable = 1"
        params = []
        if category:
            sql += " AND Category = ?"
            params.append(category)
        sql += " ORDER BY Category COLLATE NOCASE, Name COLLATE NOCASE"
        return [cls(r) for r in get_db().execute(sql, params).fetchall()]

    @classmethod
    def categories(cls, available_only=True):
        sql = "SELECT DISTINCT Category FROM FoodItem"
        if available_only:
            sql += " WHERE IsAvailable = 1"
        sql += " ORDER BY Category COLLATE NOCASE"
        return [r[0] for r in get_db().execute(sql).fetchall()]

    @classmethod
    def get_details(cls, food_item_id):
        row = get_db().execute("SELECT * FROM FoodItem WHERE FoodItemID = ?",
                               (food_item_id,)).fetchone()
        return cls(row) if row else None

    # ---------- validation / maintenance (UC-05) ----------
    @staticmethod
    def validate(details):
        errors = {}
        if len((details.get("name") or "").strip()) < 2:
            errors["name"] = "Name is required."
        if not (details.get("category") or "").strip():
            errors["category"] = "Category is required."
        try:
            price = float(details.get("price"))
            if price <= 0 or price > 100000:
                raise ValueError
        except (TypeError, ValueError):
            errors["price"] = "Price must be a number greater than 0."
        if len((details.get("description") or "").strip()) < 5:
            errors["description"] = "Please enter a short description."
        if not (details.get("ingredients") or "").strip():
            errors["ingredients"] = "Please list the ingredients."
        return errors

    @classmethod
    def create(cls, details, admin_id):
        conn = get_db()
        with conn:
            cur = conn.execute(
                "INSERT INTO FoodItem(ManagedByAdminID, Name, Category, Price, Description, "
                "Ingredients, ImageURL, IsAvailable) VALUES (?,?,?,?,?,?,?,?)",
                (admin_id, details["name"].strip(), details["category"].strip(),
                 round(float(details["price"]), 2), details["description"].strip(),
                 details["ingredients"].strip(), (details.get("image_url") or "").strip(),
                 1 if details.get("is_available", True) else 0))
        return cls.get_details(cur.lastrowid)

    def update_details(self, details, admin_id):
        conn = get_db()
        with conn:
            conn.execute(
                "UPDATE FoodItem SET ManagedByAdminID=?, Name=?, Category=?, Price=?, Description=?, "
                "Ingredients=?, ImageURL=?, IsAvailable=? WHERE FoodItemID=?",
                (admin_id, details["name"].strip(), details["category"].strip(),
                 round(float(details["price"]), 2), details["description"].strip(),
                 details["ingredients"].strip(), (details.get("image_url") or "").strip(),
                 1 if details.get("is_available", True) else 0, self.id))

    def set_availability(self, is_available, admin_id):
        conn = get_db()
        with conn:
            conn.execute("UPDATE FoodItem SET IsAvailable=?, ManagedByAdminID=? WHERE FoodItemID=?",
                         (1 if is_available else 0, admin_id, self.id))
        self.is_available = bool(is_available)

    def is_used_in_orders(self):
        return get_db().execute("SELECT COUNT(*) FROM OrderItem WHERE FoodItemID = ?",
                                (self.id,)).fetchone()[0] > 0

    def delete(self):
        """Delete the item. Items that appear in past orders cannot be deleted (history is kept)."""
        if self.is_used_in_orders():
            return False
        conn = get_db()
        with conn:
            conn.execute("DELETE FROM FoodItem WHERE FoodItemID = ?", (self.id,))
        return True
