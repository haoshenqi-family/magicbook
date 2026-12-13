(function () {
  "use strict";

  var element = document.getElementById("q");
  var results = document.getElementById("results");
  var dataElement = document.getElementById("search-index");
  if (!element || !results || !dataElement) return;

  var items = JSON.parse(dataElement.textContent);
  var normalizedItems = items.map(function (item) {
    return {
      item: item,
      haystack: (item.title + " " + item.series + " " + item.date).toLowerCase()
    };
  });

  function render(matches) {
    if (!matches.length) {
      results.innerHTML = '<article class="card"><h2>没有匹配的课程</h2></article>';
      return;
    }
    results.innerHTML = matches.map(function (item) {
      return '<article class="card"><div><span class="series">' + item.series +
        '</span><h2><a href="' + item.url + '">' + item.title + '</a></h2></div><time>' +
        item.date + '</time></article>';
    }).join("");
  }

  element.addEventListener("input", function () {
    var query = element.value.trim().toLowerCase();
    if (!query) {
      results.innerHTML = "";
      return;
    }
    render(normalizedItems.filter(function (entry) {
      return entry.haystack.indexOf(query) !== -1;
    }).slice(0, 40).map(function (entry) { return entry.item; }));
  });
  var initialQuery = new URLSearchParams(window.location.search).get("q");
  if (initialQuery) {
    element.value = initialQuery;
    element.dispatchEvent(new Event("input"));
  }
}());
