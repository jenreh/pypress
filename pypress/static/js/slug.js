/*
 * Heading slugs, identical to pypress/markdown.py (slugify, plain_text).
 * Shared cases: tests/fixtures/slugs.json. Change both sides together.
 */
(function () {
  "use strict";

  var CODE_SPAN = /(`+)([\s\S]+?)\1/g;
  var IMAGE = /!\[([^\]]*)\]\([^)]*\)/g;
  var LINK = /\[([^\]]*)\](?:\([^)]*\)|\[[^\]]*\])/g;
  var HTML_TAG = /<\/?[A-Za-z][^>]*>/g;
  var STRONG_EM = /(\*{1,3})(?=\S)(.+?)(?<=\S)\1/g;
  var UNDERSCORE_EM = /(?<![\p{L}\p{N}_])(_{1,3})(?=\S)(.+?)(?<=\S)\1(?![\p{L}\p{N}_])/gu;
  var STRIKE = /~~(.+?)~~/g;
  var ESCAPE = /\\([!-/:-@[-`{-~])/g;
  var NOT_SLUG_CHAR = /[^\p{L}\p{N}_\s-]/gu;
  var WHITESPACE = /\s+/g;
  var DASHES = /-{2,}/g;
  var EMPTY_SLUG = "section";

  function stripInline(text) {
    return text
      .replace(IMAGE, "$1")
      .replace(LINK, "$1")
      .replace(HTML_TAG, "")
      .replace(STRONG_EM, "$2")
      .replace(UNDERSCORE_EM, "$2")
      .replace(STRIKE, "$1")
      .replace(ESCAPE, "$1");
  }

  function plainText(text) {
    var parts = [];
    var position = 0;
    var match;
    CODE_SPAN.lastIndex = 0;
    while ((match = CODE_SPAN.exec(text)) !== null) {
      parts.push(stripInline(text.slice(position, match.index)), match[2]);
      position = match.index + match[0].length;
    }
    parts.push(stripInline(text.slice(position)));
    return parts.join("").trim();
  }

  function slugify(text) {
    var slug = plainText(text)
      .toLowerCase()
      .replace(NOT_SLUG_CHAR, "")
      .replace(WHITESPACE, "-")
      .replace(DASHES, "-")
      .replace(/^-+|-+$/g, "");
    return slug || EMPTY_SLUG;
  }

  function unique(slug, used) {
    var candidate = slug;
    var counter = 0;
    while (used.has(candidate)) {
      counter += 1;
      candidate = slug + "-" + counter;
    }
    used.add(candidate);
    return candidate;
  }

  window.ppSlug = { slugify: slugify, unique: unique, plainText: plainText };
})();
