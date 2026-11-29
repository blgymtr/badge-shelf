<p align="center"><img src="assets/icon.svg" width="96" height="96" alt="badge-shelf"></p>

<h1 align="center">badge-shelf</h1>

<p align="center">Turn your GitHub repositories into a neat shelf of two-part SVG badges for your profile README.</p>

**English** · [Français](README.fr.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [Türkçe](README.tr.md)

![The badge-shelf editor](assets/screenshots/editor.png)

## What it is

badge-shelf is a small command line tool with a local web editor. It reads a GitHub user's public repositories, finds an icon for each one, and builds one badge per project: a dark label with the project's own icon and name, and a light message with a few words about it. You get standalone SVG files plus a ready-to-paste README snippet, grouped into sections, with an optional banner on top.

It is written in Python with no required dependencies. Text is measured with a built-in Verdana Bold width table, so no font file is needed and badges look the same everywhere.

## Why it exists

A GitHub profile with many repositories quickly turns into a wall of pinned cards or a long bullet list. Generic badge services can draw a label and a message, but not your project's own icon, and you end up hand-editing dozens of URLs. badge-shelf started as a one-off script for one profile page. It is now a reusable tool so anyone can build the same kind of shelf in a few minutes.

## What it does

- **Scan**: lists a user's public repositories through the GitHub REST API (one API call per 100 repos), skips forks, archived repos and the profile repo by default, and looks for an icon in common places (`assets/icon.svg`, `icon.png`, `logo.svg`, `build/icon.png`, `docs/logo.png`, ...) and then in the first image of the README. Repos without an icon get a generated monogram. It suggests a label (the prettified repo name) and a short message (taken from the description) and writes a JSON config.
- **Build**: writes `assets/badges/<id>.svg` for every enabled badge, an optional `assets/banner.svg`, `snippet.md` for your README and `preview.html` to check the result on a dark and a light background.
- **Edit**: `badge-shelf ui` opens a local editor in your browser. Reorder badges by drag and drop or with arrow buttons, move them between groups, rename groups, edit labels and messages, switch badges on and off, change the theme and see a live preview on dark and light backgrounds. Save, build, or download everything as a zip.
- **Themes**: five built-in color themes (`shelf`, `ocean`, `ember`, `forest`, `paper`), a theme per badge if you want one, and custom colors in the config.
- **Update in place**: `--readme` replaces the block between `<!-- badge-shelf:start -->` and `<!-- badge-shelf:end -->` in an existing README.

## What it is good for

- A profile README that shows all your projects at a glance, each with its own icon.
- Organisation pages, portfolio pages or a project index in any Markdown file that renders HTML images.
- Keeping that page up to date: rescan, keep your edits in the config, rebuild.

## Install

You need Python 3.10 or newer.

```sh
pip install git+https://github.com/blgymtr/badge-shelf
```

or from a clone:

```sh
git clone https://github.com/blgymtr/badge-shelf
cd badge-shelf
pip install .
```

Optional: `pip install pillow` lets badge-shelf shrink large PNG icons to 64 px before embedding them. Without Pillow, big raster icons are embedded as they are and you get a warning.

## Usage

```sh
# 1. Scan your public repos into badge-shelf.json (+ icons/ next to it)
badge-shelf scan your-name

# 2. Edit it in the browser (http://127.0.0.1:8765, local only)
badge-shelf ui

# 3. Build the files
badge-shelf build              # writes out/assets/... + out/snippet.md + out/preview.html
```

Copy the `assets` folder from `out/` into your profile repository (the repo named after your user) and paste `snippet.md` into its README, or let badge-shelf update the README for you:

```sh
badge-shelf build --out ../your-name --assets-only --readme ../your-name/README.md
```

Each build also removes `.svg` files in `assets/badges/` that are no longer in the config, so that folder should belong to badge-shelf.

More options:

| Command | What it does |
| --- | --- |
| `badge-shelf scan USER -o shelf.json` | write the config to another file |
| `badge-shelf scan USER --group-by language` | one group per language (`topic` works too) |
| `badge-shelf scan USER --include-forks --include-archived` | also list forks and archived repos |
| `badge-shelf scan USER --no-icons` | skip the icon search and use monograms |
| `badge-shelf build --theme ocean` | build with another theme without editing the config |
| `badge-shelf build --zip shelf.zip` | write a zip instead of a folder |
| `badge-shelf build --print` | also print the snippet |
| `badge-shelf build --assets-only` | write only the asset folder, no `snippet.md` or `preview.html` |
| `badge-shelf ui --port 9000 --no-browser` | choose the port, do not open a browser |
| `badge-shelf themes` | list the built-in themes |

Set `GITHUB_TOKEN` if you hit the API rate limit (60 requests per hour without a token). The scan reads only public data.

## Config format

`badge-shelf.json` is plain JSON, made to be edited by hand or in the editor:

```json
{
  "version": 1,
  "user": "your-name",
  "theme": "shelf",
  "uppercase": true,
  "rounded": false,
  "style": "html",
  "asset_dir": "assets",
  "banner": { "enabled": true, "title": "your-name", "tagline": "small tools · games" },
  "intro": "",
  "outro": "",
  "groups": [
    {
      "title": "Apps and tools",
      "badges": [
        {
          "id": "pixel-forge",
          "label": "Pixel Forge",
          "message": "sprite editor",
          "url": "https://github.com/your-name/pixel-forge",
          "icon": "icons/pixel-forge.svg",
          "enabled": true
        }
      ]
    }
  ]
}
```

| Field | Meaning |
| --- | --- |
| `theme` | a theme name, or `{"base": "ocean", "label_bg": "#0b2540", ...}` to override colors (`label_bg`, `label_fg`, `message_bg`, `message_fg`, `banner_bg1`, `banner_bg2`, `banner_fg`, `banner_sub`, `accent1`, `accent2`) |
| `uppercase` | draw label and message in capitals (the classic look) |
| `rounded` | rounded badge corners |
| `style` | `html` (rows of `<a><img></a>`, like the screenshot) or `markdown` (`[![alt](src)](url)`) |
| `asset_dir` | folder for badges and banner, used in the snippet paths |
| `intro`, `outro` | Markdown placed above and below the shelf |
| `badges[].id` | file name of the badge (`a-z`, `0-9`, `.`, `_`, `-`) |
| `badges[].icon` | a file path relative to the config (`icons/x.png`), `monogram`, `none` or an `https://` URL |
| `badges[].theme` | optional theme for this badge only |
| `badges[].enabled` | `false` keeps the badge in the config but leaves it out of the shelf |

A complete example lives in [`examples/demo.json`](examples/demo.json).

## Screenshots

![Editor](assets/screenshots/editor.png)
*The editor with a real profile: 30 repositories found by `scan`, grouped by hand, live preview on the right.*

![Editor with the demo config](assets/screenshots/editor-demo.png)
*The demo config with the `ocean` theme and rounded corners, previewed on dark and light backgrounds.*

![Build output](assets/screenshots/output.png)
*`preview.html` from `badge-shelf build`: banner, groups and badges as they appear on GitHub in dark and light mode.*

![Themes](assets/screenshots/themes.png)
*The five built-in themes on dark and light pages.*

## How it could be improved

- Scan from inside the editor, and rescan without losing hand-made edits (merge new repos into an existing config).
- A GitHub Action that rebuilds the shelf on a schedule and commits the result to the profile repo.
- Pick icons in the editor: upload a file, choose among all images found in the repo, or crop a screenshot.
- Show stars, latest release or last update as an optional third badge part.
- More themes, gradients and a theme builder with contrast checks.
- Width tables for more fonts, so labels can use something other than Verdana.
- Support for GitLab, Codeberg and other forges.

## Security notes

The editor listens on `127.0.0.1` only, checks the `Host` header, needs a random per-run token for every API call and serves only its own bundled files. Builds write only inside the output folder, and icon paths in the config cannot point outside the config's folder. All user text is escaped in SVG and HTML.

## Development

```sh
python -m unittest            # no network needed, GitHub calls are mocked
python tools/make_width_table.py path/to/verdanab.ttf   # regenerate the width table (needs Pillow + fontTools)
```

## License

[MIT](LICENSE) © blgymtr
