"""Shared behaviour of the two account types (Customer and Admin)."""
import hashlib
import re
import unicodedata

from flask import current_app
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

from database import get_db

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")


def validate_password(password):
    """Return an error message, or None when the password is acceptable."""
    if not password or len(password) < 8:
        return "Password must be at least 8 characters long."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return "Password must contain at least one letter and one digit."
    return None


def _clean_email(email):
    """Drop invisible characters (diacritics, RTL/LTR marks) that sometimes get pasted with an e-mail."""
    return "".join(ch for ch in (email or "") if unicodedata.category(ch) not in ("Mn", "Cf", "Cc")).strip()


def _fingerprint(password_hash):
    return hashlib.sha256(password_hash.encode()).hexdigest()[:16]


class Account:
    table = None
    id_col = None
    role = None

    def __init__(self, row):
        self.id = row[self.id_col]
        self.name = row["Name"]
        self.email = row["Email"]
        self.password_hash = row["PasswordHash"]

    # ---------- queries ----------
    @classmethod
    def find_by_email(cls, email):
        email = _clean_email(email)
        if not email:
            return None
        row = get_db().execute(
            f"SELECT * FROM {cls.table} WHERE lower(Email) = lower(?)", (email,)
        ).fetchone()
        return cls(row) if row else None

    @classmethod
    def find_by_id(cls, account_id):
        row = get_db().execute(
            f"SELECT * FROM {cls.table} WHERE {cls.id_col} = ?", (account_id,)
        ).fetchone()
        return cls(row) if row else None

    # ---------- authentication ----------
    @classmethod
    def login(cls, email, password):
        """Return the account when the credentials are valid, otherwise None."""
        account = cls.find_by_email(email)
        if account and check_password_hash(account.password_hash, password or ""):
            return account
        return None

    # ---------- password reset ----------
    def generate_reset_token(self):
        s = URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="password-reset")
        return s.dumps({"role": self.role, "id": self.id, "fp": _fingerprint(self.password_hash)})

    def set_password(self, new_password):
        new_hash = generate_password_hash(new_password)
        conn = get_db()
        with conn:
            conn.execute(f"UPDATE {self.table} SET PasswordHash = ? WHERE {self.id_col} = ?",
                         (new_hash, self.id))
        self.password_hash = new_hash


def find_account_by_email(email):
    """Look an e-mail up in Customer first, then Admin."""
    from .customer import Customer
    from .admin import Admin
    return Customer.find_by_email(email) or Admin.find_by_email(email)


def update_password_with_token(token, new_password):
    """Verify a reset token and store the new (hashed) password. Returns (ok, message)."""
    from .customer import Customer
    from .admin import Admin
    s = URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="password-reset")
    try:
        data = s.loads(token, max_age=current_app.config["RESET_TOKEN_MAX_AGE"])
    except SignatureExpired:
        return False, "This verification link has expired. Please request a new one."
    except BadSignature:
        return False, "This verification link is not valid."
    cls = Customer if data.get("role") == "customer" else Admin
    account = cls.find_by_id(data.get("id"))
    if account is None or _fingerprint(account.password_hash) != data.get("fp"):
        return False, "This verification link has already been used or is no longer valid."
    error = validate_password(new_password)
    if error:
        return False, error
    account.set_password(new_password)
    return True, "Your password has been updated. You can now log in."


def token_is_valid(token):
    """True if the token can still be used (used to decide whether to show the reset form)."""
    from .customer import Customer
    from .admin import Admin
    s = URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="password-reset")
    try:
        data = s.loads(token, max_age=current_app.config["RESET_TOKEN_MAX_AGE"])
    except (BadSignature, SignatureExpired):
        return False
    cls = Customer if data.get("role") == "customer" else Admin
    account = cls.find_by_id(data.get("id"))
    return bool(account and _fingerprint(account.password_hash) == data.get("fp"))
