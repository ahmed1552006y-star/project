from flask import abort, render_template, request

from models import FoodItem


class MenuController:
    # ---------- UC-03: browse by category ----------
    def browse_menu(self):
        category = request.args.get("category") or None
        categories = FoodItem.categories(available_only=True)
        if category and category not in categories:
            category = None
        items = FoodItem.find_available_by_category(category)
        grouped = {}
        for item in items:
            grouped.setdefault(item.category, []).append(item)
        return render_template("menu.html", categories=categories, selected=category, grouped=grouped)

    def view_item_details(self, food_item_id):
        item = FoodItem.get_details(food_item_id)
        if item is None or not item.is_available:
            abort(404)
        return render_template("item_details.html", item=item)
