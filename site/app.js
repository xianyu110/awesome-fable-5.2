
(function () {
  function bindSearch(input, grid) {
    if (!input || !grid) return;
    var empty = document.getElementById("empty");
    var cards = Array.prototype.slice.call(grid.querySelectorAll(".card"));
    input.addEventListener("input", function () {
      var q = (input.value || "").trim().toLowerCase();
      var shown = 0;
      cards.forEach(function (card) {
        var hay = card.getAttribute("data-q") || "";
        var ok = !q || hay.indexOf(q) !== -1;
        card.classList.toggle("is-hidden", !ok);
        if (ok) shown += 1;
      });
      if (empty) empty.hidden = shown !== 0;
    });
  }
  var inputs = document.querySelectorAll("input.search");
  inputs.forEach(function (input) {
    var section = input.closest("section") || document;
    var grid = document.getElementById("all-grid") || section.parentElement.querySelector(".grid");
    // Prefer the all-grid when present on homepage / category
    grid = document.getElementById("all-grid") || grid;
    bindSearch(input, grid);
  });
})();
