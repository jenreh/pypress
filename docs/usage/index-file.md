# The index file

pypress keeps the site structure in `pypress.json` next to your Markdown files.
The file is plain JSON, so you can read it, edit it and commit it.

## Format

```json
{
  "version": 1,
  "title": "Site title",
  "nav": [
    {"type": "page", "path": "installation.md", "title": "Installation",
     "order": 10, "hidden": false, "headings": []},
    {"type": "section", "dir": "ogm", "title": "OGM", "order": 20, "hidden": false,
     "pages": [
       {"type": "page", "path": "ogm/quickstart.md", "title": "Quickstart",
        "order": 10, "hidden": false,
        "headings": [{"level": 2, "text": "Install", "id": "install"}]}
     ]}
  ]
}
```

- Root level pages are `page` entries. Each first level folder is a `section`.
- Pages in deeper folders belong to their section. The sidebar groups them by
  folder.
- `headings` lists the `##` and `###` headings. Search uses them.

## What you can edit

You own these keys. pypress keeps your values as long as the file still exists:

| Key | Where | Effect |
| --- | --- | --- |
| `title` | site, section, page | Text in the top bar, sidebar and browser tab. |
| `order` | section, page | Position. Lower numbers come first. |
| `hidden` | section, page | Hide from navigation and search. The page is still served. |

pypress owns `headings` and refreshes them on every scan.

::: info
Titles you keep stay fixed. If you change the `# Heading` of a page later,
the sidebar keeps the old title until you edit or remove it in the file.
:::

## How updates work

1. pypress scans the folder and builds a fresh index.
2. It reads the stored file and keeps your `title`, `order` and `hidden` values.
3. New files go to the end of their list with the next free order step
   (10, 20, 30 and so on). An `order` in the page's frontmatter wins.
4. Entries of deleted files are removed.
5. The file is written only when its content changed. The write is atomic, the
   key order is stable and the indent is two spaces, so diffs stay small.

If the file cannot be parsed, pypress logs a warning, serves a fresh index and
leaves your file alone until you fix it.

## Defaults

- Site title: the `# Heading` of the root `index.md`, else the folder name. For a
  folder named `docs`, the parent folder name is used.
- Page title: frontmatter `title`, else the first `# Heading`, else the file
  name in title case.
- Section title: the folder name in title case. Names of up to three letters,
  such as `api` or `ogm`, are written in capitals.
- Order: `index.md` first, then alphabetical.
