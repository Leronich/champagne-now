# _obsolete

**None of the scripts in this folder may be run.** They are kept for history only.
Each one now stops on its first line with an error; do not remove that line.

They date from before the December 2026 rework and carry old templates. Each was
run on a throwaway copy of the site on 30 December 2026:

| Script | What it does to the current pages |
|---|---|
| `flatten_structure.py` | removes 125 pages from their present addresses |
| `add_stay22.py` | puts the Stay22 script on 148 pages, before any consent |
| `scripts/fix_hreflang.py` | rewrites language links on 146 pages |
| `scripts/build_hubs.py` | replaces 16 hub and journal pages with the old layout |
| `add_author_schema.py` | adds old structured data to 16 pages |
| `scripts/make_fr_legal.py` | replaces the 4 French legal pages with the old texts |
| `scripts/sync_lang_switch.py` | breaks the menu on both quiz pages |
| `scripts/fix_lang_switcher.py` | points the 404 language link to the wrong page |
| `scripts/add_consent.py` | adds the old consent block to the 404 page |
| `fix_fonts.py` | rewrites old font rules |
| `scripts/add_mobile_menu.py` | no effect today; would add the old menu to a new page |

The files find the site root from their own location. In this folder that root is
`_obsolete/`, so an accidental run does not reach `en/` or `fr/`. Do not move them back.

Still in use: `scripts/build_css.py`, `scripts/build_sitemap.py`, `scripts/make_dist.py`.
`scripts/make_dist.py` leaves this folder out of `dist/`.
