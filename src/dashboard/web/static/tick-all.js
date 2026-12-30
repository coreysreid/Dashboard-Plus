(function () {
  var button = document.querySelector("[data-tick-all]");
  if (!button) { return; }
  button.hidden = false;
  button.addEventListener("click", function () {
    button.form.querySelectorAll("input[type=checkbox]").forEach(function (box) { box.checked = true; });
  });
})();
