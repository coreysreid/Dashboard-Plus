// Set up my home with many places (decision 0207): a place's Change link opens its rename, move and delete form
// right under it, read from the place's own page; pressed again, it closes. Without scripts the link opens that page.
(function () {
  document.addEventListener("click", function (event) {
    var link = event.target.closest ? event.target.closest("a[data-place-form]") : null;
    if (!link || event.button || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    var open = document.getElementById(link.dataset.placeForm);
    if (open) {
      open.remove();
      link.setAttribute("aria-expanded", "false");
      return;
    }
    fetch(link.href, { credentials: "same-origin" })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.text(); })
      .then(function (html) {
        var part = new DOMParser().parseFromString(html, "text/html").getElementById("place-change");
        if (!part) throw new Error("no form");
        part.id = link.dataset.placeForm;
        link.parentNode.appendChild(part);
        link.setAttribute("aria-expanded", "true");
        var name = part.querySelector("input[type=text]");
        if (name) name.focus();
      })
      .catch(function () { window.location.href = link.href; });
  });
})();
