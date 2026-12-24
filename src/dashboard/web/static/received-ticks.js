// Received: a field behind a tick box is greyed out until its box is ticked, so what is not ticked is never sent.
(function () {
  var boxes = document.querySelectorAll("input[data-tick]");
  boxes.forEach(function (box) {
    var fields = box.dataset.tick.split(" ").map(function (id) { return document.getElementById(id); });
    function sync() { fields.forEach(function (f) { if (f) f.disabled = !box.checked; }); }
    box.addEventListener("change", sync);
    sync();
  });
})();
