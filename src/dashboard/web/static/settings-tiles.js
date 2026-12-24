// Settings overview (decision 0389): filter the tiles as you type, and send an old Settings#anchor to the page that holds it.
(function () {
  var hash = location.hash.slice(1);
  if (hash && !document.getElementById(hash)) { location.replace("/settings/home#" + hash); return; }
  var form = document.querySelector("[data-settings-search]");
  if (!form) return;
  var box = form.querySelector("input[name=q]");
  var none = document.getElementById("settings-none");
  function filter() {
    var words = box.value.toLowerCase().split(/\s+/).filter(Boolean), any = false;
    document.querySelectorAll("[data-group]").forEach(function (group) {
      var shown = 0;
      group.querySelectorAll("[data-tile]").forEach(function (tile) {
        var ok = words.every(function (w) { return tile.getAttribute("data-words").indexOf(w) !== -1; });
        tile.hidden = !ok;
        if (ok) shown++;
      });
      group.hidden = shown === 0;
      if (shown) any = true;
    });
    if (none) { none.textContent = "Nothing matches that. Clear the search to see every setting."; none.hidden = any; }
  }
  box.addEventListener("input", filter);
  form.addEventListener("submit", function (event) { event.preventDefault(); filter(); });
  filter();
})();
