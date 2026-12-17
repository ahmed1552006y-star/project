import os
import uuid

from flask import abort, current_app, flash, redirect, render_template, request, session, url_for
from werkzeug.utils import secure_filename

from models import FoodItem
from .base import current_user_id


class AdminFoodController:
    def _save_photo(self, details):
        """Photo: an uploaded file wins over a pasted URL. Returns an error message or None."""
        file = request.files.get("photo")
        if file and file.filename:
            ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
            if ext not in current_app.config["ALLOWED_IMAGE_EXTENSIONS"]:
                return "Photo must be a PNG, JPG, GIF or WEBP image."
            name = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
            os.makedirs(current_app.config["UPLOAD_FOLDER"], exist_ok=True)
            file.save(os.path.join(current_app.config["UPLOAD_FOLDER"], name))
            details["image_url"] = url_for("static", filename=f"uploads/{name}")
        return None

    def _details_from_form(self):
        d = {k: request.form.get(k, "") for k in ("name", "category", "price", "description", "ingredients", "image_url")}
        if d["category"] == "__new__":
            d["category"] = request.form.get("new_category", "")
        d["is_available"] = request.form.get("is_available") == "on"
        return d

    # ---------- UC-05 ----------
    def get_catalog(self):
        return render_template("admin/food_list.html", items=FoodItem.find_all())

    def new_item(self):
        if request.method == "GET":
            return render_template("admin/food_form.html", item=None, form={"is_available": True},
                                   errors={}, categories=FoodItem.categories(False))
        return self._save(None)

    def edit_item(self, food_item_id):
        item = FoodItem.get_details(food_item_id) or abort(404)
        if request.method == "GET":
            form = {"name": item.name, "category": item.category, "price": f"{item.price:.2f}",
                    "description": item.description, "ingredients": item.ingredients,
                    "image_url": item.image_url, "is_available": item.is_available}
            return render_template("admin/food_form.html", item=item, form=form, errors={},
                                   categories=FoodItem.categories(False))
        return self._save(item)

    def _save(self, item):
        details = self._details_from_form()
        errors = FoodItem.validate(details)
        photo_error = self._save_photo(details)
        if photo_error:
            errors["photo"] = photo_error
        if errors:
            flash("Please correct the highlighted fields.", "danger")
            return render_template("admin/food_form.html", item=item, form=details, errors=errors,
                                   categories=FoodItem.categories(False)), 400
        if item is None:
            created = FoodItem.create(details, current_user_id())
            flash(f"“{created.name}” was added to the menu.", "success")
        else:
            item.update_details(details, current_user_id())
            flash(f"“{details['name'].strip()}” was updated.", "success")
        return redirect(url_for("admin_food"))

    def toggle_availability(self, food_item_id):
        item = FoodItem.get_details(food_item_id) or abort(404)
        item.set_availability(not item.is_available, current_user_id())
        state = "enabled and visible to customers" if item.is_available else "disabled and hidden from customers"
        flash(f"“{item.name}” is now {state}.", "success")
        return redirect(url_for("admin_food"))

    def delete_item(self, food_item_id):
        item = FoodItem.get_details(food_item_id) or abort(404)
        if request.form.get("confirm") != "yes":              # deletion must be confirmed (FR-10.4)
            flash("Deletion was cancelled.", "info")
            return redirect(url_for("admin_food"))
        if item.delete():
            flash(f"“{item.name}” was deleted.", "success")
        else:
            flash(f"“{item.name}” appears in past orders and cannot be deleted. Disable it instead.", "warning")
        return redirect(url_for("admin_food"))
