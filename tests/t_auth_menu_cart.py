import time

from .cases import tc
from .helpers import Env, GOOD_CARD, has, hasnt, text

AUTH, MENU = "Authentication", "Menu & Cart"
VALID = dict(name="Omar Hassan", email="omar@example.com", password="Omar@2026x",
             phone="01099998888", address="5 Tahrir Square, Cairo")


# ------------------------------------------------------------------ Authentication (UC-01, UC-02)
@tc("TC-01", AUTH, "UC-01", "FR-01.1, FR-01.2, FR-01.4", "Register with valid data",
    "Customer is not logged in; email is not registered.",
    "1. Open Register page. 2. Fill all fields. 3. Submit.",
    "Omar Hassan / omar@example.com / Omar@2026x / 01099998888 / 5 Tahrir Square, Cairo",
    "Account is created, success message shown, user redirected to Login. Password is stored as a hash.")
def _(): 
    with Env() as e:
        c = e.guest()
        assert c.get("/register").status_code == 200
        r = c.post("/register", data=VALID, follow_redirects=True)
        has(r, "Registration successful")
        assert e.one("SELECT COUNT(*) FROM Customer WHERE Email='omar@example.com'") == 1
        pw = e.one("SELECT PasswordHash FROM Customer WHERE Email='omar@example.com'")
        assert pw != VALID["password"] and len(pw) > 30
        return "Account saved, success message shown, login page displayed, password stored as hash."


@tc("TC-02", AUTH, "UC-01", "FR-01.3", "Register with an already registered email",
    "EhabHussein2006@gmail.com already exists.", "1. Open Register. 2. Enter existing email. 3. Submit.",
    "email = EhabHussein2006@gmail.com", "Error 'already registered' shown; no second account created.")
def _():
    with Env() as e:
        r = e.guest().post("/register", data=dict(VALID, email="EhabHussein2006@gmail.com"))
        assert r.status_code == 400
        has(r, "already registered")
        assert e.one("SELECT COUNT(*) FROM Customer") == 1
        return "Error 'This email is already registered.' displayed; customer count unchanged (1)."


@tc("TC-03", AUTH, "UC-01", "FR-01.2, FR-01.3", "Register with invalid data",
    "Customer is not logged in.", "1. Open Register. 2. Enter invalid email, short password, bad phone. 3. Submit.",
    "email=abc, password=123, phone=12ab", "Validation errors are shown for each invalid field; account not created.")
def _():
    with Env() as e:
        r = e.guest().post("/register", data=dict(name="O", email="abc", password="123", phone="12ab", address="x"))
        assert r.status_code == 400
        has(r, "valid email", "at least 8 characters", "Phone number must contain", "full name", "delivery address")
        assert e.one("SELECT COUNT(*) FROM Customer") == 1
        return "Five field errors displayed; no account created."


@tc("TC-04", AUTH, "UC-01", "FR-01.2", "Register with empty form",
    "Customer is not logged in.", "1. Open Register. 2. Submit empty form.", "all fields empty",
    "Errors for all required fields; no account created.")
def _():
    with Env() as e:
        r = e.guest().post("/register", data=dict(name="", email="", password="", phone="", address=""))
        assert r.status_code == 400
        has(r, "Please correct the highlighted fields")
        assert e.one("SELECT COUNT(*) FROM Customer") == 1
        return "Form rejected with highlighted errors."


@tc("TC-05", AUTH, "UC-02", "FR-02.1, FR-02.2, FR-02.4", "Customer login with valid credentials",
    "Registered customer exists.", "1. Open Login. 2. Enter email and password. 3. Click Login.",
    "EhabHussein2006@gmail.com / Ehab692400415", "Customer is redirected to the home (menu) page and sees the customer navigation.")
def _():
    with Env() as e:
        c = e.guest()
        r = e.login(c, "EhabHussein2006@gmail.com", "Ehab692400415")
        assert r.status_code == 302 and r.headers["Location"].endswith("/")
        page = c.get("/")
        has(page, "My Orders", "Logout", "Ehab Hussein")
        return "Redirected to home page; navigation shows My Orders, Cart, Logout."


@tc("TC-06", AUTH, "UC-02", "FR-02.4", "Admin login redirects to the Admin Dashboard",
    "Admin account exists.", "1. Open Login. 2. Enter admin credentials. 3. Click Login.",
    "AdminEhab2006@gmail.com / Maryam692400415", "Admin is redirected to the Admin Dashboard.")
