// Lists work like a sheet (decision 0380): pressing a heading with Shift held adds it as the next sort level.
(function () {
  var table = document.querySelector("[data-sort-table]");
  if (!table) return;
  table.addEventListener("click", function (event) {
    var link = event.target.closest("a[data-sort-by]");
    if (!link || !event.shiftKey) return;
    event.preventDefault();
    var name = link.dataset.sortBy;
    var params = new URLSearchParams(window.location.search);
    var levels = (params.get("sort") || "").split(",").filter(Boolean);
    var at = levels.findIndex(function (l) { return l.replace(/:desc$/, "") === name; });
    if (at >= 0) levels[at] = levels[at].endsWith(":desc") ? name : name + ":desc";
    else if (levels.length < 3) levels.push(name);
    params.set("sort", levels.join(","));
    ["by1", "by2", "by3", "dir1", "dir2", "dir3", "desc"].forEach(function (k) { params.delete(k); });
    window.location = window.location.pathname + "?" + params.toString();
  });
})();
