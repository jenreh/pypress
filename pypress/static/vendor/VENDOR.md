# Vendored assets

All browser assets ship inside the package, so pypress works offline and never
loads anything from a CDN. `scripts/update_vendor.py` downloads exactly these
versions from the npm registry and checks each tarball's sha512 integrity.

| Package | Version | Files | Licence |
| --- | --- | --- | --- |
| markdown-it | 15.0.3 | `vendor/markdown-it/markdown-it.min.js` | MIT |
| markdown-it-container | 4.0.0 | `vendor/markdown-it-container/markdown-it-container.min.js` | MIT |
| @highlightjs/cdn-assets (highlight.js) | 11.12.0 | `vendor/highlight/highlight.min.js`, `vendor/highlight/dockerfile.min.js` | BSD-3-Clause |
| @fontsource-variable/inter (Inter) | 5.3.0 | `fonts/inter/*.woff2` | OFL-1.1 |
| @fontsource-variable/jetbrains-mono (JetBrains Mono) | 5.3.0 | `fonts/jetbrains-mono/*.woff2` | OFL-1.1 |

Each folder holds the package's `LICENSE` file. highlight.js themes are not
vendored: token colours live in `css/pypress.css` so they follow the site palette.
