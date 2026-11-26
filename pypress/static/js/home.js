/*
 * VitePress `layout: home`: hero (name, text, tagline, image, actions) and
 * feature cards, built from the page frontmatter the server embeds as JSON.
 * Like VitePress, name/text/tagline/details may hold inline HTML and a string
 * icon may be an emoji or raw SVG: it is the site's own trusted content.
 */
(function () {
  "use strict";

  function el(tag, className, html) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (html !== undefined && html !== null) node.innerHTML = String(html);
    return node;
  }

  function image(spec, resolve, className) {
    if (!spec) return null;
    if (typeof spec === "string") spec = { src: spec };
    var sources = spec.src ? [[spec.src, ""]] : [[spec.light, " pp-only-light"], [spec.dark, " pp-only-dark"]];
    var wrap = el("span", className);
    sources.forEach(function (pair) {
      if (!pair[0]) return;
      var img = document.createElement("img");
      img.src = resolve(pair[0]);
      img.alt = spec.alt || "";
      img.className = pair[1].trim();
      if (spec.width) img.width = spec.width;
      if (spec.height) img.height = spec.height;
      wrap.appendChild(img);
    });
    return wrap.childNodes.length ? wrap : null;
  }

  function link(item, resolve, className) {
    var anchor = el("a", className);
    anchor.href = resolve(item.link);
    if (item.target) anchor.target = item.target;
    if (item.rel) anchor.rel = item.rel;
    else if (item.target === "_blank") anchor.rel = "noreferrer";
    return anchor;
  }

  function hero(data, resolve) {
    var section = el("section", "pp-hero");
    var main = el("div", "pp-hero-main");
    var heading = el("h1", "pp-hero-heading");
    if (data.name) heading.appendChild(el("span", "pp-hero-name", data.name));
    if (data.text) heading.appendChild(el("span", "pp-hero-text", data.text));
    if (heading.childNodes.length) main.appendChild(heading);
    if (data.tagline) main.appendChild(el("p", "pp-hero-tagline", data.tagline));
    var actions = (data.actions || []).filter(function (a) { return a && a.link && a.text; });
    if (actions.length) {
      var row = el("div", "pp-hero-actions");
      actions.forEach(function (action) {
        var theme = action.theme === "alt" || action.theme === "sponsor" ? action.theme : "brand";
        var button = link(action, resolve, "pp-button pp-button-" + theme);
        button.textContent = action.text;
        row.appendChild(button);
      });
      main.appendChild(row);
    }
    section.appendChild(main);
    var picture = image(data.image, resolve, "pp-hero-image");
    if (picture) {
      section.classList.add("has-image");
      section.appendChild(picture);
    }
    return section;
  }

  function icon(spec, resolve) {
    if (!spec) return null;
    if (typeof spec === "string") return el("div", "pp-feature-icon", spec);
    var picture = image(spec, resolve, spec.wrap ? "pp-feature-icon" : "pp-feature-image");
    return picture;
  }

  function gridClass(count) {
    if (count === 2) return "pp-grid-2";
    if (count === 3 || (count > 3 && count % 3 === 0)) return "pp-grid-3";
    return "pp-grid-4";
  }

  function features(items, resolve) {
    var list = el("div", "pp-features " + gridClass(items.length));
    items.forEach(function (item) {
      var card = item.link ? link(item, resolve, "pp-feature is-link") : el("div", "pp-feature");
      var mark = icon(item.icon, resolve);
      if (mark) card.appendChild(mark);
      if (item.title) card.appendChild(el("h2", "pp-feature-title", item.title));
      if (item.details) card.appendChild(el("p", "pp-feature-details", item.details));
      if (item.link && item.linkText) {
        card.appendChild(el("span", "pp-feature-more")).textContent = item.linkText + " →";
      }
      list.appendChild(card);
    });
    return list;
  }

  function render(container, data, resolve) {
    container.replaceChildren();
    if (data.hero) container.appendChild(hero(data.hero, resolve));
    if (data.features && data.features.length) container.appendChild(features(data.features, resolve));
  }

  window.ppHome = { render: render };
})();
