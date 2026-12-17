from flask import abort, flash, redirect, render_template, request, url_for

from models import Orders, Transaction
from models.orders import STATUSES
from services.notification_service import NotificationService
from .base import current_user_id


class AdminOrderController:
    # ---------- UC-06 ----------
    def get_incoming_orders(self):
        status = request.args.get("status") or None
        if status not in STATUSES:
            status = None
        return render_template("admin/orders.html", orders=Orders.find_incoming(status),
                               selected=status, statuses=STATUSES)

    def order_details(self, order_id):
        order = Orders.get(order_id) or abort(404)
        items, txs = order.get_details()
        return render_template("admin/order_detail.html", order=order, items=items, txs=txs, statuses=STATUSES)

    def update_order_status(self, order_id):
        order = Orders.get(order_id) or abort(404)
        status = request.form.get("status", "")
        if status not in STATUSES:
            flash("Please select a valid status.", "danger")
            return redirect(url_for("admin_order_detail", order_id=order_id))
        if status != "Pending" and not order.can_be_processed:
            flash("This order cannot be processed: its online payment was not completed.", "danger")
            return redirect(url_for("admin_order_detail", order_id=order_id))

        order.update_status(status, current_user_id())                     # saves status + Admin (FR-12.4)
        if status == "Delivered" and order.is_cod and request.form.get("cash_collected") == "on":
            if Transaction.record_cash_collected(order.id):                # FR-12.5
                flash("Cash collected - the payment is now marked as Success.", "success")
        NotificationService().notify_customer(order, status)               # FR-09.3
        flash(f"Order #{order.id} is now “{status}”. The customer has been notified.", "success")
        return redirect(url_for("admin_order_detail", order_id=order_id))
