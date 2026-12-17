import re

from werkzeug.security import generate_password_hash

from database import get_db
from .account import Account, EMAIL_RE, validate_password


class Customer(Account):
    table = "Customer"
    id_col = "CustomerID"
    role = "customer"

    def __init__(self, row):
        super().__init__(row)
        self.phone = row["Phone"]
        self.address = row["Address"]

    # ---------- registration (UC-01) ----------
    @staticmethod
    def validate(data):
        """Validate registration data. Returns a dict {field: message}."""
        errors = {}
        name = (data.get("name") or "").strip()
        email = (data.get("email") or "").strip()
        phone = re.sub(r"[\s\-]", "", (data.get("phone") or ""))
        address = (data.get("address") or "").strip()
        if len(name) < 2:
            errors["name"] = "Please enter your full name."
        if not EMAIL_RE.match(email):
            errors["email"] = "Please enter a valid email address."
        pw_error = validate_password(data.get("password"))
        if pw_error:
            errors["password"] = pw_error
        if not re.fullmatch(r"\+?\d{8,15}", phone):
            errors["phone"] = "Phone number must contain 8 to 15 digits."
        if len(address) < 5:
            errors["address"] = "Please enter your delivery address."
        return errors

    @staticmethod
    def email_exists(email):
        from .admin import Admin
        email = (email or "").strip()
        return bool(Customer.find_by_email(email) or Admin.find_by_email(email))

    @classmethod
    def register(cls, data):
        """Create the account (password stored only as a hash). Returns the new Customer."""
        conn = get_db()
        with conn:
            cur = conn.execute(
                "INSERT INTO Customer(Name, Email, PasswordHash, Phone, Address) VALUES (?,?,?,?,?)",
                (data["name"].strip(), data["email"].strip().lower(),
                 generate_password_hash(data["password"]),
                 re.sub(r"[\s\-]", "", data["phone"]), data["address"].strip()))
        return cls.find_by_id(cur.lastrowid)

    # ---------- admin side (UC-10) ----------
    @classmethod
    def find_all(cls):
        rows = get_db().execute("SELECT * FROM Customer ORDER BY Name COLLATE NOCASE").fetchall()
        return [cls(r) for r in rows]

    @classmethod
    def search(cls, keyword):
        like = f"%{(keyword or '').strip()}%"
        rows = get_db().execute(
            "SELECT * FROM Customer WHERE Name LIKE ? OR Email LIKE ? ORDER BY Name COLLATE NOCASE",
            (like, like)).fetchall()
        return [cls(r) for r in rows]

    def order_count(self):
        return get_db().execute("SELECT COUNT(*) FROM Orders WHERE CustomerID = ?",
                                (self.id,)).fetchone()[0]