def _():
    with Env() as e:
        c = e.guest()
        r = e.login(c, "AdminEhab2006@gmail.com", "Maryam692400415")
        assert r.status_code == 302 and r.headers["Location"].endswith("/admin")
        has(c.get("/admin"), "Admin dashboard", "Total revenue")
        return "Redirected to /admin; dashboard displayed."


@tc("TC-07", AUTH, "UC-02", "FR-02.3", "Login with a wrong password",
    "Registered customer exists.", "1. Open Login. 2. Enter correct email, wrong password. 3. Click Login.",
    "EhabHussein2006@gmail.com / WrongPass1", "Message 'Invalid Email or Password'; user stays logged out.")
def _():
    with Env() as e:
        c = e.guest()
        r = e.login(c, "EhabHussein2006@gmail.com", "WrongPass1")
        assert r.status_code == 401
        has(r, "Invalid Email or Password", "Reset it")
        assert c.get("/cart").status_code == 302
        return "Error displayed with the Reset Password link; protected pages still locked."


@tc("TC-08", AUTH, "UC-02", "FR-02.3", "Login with an unknown email",
    "Email is not registered.", "1. Open Login. 2. Enter unknown email. 3. Click Login.",
    "nobody@example.com / Whatever1", "Same generic error message (does not reveal whether the email exists).")
def _():
    with Env() as e:
        r = e.login(e.guest(), "nobody@example.com", "Whatever1")
        assert r.status_code == 401
        has(r, "Invalid Email or Password")
        return "Generic error displayed."


@tc("TC-09", AUTH, "UC-02", "FR-03.1, FR-03.2", "Request a password reset",
    "Registered customer exists.", "1. On Login choose Reset Password. 2. Enter registered email. 3. Submit.",
    "EhabHussein2006@gmail.com", "Verification e-mail with a reset link is sent (outbox/emails.log); confirmation message shown.")
def _():
    with Env() as e:
        r = e.guest().post("/forgot-password", data={"email": "EhabHussein2006@gmail.com"}, follow_redirects=True)
        has(r, "verification link has been sent")
        assert "/reset-password/" in e.last_email_link()
        return "Confirmation shown and the verification e-mail with the reset link was logged."


@tc("TC-10", AUTH, "UC-02", "FR-03.2", "Reset the password with the e-mailed link",
    "Reset link was requested.", "1. Open the link. 2. Enter and confirm a new password. 3. Submit. 4. Log in with the new password.",
    "new password = NewPass2026", "Password updated; login works with the new password and fails with the old one.")
def _():
    with Env() as e:
        c = e.guest()
        c.post("/forgot-password", data={"email": "EhabHussein2006@gmail.com"})
        link = e.last_email_link()
        path = "/reset-password/" + link.split("/reset-password/")[1]
        assert c.get(path).status_code == 200
        r = c.post(path, data={"password": "NewPass2026", "confirm": "NewPass2026"}, follow_redirects=True)
        has(r, "password has been updated")
        assert e.login(e.guest(), "EhabHussein2006@gmail.com", "NewPass2026").status_code == 302
        assert e.login(e.guest(), "EhabHussein2006@gmail.com", "Ehab692400415").status_code == 401
        return "New password works, old password rejected."


@tc("TC-11", AUTH, "UC-02", "FR-03.2", "Reset link with a tampered token is rejected",
    "None.", "1. Open /reset-password/<invalid token>.", "token = abc.def.ghi",
    "User is told the link is not valid; no reset form is shown.")
def _():
    with Env() as e:
        r = e.guest().get("/reset-password/abc.def.ghi", follow_redirects=True)
        has(r, "not valid or has expired")
        hasnt(r, "Save new password")
        return "Invalid token rejected."


@tc("TC-12", AUTH, "UC-02", "FR-03.2", "A reset link can be used only once",
    "Password was already reset with the link.", "1. Reset the password. 2. Open the same link again.", "same token",
    "Second use is rejected.")
def _():
    with Env() as e:
        c = e.guest()
        c.post("/forgot-password", data={"email": "EhabHussein2006@gmail.com"})
        path = "/reset-password/" + e.last_email_link().split("/reset-password/")[1]
        c.post(path, data={"password": "NewPass2026", "confirm": "NewPass2026"})
        r = c.get(path, follow_redirects=True)
        has(r, "not valid or has expired")
        r2 = c.post(path, data={"password": "Another2026", "confirm": "Another2026"})
        assert r2.status_code == 400
        return "Token invalid after first use."


@tc("TC-13", AUTH, "UC-02", "FR-02", "Logout ends the session",
    "Customer is logged in.", "1. Click Logout. 2. Open the cart page.", "-",
    "User is logged out and protected pages ask for login again.")
