/*
 * pypress client: renders the embedded Markdown, builds the TOC, wires the
 * theme toggle, the mobile drawer and live reload.
 */
(function () {
  "use strict";

  var CALLOUTS = ["tip", "info", "warning", "danger"];
  var FRONTMATTER = /^﻿?---[ \t]*\r?\n(?:[\s\S]*?\r?\n)?(?:---|\.\.\.)[ \t]*(?:\r?\n|$)/;
  var SCHEME = /^[a-z][a-z0-9+.-]*:/i;
  var COPY_ICON =
    '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="8" y="8" width="12" height="12" rx="2"/>' +
    '<path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/></svg>';

  var body = document.body;
  var pageDir = body.dataset.pageDir || "";
  var pagePath = body.dataset.pagePath || "";

  // ── Markdown source ────────────────────────────────────────────────────
  // Reverses server.embed_source().
  function unembed(text) {
    return text.replace(/<\\\/(script)/gi, "</$1").replace(/<\\!--/g, "<!--");
  }

  function stripFrontmatter(text) {
    return text.replace(FRONTMATTER, "");
  }

  // ── Links ──────────────────────────────────────────────────────────────
  function pageUrl(path) {
    var stem = path.replace(/\.md$/, "");
    if (stem === "index") return "/";
    if (/\/index$/.test(stem)) return "/" + stem.slice(0, -"index".length);
    return "/" + stem;
  }

  function resolveHref(href) {
    if (!href || href.charAt(0) === "#" || SCHEME.test(href) || href.indexOf("//") === 0) {
      return href;
    }
    var base = "http://pypress.invalid/" + (pageDir ? pageDir + "/" : "");
    var url;
    try {
      url = new URL(href, base);
    } catch (error) {
      return href;
    }
    if (!/\.md$/.test(url.pathname)) return url.pathname + url.search + url.hash;
    var path;
    try {
      path = decodeURI(url.pathname);
    } catch (error) {
      return href;
    }
    return encodeURI(pageUrl(path.slice(1))) + url.search + url.hash;
  }

  // ── Renderer ───────────────────────────────────────────────────────────
  function escapeHtml(text) {
    return text
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function highlight(code, lang) {
    if (window.hljs && lang && lang !== "mermaid" && window.hljs.getLanguage(lang)) {
      try {
        return window.hljs.highlight(code, { language: lang, ignoreIllegals: true }).value;
      } catch (error) {
        console.warn("pypress: highlighting failed", error);
      }
    }
    return escapeHtml(code);
  }

  function renderFence(tokens, idx) {
    var token = tokens[idx];
    var lang = token.info.trim().split(/[\s{]/)[0].toLowerCase();
    var code = token.content.replace(/\n$/, "");
    var lines = code.split("\n").length;
    var numbers = [];
    for (var i = 1; i <= lines; i += 1) numbers.push(i);
    var langClass = lang ? ' class="hljs language-' + escapeHtml(lang) + '"' : ' class="hljs"';
    return (
      '<div class="pp-code">' +
      '<div class="pp-code-head"><span class="pp-code-lang">' + escapeHtml(lang || "text") + "</span>" +
      '<button class="pp-copy" type="button" aria-label="Copy code">' + COPY_ICON +
      "<span>Copy</span></button></div>" +
      '<div class="pp-code-body"><div class="pp-gutter" aria-hidden="true">' + numbers.join("\n") +
      "</div><pre><code" + langClass + ">" + highlight(code, lang) + "</code></pre></div></div>\n"
    );
  }

  function addCallout(md, name) {
    var label = name.toUpperCase();
    md.use(window.markdownitContainer, name, {
      render: function (tokens, idx) {
        if (tokens[idx].nesting !== 1) return "</div>\n";
        var title = tokens[idx].info.trim().slice(name.length).trim();
        var heading = title
          ? '<p class="pp-callout-title is-custom">' + md.renderInline(title) + "</p>"
          : '<p class="pp-callout-title">' + label + "</p>";
        return '<div class="pp-callout pp-callout-' + name + '">' + heading + "\n";
      },
    });
  }

  function addDetails(md) {
    md.use(window.markdownitContainer, "details", {
      render: function (tokens, idx) {
        if (tokens[idx].nesting !== 1) return "</details>\n";
        var title = tokens[idx].info.trim().slice("details".length).trim() || "Details";
        return (
          '<details class="pp-callout pp-callout-details"><summary>' +
          md.renderInline(title) + "</summary>\n"
        );
      },
    });
  }

  function headingIds(state) {
    var used = new Set();
    state.tokens.forEach(function (token, idx) {
      if (token.type !== "heading_open") return;
      var inline = state.tokens[idx + 1];
      token.attrSet("id", window.ppSlug.unique(window.ppSlug.slugify(inline.content), used));
    });
  }

  function rewriteLinks(tokens, idx, options, env, self) {
    var token = tokens[idx];
    token.attrSet("href", resolveHref(token.attrGet("href")));
    return self.renderToken(tokens, idx, options);
  }

  function createRenderer() {
    var md = window.markdownit({ html: true, linkify: true, typographer: true });
    md.renderer.rules.fence = renderFence;
    md.renderer.rules.link_open = rewriteLinks;
    var image = md.renderer.rules.image;
    md.renderer.rules.image = function (tokens, idx, options, env, self) {
      tokens[idx].attrSet("src", resolveHref(tokens[idx].attrGet("src")));
      return image(tokens, idx, options, env, self);
    };
    md.renderer.rules.table_open = function () { return '<div class="pp-table"><table>\n'; };
    md.renderer.rules.table_close = function () { return "</table></div>\n"; };
    md.core.ruler.push("pp_heading_ids", headingIds);
    CALLOUTS.forEach(function (name) { addCallout(md, name); });
    addDetails(md);
    return md;
  }

  // ── Page decoration ────────────────────────────────────────────────────
  function addAnchors(doc) {
    doc.querySelectorAll("h1[id], h2[id], h3[id], h4[id], h5[id], h6[id]").forEach(function (heading) {
      var anchor = document.createElement("a");
      anchor.className = "pp-anchor";
      anchor.href = "#" + heading.id;
      anchor.setAttribute("aria-label", "Link to this section");
      anchor.textContent = "#";
      heading.prepend(anchor);
    });
  }

  function wireCopyButtons(doc) {
    doc.querySelectorAll(".pp-copy").forEach(function (button) {
      button.addEventListener("click", function () {
        var code = button.closest(".pp-code").querySelector("pre code").textContent;
        var label = button.querySelector("span");
        navigator.clipboard.writeText(code).then(function () {
          button.classList.add("is-copied");
          label.textContent = "Copied";
          setTimeout(function () {
            button.classList.remove("is-copied");
            label.textContent = "Copy";
          }, 1600);
        }, function (error) {
          console.warn("pypress: copy failed", error);
        });
      });
    });
  }

  function headingText(heading) {
    var clone = heading.cloneNode(true);
    clone.querySelectorAll(".pp-anchor").forEach(function (a) { a.remove(); });
    return clone.textContent.trim();
  }

  function buildToc(doc) {
    var toc = document.querySelector(".pp-toc");
    var list = document.getElementById("pp-toc-list");
    var headings = Array.prototype.slice.call(doc.querySelectorAll("h2[id], h3[id]"));
    list.replaceChildren();
    headings.forEach(function (heading) {
      var item = document.createElement("li");
      item.className = "pp-toc-" + heading.tagName.toLowerCase();
      var link = document.createElement("a");
      link.href = "#" + heading.id;
      link.textContent = headingText(heading);
      item.appendChild(link);
      list.appendChild(item);
    });
    toc.hidden = headings.length === 0;
    return headings;
  }

  var spy = { headings: [], frame: 0 };

  function updateActiveHeading() {
    spy.frame = 0;
    var offset = document.querySelector(".pp-topbar").offsetHeight + 24;
    var active = null;
    spy.headings.forEach(function (heading) {
      if (heading.getBoundingClientRect().top - offset <= 0) active = heading;
    });
    var atBottom = window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 2;
    if (atBottom && spy.headings.length) active = spy.headings[spy.headings.length - 1];
    document.querySelectorAll("#pp-toc-list a").forEach(function (link) {
      var isActive = active !== null && link.getAttribute("href") === "#" + active.id;
      link.classList.toggle("is-active", isActive);
      if (isActive) link.setAttribute("aria-current", "location");
      else link.removeAttribute("aria-current");
    });
  }

  function scheduleSpy() {
    if (!spy.frame) spy.frame = requestAnimationFrame(updateActiveHeading);
  }

  // ── Render ─────────────────────────────────────────────────────────────
  var renderer = null;

  function renderHome(json) {
    var container = document.getElementById("pp-home");
    if (container && json && window.ppHome) {
      window.ppHome.render(container, JSON.parse(json), resolveHref);
    }
  }

  function render(source, homeJson) {
    renderHome(homeJson);
    renderer = renderer || createRenderer();
    var doc = document.getElementById("pp-doc");
    doc.innerHTML = renderer.render(stripFrontmatter(unembed(source)));
    addAnchors(doc);
    wireCopyButtons(doc);
    spy.headings = buildToc(doc);
    updateActiveHeading();
  }

  function scrollToHash() {
    if (!location.hash) return;
    var id = location.hash.slice(1);
    try { id = decodeURIComponent(id); } catch (error) { /* keep the raw hash */ }
    var target = document.getElementById(id);
    if (target) target.scrollIntoView();
  }

  // ── Theme ──────────────────────────────────────────────────────────────
  function setTheme(dark, store) {
    document.documentElement.classList.toggle("dark", dark);
    var button = document.querySelector("[data-pp-theme]");
    button.setAttribute("aria-label", dark ? "Switch to light theme" : "Switch to dark theme");
    if (store) {
      try { localStorage.setItem("pp-theme", dark ? "dark" : "light"); } catch (error) { /* private mode */ }
    }
  }

  function wireTheme() {
    var media = window.matchMedia("(prefers-color-scheme: dark)");
    setTheme(document.documentElement.classList.contains("dark"), false);
    document.querySelector("[data-pp-theme]").addEventListener("click", function () {
      setTheme(!document.documentElement.classList.contains("dark"), true);
    });
    media.addEventListener("change", function (event) {
      var stored = null;
      try { stored = localStorage.getItem("pp-theme"); } catch (error) { /* private mode */ }
      if (!stored) setTheme(event.matches, false);
    });
  }

  // ── Drawer (mobile sidebar) ────────────────────────────────────────────
  function wireDrawer() {
    var button = document.querySelector(".pp-menu");
    var backdrop = document.querySelector("[data-pp-backdrop]");
    var sidebar = document.getElementById("pp-sidebar");

    function toggle(open) {
      body.classList.toggle("pp-drawer-open", open);
      backdrop.hidden = !open;
      button.setAttribute("aria-expanded", String(open));
      button.setAttribute("aria-label", open ? "Close navigation" : "Open navigation");
      if (open) {
        var first = sidebar.querySelector("a");
        if (first) first.focus();
      }
    }

    button.addEventListener("click", function () {
      toggle(!body.classList.contains("pp-drawer-open"));
    });
    backdrop.addEventListener("click", function () { toggle(false); });
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && body.classList.contains("pp-drawer-open")) {
        toggle(false);
        button.focus();
      }
    });
    window.matchMedia("(min-width: 769px)").addEventListener("change", function (event) {
      if (event.matches) toggle(false);
    });
  }

  // ── Live reload ────────────────────────────────────────────────────────
  function rerenderInPlace() {
    var scroll = window.scrollY;
    fetch(location.pathname, { cache: "no-store" })
      .then(function (response) { return response.text(); })
      .then(function (html) {
        var fresh = new DOMParser().parseFromString(html, "text/html");
        var source = fresh.getElementById("pp-source");
        if (!source) throw new Error("no page source");
        if (fresh.body.className !== body.className) {
          location.reload();
          return;
        }
        var home = fresh.getElementById("pp-home-data");
        render(source.textContent, home && home.textContent);
        window.scrollTo(0, scroll);
      })
      .catch(function () { location.reload(); });
  }

  function handleReload(event) {
    var paths = event.paths || [event.path];
    if (event.navChanged) {
      location.reload();
    } else if (pagePath && paths.indexOf(pagePath) !== -1) {
      rerenderInPlace();
    } else if (paths.some(function (path) { return !/\.md$/.test(path); })) {
      location.reload();
    }
  }

  function connectLiveReload() {
    if (!window.EventSource) return;
    var lostConnection = false;
    var events = new EventSource("/_pypress/events");
    events.onmessage = function (message) {
      var event = JSON.parse(message.data);
      if (event.type === "hello") {
        if (lostConnection) location.reload();
      } else if (event.type === "reload") {
        handleReload(event);
      }
    };
    events.onerror = function () { lostConnection = true; };
  }

  // ── Start ──────────────────────────────────────────────────────────────
  function start() {
    wireTheme();
    wireDrawer();
    var home = document.getElementById("pp-home-data");
    render(document.getElementById("pp-source").textContent, home && home.textContent);
    scrollToHash();
    window.addEventListener("scroll", scheduleSpy, { passive: true });
    window.addEventListener("resize", scheduleSpy, { passive: true });
    connectLiveReload();
  }

  start();
})();
