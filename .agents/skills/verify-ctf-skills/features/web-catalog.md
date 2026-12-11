# Web catalog

The web catalog is a static page, published to GitHub Pages, that lists every skill as a card with its technique docs and scripts. It has an instant search box and category filter pills.

## Sub-features

- `catalog-build` means `scripts/generate_catalog.py` writes `_site/index.html` with one card per skill.
- `catalog-search` means typing in the search box hides the cards that do not match.
- `catalog-empty` means a query with no match shows the `#noResults` message.
- `catalog-filter` means a filter pill shows only its category.

## How to get to it (user POV)

- Visit `https://naravid19.github.io/claude-ctf-skills/`, which CI builds from `main`.
- Locally, run `python scripts/generate_catalog.py` and open `_site/index.html`.

## Driving it with verify.py

Preconditions:

- `python "$H" doctor` exits 0.

- **Build.** Run `python "$H" run catalog -- python scripts/generate_catalog.py`. It exits `0`, and `_site/index.html` exists, with one `.card[data-category]` for each `skills/*/SKILL.md` (12 today).
- **Open.** Open `file:///<repo>/_site/index.html` in the browser pane (on Windows, use forward slashes in the drive path). The page shows 12 cards.
- **Search match.** Type `padding` into the input `#searchInput`, the one with the placeholder `Search techniques, vulnerabilities, or scripts...`. The `ctf-crypto` card stays visible and most other cards get `display: none`.
- **Empty state.** Replace the query with `zzzz-no-such-technique`. `#noResults` gains the class `visible`, and no card is displayed.
- **Filter.** Clear the query and choose the `ctf-pwn` pill (`.filter-pill[data-filter="ctf-pwn"]`). Only `.card[data-category="ctf-pwn"]` is displayed. Choose `All Skills` to reset.
- **Proof.** After each state, save a screenshot and a page snapshot to the evidence folder as `catalog-<state>.png` and `catalog-<state>.aria.txt`.

## Gotchas

- The input has no ARIA label, so use `#searchInput` or its placeholder text.
- Search filters on each keystroke, with no button. Read the card states after typing; there is no submit.
- `_site/` is gitignored and CI rebuilds it. A stale local `_site/` can hide a generator change, so always run the build step first.
- The live Pages site shows `main`, not your checkout. Verify a branch locally.