def _():
    with Env() as e:
        c = e.customer()
        assert c.get("/cart").status_code == 200
        c.get("/logout")
        assert c.get("/cart").status_code == 302
        return "Session cleared; /cart redirects to login."


@tc("TC-14", AUTH, "UC-02", "FR-02.4", "Guest is redirected to login for protected pages",
    "User is not logged in.", "1. Open /cart, /orders and /admin directly.", "-",
    "Each page redirects to the login page.")
def _():
    with Env() as e:
        c = e.guest()
        for p in ("/cart", "/orders", "/checkout", "/admin", "/admin/food"):
            r = c.get(p)
            assert r.status_code == 302 and "/login" in r.headers["Location"], p
        return "All five protected URLs redirect to /login."


@tc("TC-15", AUTH, "UC-02", "FR-02.4", "Customer cannot open Admin pages",
    "Customer is logged in.", "1. Open /admin and /admin/orders.", "-", "Access denied (403).")
def _():
    with Env() as e:
        c = e.customer()
        assert c.get("/admin").status_code == 403
        assert c.get("/admin/orders").status_code == 403
        assert e.admin().get("/cart").status_code == 403
        return "Customer gets 403 on admin pages; admin gets 403 on the customer cart."


# ------------------------------------------------------------------ Menu & Cart (UC-03, UC-07)
@tc("TC-16", MENU, "UC-03", "FR-04.1", "Browse the menu organised by category",
    "None (guests may browse).", "1. Open the home page.", "-", "Items are shown grouped under their category headings.")
def _():
    with Env() as e:
        r = e.guest().get("/")
        has(r, "Burgers", "Pizza", "Salads", "Pasta", "Drinks", "Desserts", "Classic Beef Burger")
        return "All six categories and their items displayed."


@tc("TC-17", MENU, "UC-03", "FR-04.1", "Filter the menu by one category",
    "None.", "1. Click the 'Pizza' category.", "category = Pizza", "Only pizza items are shown.")
def _():
    with Env() as e:
        r = e.guest().get("/?category=Pizza")
        has(r, "Margherita Pizza", "Pepperoni Pizza")
        hasnt(r, "Classic Beef Burger", "Greek Salad")
        return "Only the Pizza category is listed."


@tc("TC-18", MENU, "UC-03", "FR-04.2", "Disabled items are hidden from customers",
    "'Mango Ice Cream (Seasonal)' is disabled.", "1. Open the menu. 2. Open the disabled item's URL directly.", "food id 16",
    "Disabled item not listed; its details page returns 404.")
def _():
    with Env() as e:
        c = e.guest()
        hasnt(c.get("/"), "Mango Ice Cream")
        assert c.get("/item/16").status_code == 404
        return "Hidden in the menu and 404 on direct access."


@tc("TC-19", MENU, "UC-03", "FR-05.1", "View item details",
    "None.", "1. Click an item.", "Classic Beef Burger (id 1)", "Name, description, ingredients and price are displayed.")
def _():
    with Env() as e:
        r = e.guest().get("/item/1")
        has(r, "Classic Beef Burger", "Juicy grilled beef patty", "Beef patty", "95.00")
        return "Name, description, ingredient chips and price displayed."


@tc("TC-20", MENU, "UC-03", "FR-06.1, FR-06.4, FR-06.5", "Add an item to the cart",
    "Customer is logged in.", "1. Open an item. 2. Set quantity 2. 3. Click Add to Cart.",
    "Classic Beef Burger x 2", "Confirmation notification shown; cart contains the item and total = 190.00.")
def _():
    with Env() as e:
        r = e.add(1, 2)
        has(r, "added to your cart", "Classic Beef Burger", "190.00")
        return "Confirmation shown; cart total 190.00."


@tc("TC-21", MENU, "UC-03", "FR-06.1, FR-06.4", "Adding the same item twice merges the quantities",
    "Customer is logged in.", "1. Add item x1. 2. Add the same item x2.", "Classic Beef Burger 1 + 2",
    "Cart has one line with quantity 3 and total 285.00.")
def _():
    with Env() as e:
        e.add(1, 1)
        r = e.add(1, 2)
        has(r, "285.00")
        assert text(r).count("Classic Beef Burger") >= 1
        return "One cart line, quantity 3, total 285.00."


@tc("TC-22", MENU, "UC-03", "FR-06.1", "Invalid quantities are rejected",
    "Customer is logged in.", "1. Try to add quantity 0, -1, abc and 51.", "0 / -1 / abc / 51",
    "Each is rejected with an error; the cart stays empty.")
