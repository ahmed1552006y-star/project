"""Bite Basket - online food ordering system (Flask, MVC).

Run:  python app.py        then open http://127.0.0.1:5000
"""
import hmac
import os
import secrets

import click
from flask import Flask, abort, render_template, request, session, url_for

from config import Config
from controllers.admin_customer_controller import AdminCustomerController
from controllers.admin_dashboard_controller import AdminDashboardController
from controllers.admin_food_controller import AdminFoodController
from controllers.admin_order_controller import AdminOrderController
from controllers.admin_transaction_controller import AdminTransactionController
from controllers.auth_controller import AuthController
from controllers.base import admin_required, customer_required
from controllers.cart_controller import CartController
from controllers.menu_controller import MenuController
from controllers.order_controller import OrderController
from database import Database, close_db, get_db
from models import Cart
from seed import seed

CATEGORY_EMOJI = {"burgers": "🍔", "pizza": "🍕", "salads": "🥗", "pasta": "🍝",
                  "drinks": "🥤", "desserts": "🍰"}


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    Database.instance().configure(app.config["DATABASE"])
    app.teardown_appcontext(close_db)
    _register_routes(app)
    _register_helpers(app)
    _register_cli(app)
    return app


# --------------------------------------------------------------------------- routes
def _register_routes(app):
    auth, menu, cart = AuthController(), MenuController(), CartController()
    order, a_food, a_order = OrderController(), AdminFoodController(), AdminOrderController()
    a_tx, a_cust, a_dash = AdminTransactionController(), AdminCustomerController(), AdminDashboardController()
    GP = ["GET", "POST"]

    def rule(path, endpoint, view, methods=("GET",), guard=None):
        fn = guard(view) if guard else view
        app.add_url_rule(path, endpoint, fn, methods=list(methods))

    # public + authentication (View -> AuthController / MenuController)
    rule("/", "home", menu.browse_menu)
    rule("/item/<int:food_item_id>", "item_details", menu.view_item_details)
    rule("/register", "register", auth.register, GP)
    rule("/login", "login", auth.login, GP)
    rule("/logout", "logout", auth.logout)
    rule("/forgot-password", "forgot_password", auth.request_password_reset, GP)
    rule("/reset-password/<token>", "reset_password", auth.reset_password, GP)
    # customer
    rule("/cart", "view_cart", cart.view_cart, guard=customer_required)
    rule("/cart/add", "add_to_cart", cart.add_to_cart, ["POST"], customer_required)
    rule("/cart/update", "update_cart", cart.update_quantity, ["POST"], customer_required)
    rule("/cart/remove", "remove_from_cart", cart.remove_item, ["POST"], customer_required)
    rule("/checkout", "checkout", order.checkout, guard=customer_required)
    rule("/checkout/place", "place_order", order.place_order, ["POST"], customer_required)
    rule("/orders/confirmation/<int:order_id>", "order_confirmation", order.order_confirmation, guard=customer_required)
    rule("/orders", "my_orders", order.my_orders, guard=customer_required)
    rule("/orders/<int:order_id>", "track_order", order.track_order, guard=customer_required)
    rule("/orders/<int:order_id>/status", "order_status", order.order_status_json, guard=customer_required)
    # admin
    rule("/admin", "admin_dashboard", a_dash.dashboard, guard=admin_required)
    rule("/admin/food", "admin_food", a_food.get_catalog, guard=admin_required)
    rule("/admin/food/new", "admin_food_new", a_food.new_item, GP, admin_required)
    rule("/admin/food/<int:food_item_id>/edit", "admin_food_edit", a_food.edit_item, GP, admin_required)
    rule("/admin/food/<int:food_item_id>/availability", "admin_food_toggle", a_food.toggle_availability, ["POST"], admin_required)
    rule("/admin/food/<int:food_item_id>/delete", "admin_food_delete", a_food.delete_item, ["POST"], admin_required)
    rule("/admin/orders", "admin_orders", a_order.get_incoming_orders, guard=admin_required)
    rule("/admin/orders/<int:order_id>", "admin_order_detail", a_order.order_details, guard=admin_required)
    rule("/admin/orders/<int:order_id>/status", "admin_order_status", a_order.update_order_status, ["POST"], admin_required)
    rule("/admin/transactions", "admin_transactions", a_tx.get_transactions, guard=admin_required)
    rule("/admin/customers", "admin_customers", a_cust.get_customers, guard=admin_required)
    rule("/admin/customers/<int:customer_id>", "admin_customer_detail", a_cust.get_customer_details, guard=admin_required)


# --------------------------------------------------------------------------- helpers
def _register_helpers(app):
    def csrf_token():
        if "_csrf" not in session:
            session["_csrf"] = secrets.token_hex(16)
        return session["_csrf"]

    @app.before_request
    def protect_forms():
        if request.method == "POST" and app.config["CSRF_ENABLED"]:
            sent = request.form.get("csrf_token", "")
            if not sent or not hmac.compare_digest(sent, session.get("_csrf", "")):
                abort(400, "The form has expired. Please go back, refresh the page and try again.")

    @app.context_processor
    def inject_globals():
        count = 0
        if session.get("role") == "customer":
            count = sum(e["qty"] for e in session.get("cart", []))
        return {"csrf_token": csrf_token, "cart_count": count, "currency": app.config["CURRENCY"],
                "role": session.get("role"), "user_name": session.get("name")}

    @app.template_filter("money")
    def money(value):
        return f"{float(value):,.2f}"

    @app.template_filter("emoji")
    def emoji(category):
        return CATEGORY_EMOJI.get((category or "").lower(), "🍽️")

    @app.template_filter("status_class")
    def status_class(status):
        return {"Pending": "warning", "Preparing": "info", "Out for Delivery": "primary",
                "Delivered": "success", "Success": "success", "Failed": "danger"}.get(status, "secondary")

    @app.errorhandler(403)
    def forbidden(_e):
        return render_template("error.html", code=403, title="Access denied",
                               message="You do not have permission to open this page."), 403

    @app.errorhandler(404)
    def not_found(_e):
        return render_template("error.html", code=404, title="Page not found",
                               message="The page you are looking for does not exist."), 404

    @app.errorhandler(400)
    def bad_request(e):
        return render_template("error.html", code=400, title="Request not accepted",
                               message=getattr(e, "description", "Bad request.")), 400

    @app.errorhandler(413)
    def too_large(_e):
        return render_template("error.html", code=413, title="File too large",
                               message="The uploaded photo is larger than 2 MB."), 413


# --------------------------------------------------------------------------- CLI
def init_database(app, demo=True):
    """(Re)create the database file with the schema and sample data."""
    path = app.config["DATABASE"]
    if os.path.exists(path):
        os.remove(path)
    Database.instance().configure(path)
    Database.instance().init_schema()
    conn = Database.instance()._new_connection()
    seed(conn, demo_orders=demo)
    conn.close()


def _register_cli(app):
    @app.cli.command("init-db")
    @click.option("--no-demo", is_flag=True, help="Do not create the demo orders.")
    def init_db_command(no_demo):
        init_database(app, demo=not no_demo)
        click.echo("Database created with sample data.")


if __name__ == "__main__":
    application = create_app()
    if not os.path.exists(application.config["DATABASE"]):
        init_database(application)
        print("Database created with sample data.")
    application.run(debug=False, host="127.0.0.1", port=5000)
