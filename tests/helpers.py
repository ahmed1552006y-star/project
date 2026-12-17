"""Test environment: a fresh temporary database + Flask test clients."""
import os
import re
import sqlite3
import tempfile

from app import create_app, init_database

GOOD_CARD = dict(card_number="4242 4242 4242 4242", card_name="Ehab Hussein", card_expiry="12/30", card_cvv="123")
ADDRESS = "12 Nile Street, Maadi, Cairo"


class Env:
    def __init__(self, demo=False, csrf=False):
        self.tmp = tempfile.TemporaryDirectory()
        t = self.tmp.name
        self.db_path = os.path.join(t, "test.db")
        self.outbox = os.path.join(t, "outbox")
        self.app = create_app({
            "TESTING": True, "DATABASE": self.db_path, "OUTBOX_DIR": self.outbox,
            "UPLOAD_FOLDER": os.path.join(t, "uploads"), "CSRF_ENABLED": csrf,
            "SECRET_KEY": "test-secret", "DEMO_MODE": True})
        init_database(self.app, demo=demo)
        self._cust = self._adm = None

    def close(self):
        self.tmp.cleanup()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()

    # ---- clients ----
    def guest(self):
        return self.app.test_client()

    def login(self, client, email, password):
        return client.post("/login", data={"email": email, "password": password})

    def customer(self):
        if self._cust is None:
            self._cust = self.guest()
            r = self.login(self._cust, "EhabHussein2006@gmail.com", "Ehab692400415")
            assert r.status_code == 302, "customer login failed"
        return self._cust

    def admin(self):
        if self._adm is None:
            self._adm = self.guest()
            r = self.login(self._adm, "AdminEhab2006@gmail.com", "Maryam692400415")
            assert r.status_code == 302, "admin login failed"
        return self._adm

    def new_customer(self, name="Omar Hassan", email="omar@example.com", password="Omar@2026x"):
        c = self.guest()
        r = c.post("/register", data=dict(name=name, email=email, password=password,
                                          phone="01099998888", address="5 Tahrir Square, Cairo"))
        assert r.status_code == 302, "registration failed"
        self.login(c, email, password)
        return c

    # ---- actions ----
    def add(self, food_id, qty=1, client=None):
        return (client or self.customer()).post("/cart/add", data={"food_item_id": food_id, "quantity": qty,
                                                                   "next": "/cart"}, follow_redirects=True)

    def place(self, method, client=None, address=ADDRESS, **details):
        data = {"payment_method": method, "delivery_address": address}
        data.update(details)
        return (client or self.customer()).post("/checkout/place", data=data)

    def order_with_item(self, method="COD", food_id=1, qty=2, client=None, **details):
        self.add(food_id, qty, client)
        return self.place(method, client, **details)

    # ---- database helpers ----
    def sql(self, query, params=()):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        rows = conn.execute(query, params).fetchall()
        conn.commit()
        conn.close()
        return rows

    def one(self, query, params=()):
        rows = self.sql(query, params)
        return rows[0][0] if rows else None

    def last_email_link(self):
        with open(os.path.join(self.outbox, "emails.log"), encoding="utf-8") as f:
            links = re.findall(r"password: (\S+)", f.read())
        return links[-1]


def text(resp):
    return resp.get_data(as_text=True)


def has(resp, *needles):
    body = text(resp)
    for n in needles:
        assert n in body, f"expected to find '{n}' on the page"


def hasnt(resp, *needles):
    body = text(resp)
    for n in needles:
        assert n not in body, f"did not expect to find '{n}' on the page"
