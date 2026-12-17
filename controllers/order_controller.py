from flask import abort, flash, jsonify, redirect, render_template, request, session, url_for

from models import Cart, Customer, Orders, Transaction
from models.orders import STATUSES
from models.transaction import METHODS
from services.payment_gateway_service import PaymentGatewayService
from .base import current_user_id


class OrderController:
    # ---------- helpers ----------
    def _pending_order(self):
        """Order created by an earlier (failed) payment attempt of this checkout, if still valid."""
        order_id = session.get("pending_order_id")
        if not order_id:
            return None
        order = Orders.get(order_id)
        if (order is None or order.customer_id != current_user_id()
                or order.status != "Pending" or order.payment_status in ("Success", "Pending")):
            session.pop("pending_order_id", None)
            return None
        return order

    def _own_order_or_404(self, order_id):
        order = Orders.get(order_id)
        if order is None or order.customer_id != current_user_id():
            abort(404)
        return order

    # ---------- UC-04: checkout ----------
    def checkout(self):
        customer = Customer.find_by_id(current_user_id())
        pending = self._pending_order()
        if pending:                                       # retry after a failed payment
            items, txs = pending.get_details()
            return render_template("checkout.html", cart=None, order=pending, order_items=items,
                                   total=pending.total, address=pending.delivery_address,
                                   methods=METHODS, selected="", retry=True)
        cart = Cart.from_session(session)
        if cart.is_empty():
            flash("Your cart is empty. Add some food first.", "warning")
            return redirect(url_for("view_cart"))
        return render_template("checkout.html", cart=cart, order=None, order_items=None,
                               total=cart.total, address=customer.address, methods=METHODS,
                               selected="", retry=False)

    def place_order(self):
        method = request.form.get("payment_method", "")
        details = request.form
        address = (request.form.get("delivery_address") or "").strip()
        order = self._pending_order()

        # 1) validate input before anything is saved
        if method not in METHODS:
            flash("Please select a payment method.", "danger")
            return redirect(url_for("checkout"))
        if order is None:
            cart = Cart.from_session(session)
            if cart.is_empty():
                flash("Your cart is empty.", "warning")
                return redirect(url_for("view_cart"))
            if len(address) < 5:
                flash("Please enter a delivery address.", "danger")
                return redirect(url_for("checkout"))
        error = PaymentGatewayService.validate_details(method, details)
        if error:
            flash(error, "danger")
            return redirect(url_for("checkout"))

        # 2) save the order with status 'Pending' (only on the first attempt)
        if order is None:
            order = Orders.create(current_user_id(), address, cart)
            session["pending_order_id"] = order.id

        # 3) payment: one transaction record for every attempt
        transaction, message = Transaction.process_payment(order, method, details)
        if transaction.status == "Failed":
            flash(f"Payment failed: {message} Please try again or choose another payment method.", "danger")
            return redirect(url_for("checkout"))

        # 4) confirmed: clear the cart, show the confirmation
        Cart().save(session)
        session.pop("pending_order_id", None)
        return redirect(url_for("order_confirmation", order_id=order.id))

    def order_confirmation(self, order_id):
        order = self._own_order_or_404(order_id)
        items, txs = order.get_details()
        return render_template("confirmation.html", order=order, items=items, txs=txs)

    # ---------- UC-08: track order ----------
    def my_orders(self):
        return render_template("my_orders.html", orders=Orders.find_by_customer(current_user_id()))

    def track_order(self, order_id):
        order = self._own_order_or_404(order_id)
        items, txs = order.get_details()
        return render_template("order_details.html", order=order, items=items, txs=txs,
                               statuses=STATUSES)

    def order_status_json(self, order_id):
        order = self._own_order_or_404(order_id)
        return jsonify(status=order.status, step=STATUSES.index(order.status))