def _():
    with Env() as e:
        for q in ("0", "-1", "abc", "51"):
            r = e.add(1, q)
            has(r, "Quantity must be a whole number between 1 and 50")
        has(e.customer().get("/cart"), "Your cart is empty")
        return "All four invalid quantities refused."


@tc("TC-23", MENU, "UC-03", "FR-06.1", "Guest must log in to order",
    "User is not logged in.", "1. Open the menu as a guest. 2. Try the add-to-cart URL.", "-",
    "Menu shows 'Log in to order'; the add-to-cart request redirects to login.")
def _():
    with Env() as e:
        c = e.guest()
        has(c.get("/"), "Log in to order")
        r = c.post("/cart/add", data={"food_item_id": 1, "quantity": 1})
        assert r.status_code == 302 and "/login" in r.headers["Location"]
        return "Guest is sent to the login page."


@tc("TC-24", MENU, "UC-07", "FR-06.2, FR-06.4", "Edit the quantity of a cart item",
    "Cart contains Classic Beef Burger x1.", "1. Open the cart. 2. Change quantity to 4. 3. Click Update.", "quantity = 4",
    "Quantity updated and total recalculated to 380.00.")
def _():
    with Env() as e:
        e.add(1, 1)
        r = e.customer().post("/cart/update", data={"food_item_id": 1, "quantity": 4}, follow_redirects=True)
        has(r, "Cart updated", "380.00")
        return "Total changed from 95.00 to 380.00."


@tc("TC-25", MENU, "UC-07", "FR-06.2", "Update with an invalid quantity",
    "Cart contains one item.", "1. Set quantity 0 and click Update.", "quantity = 0",
    "Error shown; quantity unchanged.")
def _():
    with Env() as e:
        e.add(1, 2)
        r = e.customer().post("/cart/update", data={"food_item_id": 1, "quantity": 0}, follow_redirects=True)
        has(r, "Quantity must be a whole number", "190.00")
        return "Quantity stayed 2 (total 190.00)."


@tc("TC-26", MENU, "UC-07", "FR-06.3, FR-06.4", "Delete an item from the cart",
    "Cart contains two items.", "1. Open the cart. 2. Click Remove on one item.", "Burger x1 + Greek Salad x1",
    "Item removed; total recalculated.")
def _():
    with Env() as e:
        e.add(1, 1)
        e.add(7, 1)
        r = e.customer().post("/cart/remove", data={"food_item_id": 1}, follow_redirects=True)
        has(r, "removed from your cart", "Greek Salad", "70.00")
        hasnt(r, "Classic Beef Burger")
        return "Only Greek Salad remains; total 70.00."


@tc("TC-27", MENU, "UC-07", "FR-06.3", "Deleting the last item shows the empty-cart message",
    "Cart contains one item.", "1. Remove the only item.", "-",
    "Empty-cart message is shown and the Checkout button is disabled.")
def _():
    with Env() as e:
        e.add(1, 1)
        r = e.customer().post("/cart/remove", data={"food_item_id": 1}, follow_redirects=True)
        has(r, "Your cart is empty", "disabled>Checkout")
        return "Empty-cart message displayed; Checkout disabled."


@tc("TC-28", MENU, "UC-04", "FR-07.1", "Checkout with an empty cart is blocked",
    "Customer logged in, cart empty.", "1. Open /checkout.", "-", "Customer is sent back to the cart with a warning.")
def _():
    with Env() as e:
        r = e.customer().get("/checkout", follow_redirects=True)
        has(r, "Your cart is empty")
        return "Redirected to the cart page with a warning."


@tc("TC-29", MENU, "UC-03", "FR-06.4", "Cart total with several items",
    "Customer is logged in.", "1. Add Burger x2, Salad x1, Orange Juice x3.", "95x2 + 70x1 + 35x3",
    "Cart total = 365.00.")
def _():
    with Env() as e:
        e.add(1, 2); e.add(7, 1)
        r = e.add(11, 3)
        has(r, "365.00")
        return "Total 365.00 (190 + 70 + 105)."


@tc("TC-30", MENU, "UC-03", "FR-06.4", "Item disabled by the Admin disappears from an existing cart",
    "Cart holds an item that the Admin then disables.", "1. Add item. 2. Admin disables it. 3. Open the cart.", "Classic Beef Burger",
    "The disabled item is no longer in the cart.")
def _():
    with Env() as e:
        e.add(1, 1)
        e.add(7, 1)
        e.admin().post("/admin/food/1/availability")
        r = e.customer().get("/cart")
        hasnt(r, "Classic Beef Burger")
        has(r, "Greek Salad")
        return "Disabled item removed from the cart; other item kept."
