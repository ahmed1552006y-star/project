from flask import flash, redirect, render_template, request, session, url_for

from models import Cart, FoodItem
from .base import safe_next


def _quantity(value, maximum):
    try:
        q = int(value)
    except (TypeError, ValueError):
        return None
    return q if 1 <= q <= maximum else None


class CartController:
    def _touch(self):
        # any cart change cancels an unpaid order from an earlier payment attempt
        session.pop("pending_order_id", None)

    # ---------- UC-03: add to cart ----------
    def add_to_cart(self):
        cart = Cart.from_session(session)
        maximum = Cart.max_quantity()
        quantity = _quantity(request.form.get("quantity", "1"), maximum)
        back = safe_next(request.form.get("next"), url_for("home"))
        item = FoodItem.get_details(request.form.get("food_item_id", type=int))
        if item is None or not item.is_available:
            flash("Sorry, this item is not available.", "danger")
            return redirect(back)
        if quantity is None:
            flash(f"Quantity must be a whole number between 1 and {maximum}.", "danger")
            return redirect(back)
        cart.add_item(item, quantity)
        cart.save(session)
        self._touch()
        flash(f"{quantity} × {item.name} added to your cart. Cart total: "
              f"{cart.total:.2f} {self._cur()}", "success")
        return redirect(back)

    @staticmethod
    def _cur():
        from flask import current_app
        return current_app.config["CURRENCY"]

    # ---------- UC-07: manage cart ----------
    def view_cart(self):
        return render_template("cart.html", cart=Cart.from_session(session))

    def update_quantity(self):
        cart = Cart.from_session(session)
        quantity = _quantity(request.form.get("quantity"), Cart.max_quantity())
        if quantity is None:
            flash(f"Quantity must be a whole number between 1 and {Cart.max_quantity()}.", "danger")
        elif cart.update_quantity(request.form.get("food_item_id", type=int), quantity):
            cart.save(session)
            self._touch()
            flash("Cart updated.", "success")
        return redirect(url_for("view_cart"))

    def remove_item(self):
        cart = Cart.from_session(session)
        if cart.remove_item(request.form.get("food_item_id", type=int)):
            cart.save(session)
            self._touch()
            flash("Item removed from your cart.", "info")
        return redirect(url_for("view_cart"))
