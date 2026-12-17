(function () {
  "use strict";

  // ---- checkout: show the detail fields of the selected payment method ----
  var payRadios = document.querySelectorAll("input[name='payment_method']");
  if (payRadios.length) {
    var panels = {
      "Credit Card": document.getElementById("pay-card"),
      "Digital Wallet": document.getElementById("pay-wallet"),
      "COD": document.getElementById("pay-cod")
    };
    var refresh = function () {
      var chosen = document.querySelector("input[name='payment_method']:checked");
      Object.keys(panels).forEach(function (k) {
        var panel = panels[k];
        if (!panel) return;
        var on = chosen && chosen.value === k;
        panel.classList.toggle("d-none", !on);
        panel.querySelectorAll("input").forEach(function (i) { i.disabled = !on; i.required = on && i.dataset.req === "1"; });
      });
      var btn = document.getElementById("place-order-btn");
      if (btn) btn.disabled = !chosen;
    };
    payRadios.forEach(function (r) { r.addEventListener("change", refresh); });
    refresh();
  }

  // ---- admin: delete confirmation modal ----
  var modalEl = document.getElementById("deleteModal");
  if (modalEl) {
    modalEl.addEventListener("show.bs.modal", function (ev) {
      var b = ev.relatedTarget;
      modalEl.querySelector("#deleteName").textContent = b.getAttribute("data-name");
      modalEl.querySelector("form").setAttribute("action", b.getAttribute("data-action"));
    });
  }

  // ---- admin food form: show the "new category" box ----
  var catSel = document.getElementById("category");
  var newCat = document.getElementById("new-category-box");
  if (catSel && newCat) {
    var toggle = function () { newCat.classList.toggle("d-none", catSel.value !== "__new__"); };
    catSel.addEventListener("change", toggle); toggle();
  }

  // ---- customer: live order status ----
  var tracker = document.getElementById("order-tracker");
  if (tracker) {
    var url = tracker.getAttribute("data-status-url");
    var steps = tracker.querySelectorAll(".step");
    var badge = document.getElementById("status-badge");
    var toastBox = document.getElementById("status-toast");
    var last = tracker.getAttribute("data-status");
    var colors = {"Pending": "warning", "Preparing": "info", "Out for Delivery": "primary", "Delivered": "success"};
    var poll = function () {
      fetch(url, {headers: {"Accept": "application/json"}, credentials: "same-origin"})
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (d) {
          if (!d) return;
          steps.forEach(function (s, i) {
            s.classList.toggle("done", i < d.step);
            s.classList.toggle("current", i === d.step);
          });
          if (badge) { badge.textContent = d.status; badge.className = "badge fs-6 bg-" + colors[d.status]; }
          if (d.status !== last) {
            last = d.status;
            if (toastBox) {
              toastBox.textContent = "Your order status changed to: " + d.status;
              toastBox.classList.remove("d-none");
            }
          }
        }).catch(function () {});
    };
    if (tracker.getAttribute("data-status") !== "Delivered") setInterval(poll, 8000);
  }

  // ---- fade out success/info flash messages ----
  document.querySelectorAll(".alert.auto-dismiss").forEach(function (el) {
    setTimeout(function () { el.classList.add("fade"); el.classList.remove("show"); setTimeout(function () { el.remove(); }, 400); }, 6000);
  });
})();
