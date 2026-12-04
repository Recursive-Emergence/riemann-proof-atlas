# Riemann Proof Atlas

**Open the atlas: https://recursive-emergence.github.io/riemann-proof-atlas/**

[![The whole proof as nested circles, with the reading guide beside it](img/atlas-whole.webp)](https://recursive-emergence.github.io/riemann-proof-atlas/)

*The whole proof at once. Each circle is a declaration; pink dashed circles hold sub-proofs shared by several branches.*

The whole short Lean proof of the Riemann hypothesis in one zoomable picture. All 26,824 declarations of
the proof are circles on one canvas; a circle sits inside the result that owns it.

The proof shown is [lsernau/grh-lean](https://github.com/lsernau/grh-lean) at commit
[`72fead1`](https://github.com/lsernau/grh-lean/tree/72fead102f663d5c7a407964a13dc0cf9d977207): the short
readable edition, prepared by Luke Sernau, of the Lean 4 proof announced by Levent Alpöge in November
2026. This repository contains no proof of its own. It is a map of that one.

## How to read it

![Zoomed in: results with their sub-proofs, shared pools, definitions and the links between them](img/atlas-zoom.webp)

*Zoomed in. Lines show which part of a level uses which.*

- **A circle is a declaration.** Dots are single results and definitions. A circle with things inside is
  a result together with everything it owns.
- **Inside means owned.** A declaration is drawn inside the smallest result whose proof contains every
  use of it. Zooming in follows the proof down, 33 levels at the deepest point.
- **Shared recursion.** What several branches use cannot sit inside one of them. It sits beside them, in
  the circle where they meet. At the 23 widest levels the shared parts are gathered into dashed pink
  circles, one for each set of branches that share them.
- **Select** a circle to see every place it is used and everything it reaches outside its own circle,
  with its Lean statement, the authors' comment and the reading notes.
- **Walk** leads through the selected circle stop by stop: a result first, then each part before the
  parts it relies on. The Detail slider sets how small a part still gets a stop.
- Every declaration has an address: the page URL followed by `#d` and a number, for example
  [`#d4479`](https://recursive-emergence.github.io/riemann-proof-atlas/#d4479) for the main inequality.

## What is exact and what is not

| Part | Where it comes from | Status |
|---|---|---|
| Declarations, statements, authors' comments | quoted from `lsernau/grh-lean` | exact |
| Links between declarations | the kernel export of the checked proof | exact |
| Nesting and shared pools | computed from the links (see below) | exact, given the two choices below |
| Colours, short titles, notes | a reading of the proof by AI assistants (Claude) | **not checked by any expert** |

The notes and colours record how far that reading got: 139 results marked understood, 103 outlined, 242
stated, out of 17,666. They are working notes and can be wrong. They are not part of the proof and say
nothing about whether the proof is correct.

Mathlib and Lean core are outside the map. Each declaration only shows how many of their declarations it
uses.

## How the picture is computed

1. **Ownership.** A declaration is owned by the lowest result such that every use of it lies inside that
   result's proof. This is the immediate dominator in the dependency graph, rooted at the five final
   theorems.
2. **Choice 1: results are placed by result-to-result uses only.** Otherwise a statement that merely
   mentions a definition would count as using every theorem the definition is built from, and most of
   the proof would collapse into one flat level. Definitions are placed by all their users.
3. **Choice 2: wide levels are split by who shares what.** At a level with more than 36 results, the
   largest direct branches are taken as columns and every other part is grouped by the exact set of
   branches that reach it. Each group is one pink circle.
4. **Links** are lifted to the level where their two ends meet, so each level is a small graph between
   its parts.
5. **Layout** is circle packing (d3), drawn on a canvas.

`tools/make_atlas.py` does steps 1 to 4. It reads a SQLite database of the proof's dependency graph
(extracted from the Lean kernel export), which is not in this repository, so the script is here as a
record of the method and cannot be run from this repository alone. `tools/build_site.py` assembles the
page.

## Files

- `index.html`: the page. It loads d3 7.8.5 from cdnjs and fonts from Google Fonts.
- `data/index.json`: names, kinds, reading status and owner of every declaration.
- `data/map.json`: the shared pools and the links inside each level.
- `data/c000.json` to `c127.json`: statements, comments, notes and direct uses, loaded on demand.

To view a local copy, serve the folder (`python3 -m http.server`) and open `index.html` through it. The
page fetches its data, so opening the file directly does not work.

## Licences

Lean statements and comments in `data/` are excerpts from `lsernau/grh-lean`, which is under the Apache
License 2.0; a copy is in `licenses/grh-lean-LICENSE`. They are stored unchanged; the page displays
comments with Markdown emphasis marks removed.

No licence has been chosen yet for the page code, the generator and the notes.
