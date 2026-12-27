---
type: user-task
sources:
  - pypress/config_file.py
  - pypress/theme.py
  - pypress/nav.py
title: Customize the site
---

# Customize the site

## Goal
<!-- section: goal -->

You set the title, navigation, logo, footer and colours of your site. This is the
use case [Customize the site](../use-cases/customize-site.md).

## Steps
<!-- section: steps -->

1. Start pypress once. If `pypress.json` is missing in your docs folder, pypress
   creates it with the title, nav bar and sidebar of your folders, and a footer with
   the title and the copyright year.
2. Open `pypress.json` in an editor. Change `title`, or add keys such as a logo,
   footer or extra CSS file:

   ```json
   {
     "title": "My Docs",
     "styles": ["custom.css"],
     "themeConfig": {
       "logo": "/logo.svg",
       "nav": [{"text": "Guide", "link": "/guide/"}],
       "socialLinks": [{"icon": "github", "link": "https://github.com/you/repo"}],
       "footer": {"message": "Released under the MIT License."}
     }
   }
   ```

3. When you add a page, add its link to `themeConfig.nav` or
   `themeConfig.sidebar`. Or remove those keys, and pypress builds them from
   your folders again.
4. Save the file.

Every key is listed in [Configuration](../operations/configuration.md).

## Result
<!-- section: result -->

While the server runs with live reload, open pages reload and show your changes.

## If something goes wrong

- The changes do not show, and the log warns that it cannot read `pypress.json`:
  the file is not valid JSON. pypress uses the defaults until you fix it.
- More cases are in [Troubleshooting](./troubleshooting.md).
