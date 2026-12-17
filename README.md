# Bite Basket – Online Food Ordering System (Phase 2 implementation)

Web application built from the Bite Basket SRS (Phase 2): **Python 3 + Flask + SQLite**, front end in
**HTML + Bootstrap 5** (bundled locally – works offline), organised with the **MVC** pattern of SRS Sections 9–10.

## Run it

```bash
pip install -r requirements.txt      # only Flask is needed
python app.py                        # creates the database with sample data on first run
# open http://127.0.0.1:5000
```

To reset the database: delete `instance/bitebasket.db` and run again (or `flask --app app init-db`).

| Role | Email | Password |
|---|---|---|
| Admin | AdminEhab2006@gmail.com | Maryam692400415 |
| Customer | EhabHussein2006@gmail.com | Ehab692400415 |

Payment test data: card `4242 4242 4242 4242` (approved), `4000 0000 0000 0002` (declined), any expiry in the
future (e.g. `12/30`), any 3-digit CVV; wallet `01012345678` + PIN `1234` (approved), a wallet number ending
in `0000` is declined. Payment, e-mail and notifications are **simulated** (no real provider is called);
e-mails and notifications are written to `outbox/*.log`, and in demo mode the reset link is also shown on screen.

## The 6 implemented modules (all worked and tested)

| # | Module | Use cases | Controllers | Models / services |
|---|---|---|---|---|
| 1 | Authentication | UC-01 Register, UC-02 Login + Reset Password | AuthController | Customer, Admin, EmailService |
| 2 | Menu & Shopping Cart | UC-03, UC-07 | MenuController, CartController | FoodItem, Cart, CartItem |
| 3 | Checkout & Payment | UC-04 | OrderController | Orders, OrderItem, Transaction, PaymentGatewayService |
| 4 | Order Tracking & Status | UC-08, UC-06 | OrderController, AdminOrderController | Orders, Transaction, NotificationService |
| 5 | Admin Food Management | UC-05 | AdminFoodController | FoodItem |
| 6 | Admin Reports | UC-09, UC-10 | AdminTransactionController, AdminCustomerController | Transaction, Customer |

## Project structure (MVC)

```
app.py                 application factory + routes (View -> Controller)
config.py  database.py schema.sql seed.py
controllers/           C – AuthController, MenuController, CartController, OrderController,
                           AdminFoodController, AdminOrderController, AdminTransactionController,
                           AdminCustomerController, AdminDashboardController
models/                M – Customer, Admin, FoodItem, Orders, OrderItem, Transaction, Cart, CartItem
services/              PaymentGatewayService, EmailService, NotificationService
templates/ static/     V – Jinja2 + Bootstrap pages (customer pages + templates/admin/)
tests/ run_tests.py    78 automated test cases (one per row of the test-case table)
docs/                  test-case table (Excel) and screenshots
```

Operation names follow the SRS class diagram in Python `snake_case`
(`Register()` -> `Customer.register()`, `CalculateTotal()` -> `Cart.calculate_total()`,
`UpdateStatus()` -> `Orders.update_status()`, `ProcessPayment()` -> `Transaction.process_payment()`,
`SetAvailability()` -> `FoodItem.set_availability()`, `UpdateDetails()` -> `FoodItem.update_details()`, ...).

Design patterns used: **MVC**, **Singleton** (`Database`), **Strategy** (one payment strategy per payment method in
`payment_gateway_service.py`), **Service layer** for external systems.

## Tests

```bash
python run_tests.py                  # runs all 78 test cases, writes test_results.json
python build_test_report.py          # (needs openpyxl) rebuilds docs/Bite_Basket_Test_Cases.xlsx
```

`Bite_Basket_Test_Cases.xlsx` is the test-case table: the *automated* result columns are filled by the run above;
the orange *manual* columns are for you to fill while you execute the cases by hand and record the video
(sheet "Video Script" gives a suggested order, sheet "Test Data" the accounts and card numbers).

## Where the implementation adds detail to the SRS (update the SRS if you want it to match exactly)

* An item that appears in past orders cannot be deleted (it can be disabled) – keeps the order history valid.
* An order whose online payment failed cannot be moved past "Pending" by the Admin.
* "Cash collected" is a checkbox on the Admin order page (UC-06 / FR-12.5).
* The password-reset token is a signed, time-limited, single-use token (no extra database column).
* Password rule: at least 8 characters with a letter and a digit. Quantity per item: 1 to 50.
* The cart lives in the session; changing the cart cancels an unpaid order left by a failed payment attempt.
* Order-status "real-time" tracking: the order page polls the server every 8 seconds.
