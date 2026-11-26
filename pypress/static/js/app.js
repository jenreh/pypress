/*
 * pypress client: renders the embedded Markdown into theme markup and
 * drives the default-theme layout (outline, flyouts, nav overflow,
 * mobile screens, appearance switch) plus live reload.
 */
(function () {
  "use strict";

  var CONTAINERS = { info: "INFO", tip: "TIP", warning: "WARNING", danger: "DANGER" };
  var ALERTS = { NOTE: "note", TIP: "tip", IMPORTANT: "important", WARNING: "warning", CAUTION: "caution" };
  var FRONTMATTER = /^﻿?---[ \t]*\r?\n(?:[\s\S]*?\r?\n)?(?:---|\.\.\.)[ \t]*(?:\r?\n|$)/;
  var SCHEME = /^[a-z][a-z0-9+.-]*:/i;
  var EXTERNAL = /^(?:[a-z][a-z0-9+.-]*:|\/\/)/i;
  var APPEARANCE_KEY = "pypress-theme-appearance";

  var body = document.body;
  var pageDir = body.dataset.pageDir || "";
  var pagePath = body.dataset.pagePath || "";
  var lineNumbers = body.dataset.lineNumbers === "true";
  // Exported sites: root links start with the prefix to the site root
  // ("../" or the base) and pages end in .html.
  var exported = body.hasAttribute("data-pp-prefix");
  var sitePrefix = body.dataset.ppPrefix || "";

  function $(selector, root) { return (root || document).querySelector(selector); }
  function $$(selector, root) { return Array.prototype.slice.call((root || document).querySelectorAll(selector)); }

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

  // Root path as written into an exported site (mirrors nav.export_href);
  // unchanged when served. public/ is copied to the site root.
  function siteUrl(pathname, isPage) {
    if (!exported) return pathname;
    pathname = pathname.replace(/^\/public\//, "/");
    if (isPage && /\/$/.test(pathname)) {
      pathname += "index.html";
    } else if (isPage && !/\.[^/]*$/.test(pathname)) {
      pathname += ".html";
    }
    return sitePrefix + pathname.slice(1);
  }

  function resolveHref(href, isLink) {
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
    if (!/\.md$/.test(url.pathname)) return siteUrl(url.pathname, isLink) + url.search + url.hash;
    var path;
    try {
      path = decodeURI(url.pathname);
    } catch (error) {
      return href;
    }
    return siteUrl(encodeURI(pageUrl(path.slice(1))), true) + url.search + url.hash;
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
    if (window.hljs && lang && window.hljs.getLanguage(lang)) {
      try {
        return window.hljs.highlight(code, { language: lang, ignoreIllegals: true }).value;
      } catch (error) {
        console.warn("pypress: highlighting failed", error);
      }
    }
    return escapeHtml(code);
  }

  // Split highlighted HTML into lines, re-opening spans that cross a newline.
  function splitLines(html) {
    var lines = [];
    var open = [];
    var current = "";
    var pattern = /(<span[^>]*>)|(<\/span>)|(\n)|([^<\n]+|<)/g;
    var match;
    while ((match = pattern.exec(html)) !== null) {
      if (match[1]) { open.push(match[1]); current += match[1]; }
      else if (match[2]) { open.pop(); current += match[2]; }
      else if (match[3]) {
        lines.push(current + open.map(function () { return "</span>"; }).join(""));
        current = open.join("");
      } else current += match[4];
    }
    lines.push(current);
    return lines;
  }

  function highlightedLines(info) {
    var marked = new Set();
    var spec = /\{([\d,\s-]+)\}/.exec(info);
    if (!spec) return marked;
    spec[1].split(",").forEach(function (part) {
      var range = part.trim().split("-").map(Number);
      for (var n = range[0]; n <= (range[1] || range[0]); n += 1) marked.add(n);
    });
    return marked;
  }

  function renderFence(tokens, idx) {
    var token = tokens[idx];
    var info = token.info.trim();
    var lang = (info.split(/[\s{:]/)[0] || "txt").toLowerCase();
    var code = token.content.replace(/\n$/, "");
    if (lang === "mermaid") return '<div class="pp-mermaid">' + escapeHtml(code) + "</div>\n";
    var marked = highlightedLines(info);
    var numbered = /:line-numbers\b/.test(info) || (lineNumbers && !/:no-line-numbers\b/.test(info));
    var lines = splitLines(highlight(code, lang)).map(function (line, i) {
      var cls = marked.has(i + 1) ? "line highlighted" : "line";
      return '<span class="' + cls + '">' + line + "</span>";
    });
    var classes = "language-" + escapeHtml(lang) + (numbered ? " line-numbers-mode" : "");
    var html =
      '<div class="' + classes + '"><button title="Copy Code" class="copy"></button>' +
      '<span class="lang">' + escapeHtml(lang) + "</span>" +
      '<pre class="shiki shiki-themes github-light github-dark vp-code' +
      (marked.size ? " has-highlighted" : "") + '" tabindex="0" dir="ltr"><code>' +
      lines.join("\n") + "</code></pre>";
    if (numbered) {
      var numbers = lines.map(function (_, i) { return '<span class="line-number">' + (i + 1) + "</span><br>"; });
      html += '<div class="line-numbers-wrapper" aria-hidden="true">' + numbers.join("") + "</div>";
    }
    return html + "</div>\n";
  }

  function addContainer(md, name, label) {
    md.use(window.markdownitContainer, name, {
      render: function (tokens, idx) {
        if (tokens[idx].nesting !== 1) return "</div>\n";
        var title = tokens[idx].info.trim().slice(name.length).trim();
        var heading = title
          ? '<p class="custom-block-title">' + md.renderInline(title) + "</p>"
          : '<p class="custom-block-title custom-block-title-default">' + label + "</p>";
        return '<div class="' + name + ' custom-block">' + heading + "\n";
      },
    });
  }

  function addDetails(md) {
    md.use(window.markdownitContainer, "details", {
      render: function (tokens, idx) {
        if (tokens[idx].nesting !== 1) return "</details>\n";
        var title = tokens[idx].info.trim().slice("details".length).trim() || "Details";
        return '<details class="details custom-block"><summary>' + md.renderInline(title) + "</summary>\n";
      },
    });
  }

  // GitHub-flavoured alerts: > [!NOTE] ... become custom blocks.
  function githubAlerts(state) {
    var tokens = state.tokens;
    for (var i = 0; i < tokens.length; i += 1) {
      if (tokens[i].type !== "blockquote_open" || !tokens[i + 2] || tokens[i + 2].type !== "inline") continue;
      var inline = tokens[i + 2];
      var match = /^\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]([^\n]*)\n?/.exec(inline.content);
      if (!match) continue;
      var name = ALERTS[match[1]];
      var title = match[2].trim() || match[1];
      inline.content = inline.content.slice(match[0].length);
      inline.children = [];
      state.md.inline.parse(inline.content, state.md, state.env, inline.children);
      tokens[i].type = "pp_alert_open";
      tokens[i].meta = { name: name, title: title };
      var depth = 0;
      for (var j = i; j < tokens.length; j += 1) {
        if (tokens[j].type === "blockquote_open" || tokens[j].type === "pp_alert_open") depth += 1;
        if (tokens[j].type === "blockquote_close") {
          depth -= 1;
          if (depth === 0) { tokens[j].type = "pp_alert_close"; break; }
        }
      }
    }
  }

  function headingIds(state) {
    var used = new Set();
    state.tokens.forEach(function (token, idx) {
      if (token.type !== "heading_open") return;
      var inline = state.tokens[idx + 1];
      var id = window.ppSlug.unique(window.ppSlug.slugify(inline.content), used);
      token.attrSet("id", id);
      token.attrSet("tabindex", "-1");
      var close = state.tokens[idx + 2];
      close.meta = { id: id, text: inline.children.map(function (c) { return c.content; }).join("") };
    });
  }

  function headingClose(tokens, idx) {
    var meta = tokens[idx].meta || {};
    var anchor = meta.id
      ? ' <a class="header-anchor" href="#' + escapeHtml(meta.id) + '" aria-label="Permalink to “' +
        escapeHtml(meta.text) + '”">&#8203;</a>'
      : "";
    return anchor + "</" + tokens[idx].tag + ">\n";
  }

  function rewriteLinks(tokens, idx, options, env, self) {
    var token = tokens[idx];
    var href = resolveHref(token.attrGet("href"), true);
    token.attrSet("href", href);
    if (href && EXTERNAL.test(href) && !/^mailto:|^tel:/i.test(href)) {
      token.attrSet("target", "_blank");
      token.attrSet("rel", "noreferrer");
    }
    return self.renderToken(tokens, idx, options);
  }

  function createRenderer() {
    var md = window.markdownit({ html: true, linkify: true, typographer: true });
    md.renderer.rules.fence = renderFence;
    md.renderer.rules.link_open = rewriteLinks;
    md.renderer.rules.heading_close = headingClose;
    md.renderer.rules.pp_alert_open = function (tokens, idx) {
      var meta = tokens[idx].meta;
      return '<div class="' + meta.name + ' custom-block github-alert"><p class="custom-block-title">' +
        escapeHtml(meta.title) + "</p>\n";
    };
    md.renderer.rules.pp_alert_close = function () { return "</div>\n"; };
    var image = md.renderer.rules.image;
    md.renderer.rules.image = function (tokens, idx, options, env, self) {
      tokens[idx].attrSet("src", resolveHref(tokens[idx].attrGet("src"), false));
      return image(tokens, idx, options, env, self);
    };
    var tableBefore = body.dataset.tableBefore || "";
    var tableAfter = body.dataset.tableAfter || "";
    if (tableBefore || tableAfter) {
      md.renderer.rules.table_open = function (tokens, idx, options, env, self) {
        return tableBefore + self.renderToken(tokens, idx, options);
      };
      md.renderer.rules.table_close = function (tokens, idx, options, env, self) {
        return self.renderToken(tokens, idx, options) + tableAfter;
      };
    }
    md.core.ruler.push("pp_heading_ids", headingIds);
    md.core.ruler.push("pp_github_alerts", githubAlerts);
    Object.keys(CONTAINERS).forEach(function (name) { addContainer(md, name, CONTAINERS[name]); });
    addDetails(md);
    return md;
  }

  // ── Code blocks ────────────────────────────────────────────────────────
  function wireCopyButtons(doc) {
    $$("div[class*='language-'] > button.copy", doc).forEach(function (button) {
      button.addEventListener("click", function () {
        var code = button.parentElement.querySelector("pre code").textContent;
        navigator.clipboard.writeText(code).then(function () {
          button.classList.add("copied");
          clearTimeout(button.ppTimer);
          button.ppTimer = setTimeout(function () {
            button.classList.remove("copied");
            button.blur();
          }, 2000);
        }, function (error) {
          console.warn("pypress: copy failed", error);
        });
      });
    });
  }

  // ── Outline ────────────────────────────────────────────────────────────
  function outlineLevels() {
    var value = body.dataset.outline;
    if (!value) return null;
    var parts = value.split(",").map(Number);
    return { min: parts[0], max: parts[1] };
  }

  function headingText(heading) {
    var clone = heading.cloneNode(true);
    $$(".header-anchor, .ignore-header", clone).forEach(function (el) { el.remove(); });
    return clone.textContent.trim();
  }

  // Outline headers: nest by level within [min, max].
  function collectHeaders(doc, levels) {
    var selector = [];
    for (var n = levels.min; n <= levels.max; n += 1) selector.push("h" + n + "[id]");
    var roots = [];
    var stack = [];
    $$(selector.join(","), doc).forEach(function (el) {
      if (el.classList.contains("ignore-header")) return;
      var node = { level: Number(el.tagName[1]), title: headingText(el), link: "#" + el.id, el: el, children: [] };
      while (stack.length && stack[stack.length - 1].level >= node.level) stack.pop();
      (stack.length ? stack[stack.length - 1].children : roots).push(node);
      stack.push(node);
    });
    return roots;
  }

  function outlineList(nodes, cls, scopes) {
    var ul = document.createElement("ul");
    ul.className = "VPDocOutlineItem " + cls;
    scopes.forEach(function (scope) { ul.setAttribute(scope, ""); });
    nodes.forEach(function (node) {
      var li = document.createElement("li");
      li.setAttribute("data-v-vp-doc-outline-item", "");
      var a = document.createElement("a");
      a.className = "outline-link";
      a.href = node.link;
      a.title = node.title;
      a.setAttribute("data-v-vp-doc-outline-item", "");
      var bdi = document.createElement("bdi");
      bdi.setAttribute("data-v-vp-doc-outline-item", "");
      bdi.textContent = node.title;
      a.appendChild(bdi);
      li.appendChild(a);
      if (node.children.length) {
        li.appendChild(outlineList(node.children, "nested", ["data-v-vp-doc-outline-item"]));
      }
      ul.appendChild(li);
    });
    return ul;
  }

  function flatten(nodes, out) {
    nodes.forEach(function (node) { out.push(node.el); flatten(node.children, out); });
    return out;
  }

  function buildOutline(doc) {
    var levels = outlineLevels();
    var headers = levels ? collectHeaders(doc, levels) : [];
    $$("[data-pp-outline-list]").forEach(function (list) {
      var scopes = Array.prototype.filter.call(list.attributes, function (attr) {
        return attr.name.indexOf("data-v-") === 0;
      }).map(function (attr) { return attr.name; });
      var fresh = outlineList(headers, "root", scopes);
      fresh.setAttribute("data-pp-outline-list", "");
      list.replaceWith(fresh);
    });
    var has = headers.length > 0;
    var aside = $("[data-pp-aside-outline]");
    if (aside) aside.classList.toggle("has-outline", has);
    var localNav = $(".VPLocalNav");
    if (localNav) {
      localNav.classList.toggle("empty", !has);
      localNav.classList.toggle("fixed", !has && !localNav.classList.contains("has-sidebar"));
      $("[data-pp-outline-toggle]").hidden = !has;
      $(".VPLocalNavOutlineDropdown > [data-pp-top]").hidden = has;
    }
    var navBar = $(".VPNavBar");
    navBar.classList.toggle("has-local-nav", has && body.dataset.kind !== "home");
    return flatten(headers, []);
  }

  var spy = { headings: [], frame: 0 };

  function navHeight() {
    var nav = $(".VPNav");
    var local = $(".VPLocalNav");
    var height = nav ? nav.offsetHeight : 0;
    if (local && getComputedStyle(local).position === "sticky") height += local.offsetHeight;
    return height;
  }

  // Active anchor: last heading above the nav line wins.
  function updateActiveHeading() {
    spy.frame = 0;
    $(".VPNavBar").classList.toggle("top", window.scrollY === 0);
    var offset = navHeight() + 5;
    var active = null;
    var atBottom = Math.abs(window.scrollY + window.innerHeight - document.body.offsetHeight) < 1;
    spy.headings.forEach(function (heading) {
      if (heading.getBoundingClientRect().top <= offset) active = heading;
    });
    if (atBottom && spy.headings.length && window.scrollY > 0) active = spy.headings[spy.headings.length - 1];
    var href = active ? "#" + active.id : null;
    $$(".VPDocAsideOutline .outline-link, .VPLocalNavOutlineDropdown .outline-link").forEach(function (link) {
      link.classList.toggle("active", link.getAttribute("href") === href);
    });
    var marker = $("[data-pp-outline-marker]");
    var activeLink = href && $('.VPDocAsideOutline .outline-link[href="' + CSS.escape(href) + '"]');
    if (marker) {
      marker.style.top = activeLink ? activeLink.offsetTop + 39 + "px" : "33px";
      marker.style.opacity = activeLink ? "1" : "0";
    }
  }

  function scheduleSpy() {
    if (!spy.frame) spy.frame = requestAnimationFrame(updateActiveHeading);
  }

  // ── Render ─────────────────────────────────────────────────────────────
  var renderer = null;

  function render(source) {
    renderer = renderer || createRenderer();
    var doc = document.getElementById("pp-doc");
    doc.innerHTML = "<div>" + renderer.render(stripFrontmatter(unembed(source))) + "</div>";
    wireCopyButtons(doc);
    renderDiagrams(doc);
    spy.headings = buildOutline(doc);
    updateActiveHeading();
  }

  // ── Mermaid ────────────────────────────────────────────────────────────
  // mermaid.min.js is large, so it loads only on pages with a diagram.
  var mermaidLoad = null;

  function loadMermaid() {
    if (!mermaidLoad) {
      mermaidLoad = new Promise(function (resolve, reject) {
        var script = document.createElement("script");
        script.src = body.dataset.mermaidSrc;
        script.onload = function () { resolve(window.mermaid); };
        script.onerror = function () { mermaidLoad = null; reject(new Error("mermaid failed to load")); };
        document.head.appendChild(script);
      });
    }
    return mermaidLoad;
  }

  function renderDiagrams(root) {
    var nodes = $$(".pp-mermaid", root || document);
    if (!nodes.length || !body.dataset.mermaidSrc) return;
    nodes.forEach(function (node) {
      if (node.ppSource === undefined) node.ppSource = node.textContent;
      node.removeAttribute("data-processed");
      node.textContent = node.ppSource;
    });
    loadMermaid().then(function (mermaid) {
      mermaid.initialize({ startOnLoad: false, securityLevel: "strict", theme: isDark() ? "dark" : "default" });
      return mermaid.run({ nodes: nodes, suppressErrors: true });
    }).catch(function (error) { console.warn("pypress: mermaid failed", error); });
  }

  function watchThemeForDiagrams() {
    var dark = isDark();
    new MutationObserver(function () {
      if (isDark() === dark) return;
      dark = isDark();
      renderDiagrams();
    }).observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
  }

  function scrollToHash() {
    if (!location.hash) return;
    var id = location.hash.slice(1);
    try { id = decodeURIComponent(id); } catch (error) { /* keep the raw hash */ }
    var target = document.getElementById(id);
    if (target) target.scrollIntoView();
  }

  // ── Appearance ─────────────────────────────────────────────────────────
  function isDark() {
    return document.documentElement.classList.contains("dark");
  }

  function syncSwitches() {
    var dark = isDark();
    $$("[data-pp-appearance]").forEach(function (button) {
      button.setAttribute("aria-checked", String(dark));
      button.title = dark ? "Switch to light theme" : "Switch to dark theme";
    });
  }

  function wireAppearance() {
    syncSwitches();
    $$("[data-pp-appearance]").forEach(function (button) {
      button.addEventListener("click", function () {
        var dark = !isDark();
        document.documentElement.classList.toggle("dark", dark);
        var system = window.matchMedia("(prefers-color-scheme: dark)").matches;
        try {
          localStorage.setItem(APPEARANCE_KEY, dark === system ? "auto" : dark ? "dark" : "light");
        } catch (error) { /* private mode */ }
        syncSwitches();
      });
    });
    window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", function (event) {
      var stored = null;
      try { stored = localStorage.getItem(APPEARANCE_KEY); } catch (error) { /* private mode */ }
      if (!stored || stored === "auto") {
        document.documentElement.classList.toggle("dark", event.matches);
        syncSwitches();
      }
    });
  }

  // ── Flyouts ────────────────────────────────────────────────────────────
  function setFlyout(flyout, open) {
    var button = flyout.querySelector(":scope > .button");
    button.setAttribute("aria-expanded", String(open));
  }

  function wireFlyouts() {
    $$("[data-pp-flyout]").forEach(function (flyout) {
      var button = flyout.querySelector(":scope > .button");
      flyout.addEventListener("pointerenter", function (event) {
        if (event.pointerType === "mouse") setFlyout(flyout, true);
      });
      flyout.addEventListener("pointerleave", function (event) {
        if (event.pointerType === "mouse") setFlyout(flyout, false);
      });
      button.addEventListener("click", function () {
        setFlyout(flyout, button.getAttribute("aria-expanded") !== "true");
      });
      flyout.addEventListener("focusout", function (event) {
        if (!flyout.contains(event.relatedTarget)) setFlyout(flyout, false);
      });
    });
  }

  // ── Nav overflow (fit items into the bar) ─────────────────────────────
  var SLACK = 24;
  var EXTRA_ESTIMATE = 48;

  function computeNavFit(input) {
    var itemsTotal = input.itemWidths.reduce(function (sum, w) { return sum + w; }, 0);
    var all = { visibleItemCount: Infinity, appearance: true, socialLinks: true };
    if (itemsTotal + (input.appearance || 0) + (input.socialLinks || 0) <= input.available) return all;
    var budget = input.available - input.extraWidth;
    if (itemsTotal > budget) {
      var used = 0;
      var count = 0;
      for (var i = 0; i < input.itemWidths.length; i += 1) {
        if (used + input.itemWidths[i] > budget) break;
        used += input.itemWidths[i];
        count += 1;
      }
      return { visibleItemCount: count, appearance: input.appearance == null, socialLinks: input.socialLinks == null };
    }
    var result = { visibleItemCount: Infinity, appearance: true, socialLinks: true };
    var total = itemsTotal;
    var dropRest = false;
    ["appearance", "socialLinks"].forEach(function (unit) {
      var width = input[unit];
      if (width == null) return;
      if (dropRest || total + width > budget) {
        dropRest = true;
        result[unit] = false;
      } else total += width;
    });
    return result;
  }

  function measure(el) { return Math.max(el.offsetWidth, el.scrollWidth); }

  function fitNav() {
    var container = $(".VPNavBar .content-body");
    var extra = $("[data-pp-extra]");
    if (!container || !extra) return;
    var menu = $(".VPNavBarMenu", container);
    var items = menu ? $$(".list > li", menu) : [];
    var clusters = {};
    $$("[data-pp-cluster]", container).forEach(function (el) { clusters[el.dataset.ppCluster] = el; });
    var result = { visibleItemCount: Infinity, appearance: true, socialLinks: true };
    if (window.matchMedia("(min-width: 48rem)").matches) {
      var fixed = 0;
      Array.prototype.forEach.call(container.children, function (child) {
        if (child === menu || child === extra || child.dataset.ppCluster) return;
        fixed += child.offsetWidth;
      });
      result = computeNavFit({
        itemWidths: items.map(measure),
        appearance: clusters.appearance ? measure(clusters.appearance) : null,
        socialLinks: clusters.socialLinks ? measure(clusters.socialLinks) : null,
        available: container.clientWidth - fixed - SLACK,
        extraWidth: extra.offsetWidth || EXTRA_ESTIMATE,
      });
    }
    items.forEach(function (li, i) { li.classList.toggle("collapsed", i >= result.visibleItemCount); });
    $$("[data-pp-overflow-index]", extra).forEach(function (li) {
      li.hidden = Number(li.dataset.ppOverflowIndex) < result.visibleItemCount;
    });
    var units = { items: result.visibleItemCount !== Infinity };
    ["appearance", "socialLinks"].forEach(function (unit) {
      if (clusters[unit]) clusters[unit].classList.toggle("collapsed", !result[unit]);
      units[unit] = Boolean(clusters[unit]) && !result[unit];
    });
    $$("[data-pp-extra-unit]", extra).forEach(function (group) {
      group.hidden = !units[group.dataset.ppExtraUnit];
    });
    extra.hidden = !(units.items || units.appearance || units.socialLinks);
  }

  function wireNavOverflow() {
    var schedule = function () { requestAnimationFrame(fitNav); };
    if (window.ResizeObserver) new ResizeObserver(schedule).observe($(".VPNavBar .content-body"));
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(schedule);
    fitNav();
  }

  // ── Mobile: nav screen, sidebar, local outline ─────────────────────────
  function lockScroll(locked) {
    document.documentElement.style.overflow = locked ? "hidden" : "";
  }

  function wireNavScreen() {
    var hamburger = $("[data-pp-hamburger]");
    var screen = document.getElementById("VPNavScreen");
    if (!hamburger || !screen) return;
    function toggle(open) {
      screen.hidden = !open;
      hamburger.classList.toggle("active", open);
      hamburger.setAttribute("aria-expanded", String(open));
      $(".VPNavBar").classList.toggle("screen-open", open);
      lockScroll(open);
    }
    hamburger.addEventListener("click", function () { toggle(screen.hidden); });
    screen.addEventListener("click", function (event) {
      if (event.target.closest("a")) toggle(false);
    });
    $$("[data-pp-screen-group]", screen).forEach(function (button) {
      button.addEventListener("click", function () {
        var group = button.parentElement;
        var open = !group.classList.contains("open");
        group.classList.toggle("open", open);
        button.setAttribute("aria-expanded", String(open));
        document.getElementById(button.getAttribute("aria-controls")).style.display = open ? "" : "none";
      });
    });
    window.matchMedia("(min-width: 48rem)").addEventListener("change", function (event) {
      if (event.matches) toggle(false);
    });
  }

  function wireSidebar() {
    var sidebar = $(".VPSidebar");
    var backdrop = $("[data-pp-backdrop]");
    var opener = $("[data-pp-sidebar-open]");
    if (!sidebar) return;
    function toggle(open) {
      sidebar.classList.toggle("open", open);
      backdrop.hidden = !open;
      if (opener) opener.setAttribute("aria-expanded", String(open));
      lockScroll(open);
      if (open) document.getElementById("VPSidebarNav").focus();
    }
    if (opener) opener.addEventListener("click", function () { toggle(true); });
    backdrop.addEventListener("click", function () { toggle(false); });
    sidebar.addEventListener("click", function (event) {
      if (event.target.closest("a")) toggle(false);
    });
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && sidebar.classList.contains("open")) {
        toggle(false);
        if (opener) opener.focus();
      }
    });
    $$("[data-pp-toggle]", sidebar).forEach(function (control) {
      function flip(event) {
        event.stopPropagation();
        var item = control.closest(".VPSidebarItem");
        var collapsed = item.classList.toggle("collapsed");
        var caret = item.querySelector(":scope > .item > .caret");
        if (caret) caret.setAttribute("aria-expanded", String(!collapsed));
      }
      control.addEventListener("click", flip);
      control.addEventListener("keydown", function (event) {
        if (event.key === "Enter" || event.key === " ") { event.preventDefault(); flip(event); }
      });
    });
    window.matchMedia("(min-width: 60rem)").addEventListener("change", function (event) {
      if (event.matches) toggle(false);
    });
  }

  function wireLocalNav() {
    var dropdown = $("[data-pp-outline-dropdown]");
    if (!dropdown) return;
    var toggleButton = $("[data-pp-outline-toggle]", dropdown);
    var items = document.getElementById("pp-outline-items");
    function toggle(open) {
      items.hidden = !open;
      toggleButton.classList.toggle("open", open);
      toggleButton.setAttribute("aria-expanded", String(open));
      if (open) dropdown.style.setProperty("--vp-vh", window.innerHeight + "px");
    }
    toggleButton.addEventListener("click", function () { toggle(items.hidden); });
    items.addEventListener("click", function (event) {
      if (event.target.closest("a")) toggle(false);
    });
    document.addEventListener("click", function (event) {
      if (!items.hidden && !dropdown.contains(event.target)) toggle(false);
    });
    $$("[data-pp-top]").forEach(function (control) {
      control.addEventListener("click", function (event) {
        event.preventDefault();
        window.scrollTo({ top: 0 });
        toggle(false);
      });
    });
  }

  // ── Live reload ────────────────────────────────────────────────────────
  function rerenderInPlace() {
    if (body.dataset.kind !== "doc" && body.dataset.kind !== "page") {
      location.reload();
      return;
    }
    var scroll = window.scrollY;
    fetch(location.pathname, { cache: "no-store" })
      .then(function (response) { return response.text(); })
      .then(function (html) {
        var fresh = new DOMParser().parseFromString(html, "text/html");
        var source = fresh.getElementById("pp-source");
        if (!source) throw new Error("no page source");
        var same = fresh.body.dataset.kind === body.dataset.kind &&
          fresh.body.dataset.outline === body.dataset.outline;
        if (!same) {
          location.reload();
          return;
        }
        render(source.textContent);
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
    var eventsUrl = body.dataset.ppEvents;
    if (!window.EventSource || !eventsUrl) return;
    var lostConnection = false;
    var events = new EventSource(eventsUrl);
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
    wireAppearance();
    watchThemeForDiagrams();
    wireFlyouts();
    wireNavOverflow();
    wireNavScreen();
    wireSidebar();
    wireLocalNav();
    if (document.getElementById("pp-doc")) {
      render(document.getElementById("pp-source").textContent);
    }
    scrollToHash();
    window.addEventListener("scroll", scheduleSpy, { passive: true });
    window.addEventListener("resize", scheduleSpy, { passive: true });
    connectLiveReload();
  }

  start();
})();
