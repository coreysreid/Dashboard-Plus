// Private details are never in the page; "Show" asks for just the one wanted, by a POST with this page's session
// token (decisions 0059 and 0123). Without this script the same button submits the form and opens a small page.
document.addEventListener("click", function (event) {
  var button = event.target.closest("[data-reveal], [data-reveal-field]");
  if (!button || !window.fetch || !window.FormData) return;
  event.preventDefault();
  var data = new FormData(document.getElementById("reveal-form"));
  data.set("column", button.value);
  fetch(button.getAttribute("formaction"), {method: "POST", body: data, credentials: "same-origin",
    headers: {"Accept": "application/json"}}).then(function (r) { return r.ok ? r.json() : null; }).then(function (found) {
    if (!found) return;
    if (button.hasAttribute("data-reveal")) {
      var span = document.createElement("span"); span.textContent = found.text; span.tabIndex = -1;
      button.replaceWith(span); span.focus();
      return;
    }
    var id = button.dataset.field, field = document.getElementById(id);
    if (field.type === "checkbox") field.checked = String(found.value) === "1"; else field.value = found.value;
    field.hidden = false;
    var box = document.getElementById(id + "-box"); if (box) box.hidden = false;
    var keep = document.getElementById(id + "-keep"); if (keep) keep.remove();
    document.getElementById(id + "-closed").remove();
    field.focus();
  });
});
// A folded panel (decision 0131) is opened while printing so the paper has every part, then folded again.
var folded = [];
window.addEventListener("beforeprint", function () {
  folded = Array.prototype.filter.call(document.querySelectorAll("details[data-print-open]"), function (d) { return !d.open; });
  folded.forEach(function (d) { d.open = true; });
});
window.addEventListener("afterprint", function () { folded.forEach(function (d) { d.open = false; }); folded = []; });

// A dot or bar leads to its row in the table; a folded table (decision 0379) opens for it.
function openAround() {
  var row = location.hash.length > 1 && document.getElementById(decodeURIComponent(location.hash.slice(1)));
  var fold = row && row.closest("details.numbers-fold, details.bars-table");
  if (fold && !fold.open) { fold.open = true; row.scrollIntoView(); }
}
window.addEventListener("hashchange", openAround);
openAround();

// One press shows every private cell of that list, each still fetched on its own (decision 0059).
document.addEventListener("click", function (event) {
  var all = event.target.closest("[data-reveal-all]");
  if (!all) return;
  document.getElementById(all.dataset.revealAll).querySelectorAll("[data-reveal]").forEach(function (b) { b.click(); });
  all.remove();
});
// The Menu button on a narrow screen (decision 0374) opens and closes the menu that sits on the left of a wide one;
// Escape closes it and puts the keyboard back on the button. Without this script the menu is simply shown.
(function () {
  var button = document.querySelector(".menu-button");
  if (!button) return;
  function show(open) { document.body.classList.toggle("menu-open", open); button.setAttribute("aria-expanded", String(open)); }
  button.addEventListener("click", function () { show(button.getAttribute("aria-expanded") !== "true"); });
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && button.getAttribute("aria-expanded") === "true") { show(false); button.focus(); }
  });
})();
// Print buttons (data-print), confirmation questions on forms (data-confirm) and send-once forms (data-once).
document.addEventListener("click", function (event) {
  if (event.target.closest && event.target.closest("[data-print]")) window.print();
});
document.addEventListener("submit", function (event) {
  var form = event.target;
  if (form.dataset && form.dataset.confirm && !window.confirm(form.dataset.confirm)) { event.preventDefault(); return; }
  // Send once: a second click while the first is on its way does nothing (the server also refuses a repeat).
  if (form.dataset && "once" in form.dataset) {
    if (form.dataset.sent) { event.preventDefault(); return; }
    form.dataset.sent = "1";
  }
});

// After "Not a done day" or its Undo, the notice (with Undo next to it) takes focus, so a keyboard or screen reader
// user lands beside the Undo button instead of at the top of the page (decision 0144).
(function () { var notice = document.querySelector("[data-focus-here]"); if (notice) notice.focus(); })();

// After any form is sent (decision 0204), the page's message (Saved, Undone, or what went wrong) takes the keyboard,
// so a keyboard or screen reader user hears what happened and carries on from there, not from the top of the page.
// A page that puts the keyboard somewhere itself (a field to type in next, the list of errors) keeps its choice.
document.addEventListener("submit", function (event) {
  if (event.defaultPrevented) return;
  try { sessionStorage.setItem("dashboard-sent", String(Date.now())); } catch (e) { /* storage off: nothing moves */ }
});
(function () {
  var sent = null;
  try { sent = sessionStorage.getItem("dashboard-sent"); sessionStorage.removeItem("dashboard-sent"); } catch (e) { return; }
  if (!sent || Date.now() - Number(sent) > 30000) return;
  if ((document.activeElement && document.activeElement !== document.body) || document.querySelector("[autofocus]")) return;
  var place = location.hash.length > 1 && document.getElementById(decodeURIComponent(location.hash.slice(1)));
  if (place) {  // sent back to the part just changed (a room on Set up my home): the keyboard goes there too
    if (!place.hasAttribute("tabindex")) place.setAttribute("tabindex", "-1");
    place.focus();
    return;
  }
  var main = document.querySelector("main");
  if (!main) return;
  var message = Array.prototype.find.call(main.querySelectorAll(".notice, .problem, [role=alert], [role=status]"), function (el) {
    return el.textContent.trim() && el.getClientRects().length && !el.closest("td, th, [role=note]");
  });
  if (!message) return;
  if (!message.hasAttribute("tabindex")) message.setAttribute("tabindex", "-1");
  message.focus();
})();
