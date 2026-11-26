# Vendored assets

All browser assets ship inside the package, so pypress works offline and never
loads anything from a CDN. `scripts/update_vendor.py` downloads the JavaScript
packages from the npm registry and checks each tarball's sha512 integrity.

| Package | Version | Files | Licence |
| --- | --- | --- | --- |
| markdown-it | 15.0.3 | `vendor/markdown-it/markdown-it.min.js` | MIT |
| markdown-it-container | 4.0.0 | `vendor/markdown-it-container/markdown-it-container.min.js` | MIT |
| @highlightjs/cdn-assets (highlight.js) | 11.12.0 | `vendor/highlight/highlight.min.js`, `vendor/highlight/dockerfile.min.js` | BSD-3-Clause |
| mermaid | 12.3.0 | `vendor/mermaid/mermaid.min.js` (loaded only on pages with a diagram) | MIT |
| vitepress (default theme CSS, Inter fonts) | 2.0.0-alpha.21 | `vendor/theme/theme.css`, `vendor/theme/fonts/*.woff2` | MIT (Inter: OFL-1.1) |
| lucide-static (`lucide:<name>` icons) | 1.81.0 | `vendor/lucide/icon-nodes.json` (read by `icons.py`, inlined as SVG) | ISC |
| @iconify-json/simple-icons (social icons) | 1.2.101 | inlined in `vendor/theme/theme.css` | CC0-1.0 |

`vendor/theme/` is generated, not downloaded:
`node scripts/build_theme.mjs <node_modules>` reads the installed package,
compiles the scoped styles of every default-theme component with
`@vue/compiler-sfc` (scope id `data-v-vp-<name>`, e.g. `VPNavBar` ->
`data-v-vp-nav-bar`) and keeps Vite's import order. `templates/layout.html.j2`
uses the same scope ids, so the markup and the CSS must be updated together.
The colours are pypress' own: `css/pypress.css` overrides the theme's colour
tokens.

Each folder holds the package's `LICENSE` file. highlight.js themes are not
vendored: `css/pypress.css` maps its token classes to Shiki's GitHub colours.
