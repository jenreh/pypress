/*
 * ⌘K / Ctrl+K search over page titles and headings from the page index
 * (body data-pp-index): JSON when served, a script setting
 * window.pypressIndex in an exported site, so search works from disk too.
 */
(function () {
  "use strict";

  var MAX_RESULTS = 12;
  var dialog = document.getElementById("pp-search");
  var input = document.getElementById("localsearch-input");
  var list = document.getElementById("localsearch-list");
  var SCOPE = "data-v-vp-local-search-box";
  var entries = null;
  var results = [];
  var selected = 0;
  var opener = null;

  function loadScript(src) {
    return new Promise(function (resolve, reject) {
      if (window.pypressIndex) return resolve(window.pypressIndex);
      var script = document.createElement("script");
      script.src = src;
      script.onload = function () { resolve(window.pypressIndex); };
      script.onerror = reject;
      document.head.appendChild(script);
    });
  }

  function loadIndex() {
    var src = document.body.dataset.ppIndex || "/_pypress/index.json";
    if (/\.js$/.test(src)) return loadScript(src);
    return fetch(src, { cache: "no-store" }).then(function (response) { return response.json(); });
  }

  function load() {
    if (entries) return Promise.resolve(entries);
    var prefix = document.body.dataset.ppPrefix || "";
    return loadIndex()
      .then(function (index) {
        entries = [];
        index.pages.forEach(function (page) {
          var trail = page.section ? [page.section] : [];
          var url = prefix + page.url;
          entries.push({ title: page.title, url: url, trail: trail.join(" › "), boost: 2 });
          page.headings.forEach(function (heading) {
            entries.push({
              title: heading.text,
              url: url + "#" + heading.id,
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

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    node.setAttribute(SCOPE, "");
    return node;
  }

  function titleSpan(text, query, main) {
    var span = el("span", main ? "title main" : "title");
    var label = el("span", "text");
    label.appendChild(highlightTerms(text, query));
    span.appendChild(label);
    if (!main) span.appendChild(el("span", "vpi-chevron-right local-search-icon"));
    return span;
  }

  function renderResults() {
    list.replaceChildren();
    var query = input.value.trim();
    if (!query) return;
    if (!results.length) {
      var empty = el("li", "no-results", "No results for ");
      empty.appendChild(el("strong", "", "“" + query + "”"));
      list.appendChild(empty);
      return;
    }
    results.forEach(function (entry, index) {
      var item = el("li");
      item.id = "localsearch-item-" + index;
      item.setAttribute("role", "option");
      item.setAttribute("aria-selected", String(index === selected));
      var link = el("a", index === selected ? "result selected" : "result");
      link.href = entry.url;
      var titles = el("div", "titles");
      titles.appendChild(el("span", "title-icon", "#"));
      if (entry.trail) {
        entry.trail.split(" › ").forEach(function (part) { titles.appendChild(titleSpan(part, query, false)); });
      }
      titles.appendChild(titleSpan(entry.title, query, true));
      var wrapper = el("div");
      wrapper.appendChild(titles);
      link.appendChild(wrapper);
      link.addEventListener("mousemove", function () { select(index); });
      link.addEventListener("click", close);
      item.appendChild(link);
      list.appendChild(item);
    });
  }

  function select(index) {
    if (!results.length) return;
    selected = (index + results.length) % results.length;
    list.querySelectorAll("li[role=option]").forEach(function (item, i) {
      item.setAttribute("aria-selected", String(i === selected));
      item.firstChild.classList.toggle("selected", i === selected);
    });
    var active = document.getElementById("localsearch-item-" + selected);
    input.setAttribute("aria-activedescendant", active.id);
    active.scrollIntoView({ block: "nearest" });
  }

  function update() {
    load().then(function () {
      results = search(input.value);
      selected = 0;
      renderResults();
      if (results.length) input.setAttribute("aria-activedescendant", "localsearch-item-0");
      else input.removeAttribute("aria-activedescendant");
    });
  }

  function open() {
    if (!dialog.hidden) return;
    opener = document.activeElement;
    dialog.hidden = false;
    document.documentElement.style.overflow = "hidden";
    input.select();
    input.focus();
    update();
  }

  function close() {
    if (dialog.hidden) return;
    dialog.hidden = true;
    document.documentElement.style.overflow = "";
    if (opener && opener.focus) opener.focus();
  }

  function trapFocus(event) {
    var focusable = Array.prototype.slice.call(dialog.querySelectorAll("input, button, a[href]"));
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
  dialog.querySelectorAll("[data-pp-search-close]").forEach(function (control) {
    control.addEventListener("click", close);
  });
  dialog.querySelector("form").addEventListener("submit", function (event) { event.preventDefault(); });
  dialog.querySelector("form").addEventListener("reset", function () {
    setTimeout(function () { update(); input.focus(); });
  });
  input.addEventListener("input", update);
})();
