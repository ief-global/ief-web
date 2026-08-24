# ADR-001 — Astro: not now, and here is what would change that

**Status:** accepted — stay on `html/compile_site.py`
**Date:** 2026-08-23
**Decides:** `BLUEPRINT-schools-and-donate.md` §4 Phase D
**Context:** written alongside the per-school detail pages, which trip the adopt-triggers

---

## Why this document exists

`BLUEPRINT-schools-and-donate.md` §Phase D set three triggers for adopting Astro:

| Trigger | Status after the detail pages |
|---|---|
| Page count above ~15 | **Met.** 10 → 40 |
| Per-school detail pages approved | **Met.** Approved and now built |
| A third JSON-driven content type | **Not met.** Still only `schools.json` |

Two of three. The blueprint's instruction in that situation is not "migrate" — it is
"make the call deliberately instead of by accumulation." This is that call.

## Decision

**Stay on the Python compiler.** Revisit against the criteria in §Re-evaluate below.

## Why the page-count trigger no longer means what it meant

The trigger was written in July, when a page meant a hand-authored HTML file, and the
worry was ten copies of the same `<head>` drifting apart. That worry was correct and it
is still correct — but the 30 pages just added are not that kind of page. They are one
template rendered 30 times from one JSON file. Adding the 16th school will add two more
pages and cost one JSON record and one photo.

So the honest count of hand-maintained pages is not 40. It is **10** — `index`,
`gallery`, `schools`, `privacy`, `terms`, each in `en/` and `ta/`. That is below the
trigger, and it was below the trigger before this change too. The number that grew is
the number Astro would have helped with least.

## What Astro would actually buy

Taking the blueprint's list honestly, not dismissively:

- **Content collections with schema validation.** Real, but already solved:
  `html/data/schools.schema.json` validates the data today, and `compile_site.py`
  re-validates every URL on output. Astro would make the *first* layer nicer and would
  not remove the need for the second.
- **Built-in i18n routing.** Real. Today the `en/`/`ta/` split is a convention held up
  by a `PAGES × LANGS` loop and a reviewer's attention. Astro would make it structural.
  This is the strongest single argument and it gets stronger with every hand-authored
  page, not with every generated one.
- **`astro:assets` image optimization.** Real and currently unaddressed — school photos
  are hand-converted to webp. But the same win is available from a 20-line Pillow step
  in the existing build, and `BLUEPRINT-schools-and-donate.md` already routes large
  media to Cloudflare R2 instead.
- **Zero-JS default.** No gain. The site already ships zero first-party JS beyond
  Alpine, and the new video facades were built specifically to avoid loading a
  third-party player.

## What it would cost

- A Node build chain replaces a single readable Python file, in a repo maintained by one
  person part-time, for a nonprofit. `compile_site.py` is currently ~500 lines that any
  Python reader can follow end to end.
- CI changes, a `node_modules` supply chain, and a second toolchain to keep patched.
- Real re-learning cost at exactly the moment the site is about to take outside input
  from 15 school founders. The next few months should be spent on whether the *intake*
  works, not on whether the build works.

## The thing that actually deserves attention instead

Phase A (Tailwind CDN → CLI) is still open and is now more valuable than Phase D. Every
one of the 40 pages loads Tailwind from a CDN and compiles CSS in the browser. That is a
render-blocking third-party dependency on every page, and the page count *does* make it
worse in a way it does not make templating worse.

## Re-evaluate when

Any one of these, not a date:

1. **Hand-authored pages exceed ~15.** Generated pages do not count; that is the
   distinction this ADR turns on.
2. **Phase B lands a second and third JSON-driven content type** (gallery, leadership).
   At that point the Python generator is reimplementing content collections badly, and
   Astro's version is better than the one we would keep growing.
3. **A bilingual-parity bug reaches production.** If the `PAGES × LANGS` discipline
   fails in practice rather than in theory, structural i18n routing has earned its cost.
4. **More than one person is editing the site regularly.** The "one-person org" argument
   above is doing a lot of work and stops applying.

If none of these have happened by the 2027 spring term, this decision stands without
needing to be revisited again.
