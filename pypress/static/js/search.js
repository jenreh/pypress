/*
 * ⌘K / Ctrl+K search over page titles and headings from /_pypress/index.json.
 */
(function () {
  "use strict";

  var MAX_RESULTS = 12;
  var dialog = document.getElementById("pp-search");
  var input = document.getElementById("pp-search-input");
  var list = document.getElementById("pp-search-results");
  var isMac = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent);
  var entries = null;
  var results = [];
  var selected = 0;
  var opener = null;

  function load() {
    if (entries) return Promise.resolve(entries);
    return fetch("/_pypress/index.json", { cache: "no-store" })
      .then(function (response) { return response.json(); })
      .then(function (index) {
        entries = [];
        index.pages.forEach(function (page) {
          var trail = page.section ? [page.section] : [];
          entries.push({ title: page.title, url: page.url, trail: trail.join(" › "), boost: 2 });
          page.headings.forEach(function (heading) {
            entries.push({
              title: heading.text,
              url: page.url + "#" + heading.id,
              trail: trail.concat(page.title).join(" › "),
              boost: heading.level === 2 ? 1 : 0.5,
            });
          });
        });
        return entries;
      });
  }

  function scoreText(text, term) {
    var lower = text.toLowerCase();
    if (lower === term) return 12;
    if (lower.indexOf(term) === 0) return 8;
    if (new RegExp("(^|[\\s\\-_/.(])" + term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).test(lower)) return 5;
    if (lower.indexOf(term) !== -1) return 2;
    return 0;
  }

  // Every term must match the title or the trail, and at least one the title.
  function score(entry, terms) {
    var total = 0;
    var titleHit = false;
    for (var i = 0; i < terms.length; i += 1) {
      var inTitle = scoreText(entry.title, terms[i]);
      var inTrail = scoreText(entry.trail, terms[i]) * 0.4;
      if (inTitle === 0 && inTrail === 0) return 0;
      titleHit = titleHit || inTitle > 0;
      total += Math.max(inTitle, inTrail);
    }
    return titleHit ? total + entry.boost : 0;
  }

  function search(query) {
    var terms = query.toLowerCase().split(/\s+/).filter(Boolean);
    if (!terms.length) return [];
    return entries
      .map(function (entry) { return { entry: entry, score: score(entry, terms) }; })
      .filter(function (hit) { return hit.score > 0; })
      .sort(function (a, b) { return b.score - a.score || a.entry.title.length - b.entry.title.length; })
      .slice(0, MAX_RESULTS)
      .map(function (hit) { return hit.entry; });
  }

  function highlightTerms(text, query) {
    var fragment = document.createDocumentFragment();
    var terms = query.toLowerCase().split(/\s+/).filter(Boolean);
    var lower = text.toLowerCase();
    var position = 0;
    while (position < text.length) {
      var next = -1;
      var length = 0;
      terms.forEach(function (term) {
        var at = lower.indexOf(term, position);
        if (at !== -1 && (next === -1 || at < next)) { next = at; length = term.length; }
      });
      if (next === -1) break;
      fragment.append(text.slice(position, next));
      var mark = document.createElement("mark");
      mark.textContent = text.slice(next, next + length);
      fragment.append(mark);
      position = next + length;
    }
    fragment.append(text.slice(position));
    return fragment;
  }

  function renderResults() {
    list.replaceChildren();
    var query = input.value.trim();
    if (!query) return;
    if (!results.length) {
      var empty = document.createElement("li");
      empty.className = "pp-result-empty";
      empty.textContent = "No results for “" + query + "”";
      list.appendChild(empty);
      return;
    }
    results.forEach(function (entry, index) {
      var item = document.createElement("li");
      var link = document.createElement("a");
      link.href = entry.url;
      link.id = "pp-result-" + index;
      link.setAttribute("role", "option");
      link.setAttribute("aria-selected", String(index === selected));
      var title = document.createElement("span");
      title.className = "pp-result-title";
      title.appendChild(highlightTerms(entry.title, query));
      link.appendChild(title);
      if (entry.trail) {
        var trail = document.createElement("span");
        trail.className = "pp-result-trail";
        trail.textContent = entry.trail;
        link.appendChild(trail);
      }
      link.addEventListener("mousemove", function () { select(index); });
      link.addEventListener("click", close);
      item.appendChild(link);
      list.appendChild(item);
    });
  }

  function select(index) {
    if (!results.length) return;
    selected = (index + results.length) % results.length;
    list.querySelectorAll("a").forEach(function (link, i) {
      link.setAttribute("aria-selected", String(i === selected));
    });
    var active = document.getElementById("pp-result-" + selected);
    input.setAttribute("aria-activedescendant", active.id);
    active.scrollIntoView({ block: "nearest" });
  }

  function update() {
    load().then(function () {
      results = search(input.value);
      selected = 0;
      renderResults();
      if (results.length) input.setAttribute("aria-activedescendant", "pp-result-0");
      else input.removeAttribute("aria-activedescendant");
    });
  }

  function open() {
    if (!dialog.hidden) return;
    opener = document.activeElement;
    dialog.hidden = false;
    document.body.style.overflow = "hidden";
    input.select();
    input.focus();
    update();
  }

  function close() {
    if (dialog.hidden) return;
    dialog.hidden = true;
    document.body.style.overflow = "";
    if (opener && opener.focus) opener.focus();
  }

  function trapFocus(event) {
    var focusable = Array.prototype.slice.call(dialog.querySelectorAll("input, a[href]"));
    if (!focusable.length) return;
    var first = focusable[0];
    var last = focusable[focusable.length - 1];
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  }

  function onDialogKey(event) {
    if (event.key === "Escape") {
      event.preventDefault();
      close();
    } else if (event.key === "ArrowDown") {
      event.preventDefault();
      select(selected + 1);
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      select(selected - 1);
    } else if (event.key === "Enter" && document.activeElement === input && results.length) {
      event.preventDefault();
      close();
      location.href = results[selected].url;
    } else if (event.key === "Tab") {
      trapFocus(event);
    }
  }

  document.querySelectorAll("[data-pp-shortcut]").forEach(function (kbd) {
    kbd.textContent = isMac ? "⌘ K" : "Ctrl K";
  });
  document.querySelectorAll("[data-pp-search-open]").forEach(function (button) {
    button.addEventListener("click", open);
  });
  document.addEventListener("keydown", function (event) {
    if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
      event.preventDefault();
      if (dialog.hidden) open();
      else close();
    } else if (event.key === "/" && dialog.hidden && !/^(INPUT|TEXTAREA)$/.test(document.activeElement.tagName)) {
      event.preventDefault();
      open();
    }
  });
  dialog.addEventListener("keydown", onDialogKey);
  dialog.addEventListener("click", function (event) {
    if (event.target === dialog) close();
  });
  input.addEventListener("input", update);
})();
