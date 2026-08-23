# Blueprint — Schools data refresh: founder self-service intake

**Author:** Claude Opus 5 (design pass, 2026-08-12)
**Status:** design for approval. Nothing built yet.
**Implementers:** Claude Code (native Windows). Cowork is content/planning only.
**Read first:** `CLAUDE.md` → `BLUEPRINT-schools-and-donate.md` → `docs/skills/school-cards/SKILL.md` → `html/data/schools.json`

Companion to `BLUEPRINT-schools-and-donate.md`. That one built the Schools page from
`schools.json`. This one keeps `schools.json` fed by the 15 school founders themselves,
on a termly cycle, without any of them touching git, JSON, or a text editor.

---

## 0. Confirmed decisions (Saran, 2026-08-12)

| Topic | Decision |
|---|---|
| Where photos/videos render | **Per-school detail page** — `/en/schools/<slug>.html` + `/ta/` mirror, generated from JSON. Card links here; TTKP becomes a secondary link on the detail page |
| Auth model | **Zero-credential.** No GCP project, no service account, no OAuth token, no secret in `.env` |
| Photo intake | **Per-school private Drive folder** (primary) **+ form file-upload** (fallback). Both feed one staging dir |
| Photo privacy | **No school can see another school's photos.** Nothing is ever link-public |
| Cadence | **Termly, 3x/year** (June / October / February) with automated non-responder chasing |
| Approval | Script never auto-commits. Saran reviews a diff report, then applies |
| Google account | **Shared Drive `ThaiThamizh_Palli_Media`** on `ief-global.org` (id `0AMZ2zZspdLQcUk9PVA`), Saran's personal account added as Content Manager. Named for ThaiThamizh Palli, who own the schools; IEF supports them. Form owned by `admin@ief-global.org` |
| Perur | Ships as a **stub** — folder, form dropdown entry, and card all exist. Saran gets the contact from TTKP and sends the link by hand. No school left out |

## 1. The conflict, and how it resolves

Saran's constraint: keep it credential-free *and* keep each school's photos private from
the other 14. Those pull against each other. A folder or file readable without
credentials is readable by anyone holding the URL.

The zero-credential design in the original options assumed the form's "File responses"
folder gets set to *anyone with link can view*. That would have made all 15 schools'
photos readable by any founder who thought to look. Wrong for photos of children.

The fix is that the **pull doesn't need to be an HTTP GET.** Saran already has full
access to his own Drive through a signed-in browser. One right-click → Download zips
the entire tree. So:

- **Photos** move by manual zip download, once per term, ~30 seconds. Nothing is shared publicly, ever.
- **Numbers, links, video URLs** move by published CSV, fully automated. That CSV is scoped to only the fields that are already destined for the public website (see §4.3), so publishing it leaks nothing.

Attribution comes from the **folder name**, not from a filename. Founders can upload
`IMG_2094.jpg` and `whatsapp-image-final(2).jpeg` and it still works, because the folder
they uploaded into is `03-kundrathur/`. No naming convention is ever asked of a founder.
That's deliberate: any scheme that depends on 15 non-technical people following a
filename rule will break in cycle one.

## 2. Architecture

```
   FOUNDERS                        SARAN                       REPO / SITE
   ────────                        ─────                       ───────────

   prefilled form link ─┐
   (email + WhatsApp)   │
                        ▼
              Google Form (Tamil-first)
                        │
          ┌─────────────┴──────────────┐
          │                            │
     numbers, social,            photos (fallback)
     website, video URLs               │
          │                            │
          ▼                            ▼
   Responses Sheet              _form-uploads/
   └─ public_export tab         (inside the tree below)
      published as CSV ──────────────────────────┐
          │  (no PII, no file IDs)               │
          │                                      │
   private Drive folder per school               │
   IEF Schools Media/                            │
   ├── 01-medavakkam/   ← shared with that       │
   ├── 02-ambattur/        school ONLY           │
   ├── ...                                       │
   └── _form-uploads/                            │
          │                                      │
          │ right-click → Download (zip)         │
          ▼                                      ▼
   _incoming/<term>.zip ──────► tools/sync_schools.py ◄── html/data/schools.json
                                       │
                          ┌────────────┴────────────┐
                          ▼                         ▼
              _incoming/report-<term>.md      (--apply)
              (diff + warnings, human read)   schools.json + webp assets
                          │                         │
                     Saran approves ────────────────┘
                                                    │
                                     compile_site.py → dist/ → develop → main
```

Two moving parts are new: a Google Form plus Drive tree (built once), and
`tools/sync_schools.py` (the only thing that runs every term).

## 3. What founders can and cannot change

The form never asks for anything already settled. Founders shouldn't have to retype
their school's name three times a year, and we don't want a typo in a 1991 founding
date reaching production.

**Frozen — the sync script refuses to write these, even if a row contains them:**

`slug`, `name_ta`, `name_en`, `place_ta`, `place_en`, `address_ta`, `address_en`,
`year_started`, `chairman_ta`, `chairman_en`, `founder_ta`, `founder_en`,
`donate.ref`, `ttkp_url`, `phone`, `email`

Corrections to any of these go through a free-text "something wrong above?" field, land
in the report, and Saran edits by hand. That's the right amount of friction for facts
that rarely change and matter when they do.

**Founder-updatable:**

| Field | Type | Notes |
|---|---|---|
| `students.boys` / `.girls` | int | `total` is computed, never asked |
| `staff.teachers` / `.part_time` / `.support` | int | `total` computed. Card renders teachers + support; `part_time` collected but not rendered |
| `social.youtube` / `.facebook` / `.instagram` | URL | host-allowlisted |
| `website` | URL | **new field** — school's own site, separate from `ttkp_url` |
| `videos[]` | up to 3 YouTube URLs | **new** — stored as 11-char IDs |
| gallery photos | up to 10 images | **new** — via Drive folder or form upload |

Blank means "leave unchanged." Every data field is optional. A founder who only has a
new YouTube link submits one field and nothing else moves. Partial updates are the
normal case, not an edge case.

## 4. Google-side structures (built once)

### 4.1 Drive tree

**Built 2026-08-13.** All 15 folders exist, each holding one Tamil instruction doc named
`00 இதை முதலில் படிக்கவும்`. Folder IDs are in `tools/drive_folders.json`. Still to do:
share each folder with its school (manual, see §13).

Note for whoever edits these docs later: the Drive connector has **no update, rename, or
delete tool**. Changing the doc means creating 15 replacements and trashing the old 15
through the Drive UI. Get the wording right before generating them.

```
ThaiThamizh_Palli_Media/           ← Shared Drive, owned by IEF. NEVER shared outward.
├── 01-medavakkam/                 ← shared: Editor, medavakkam's contacts only
│   └── 00 இதை முதலில் படிக்கவும்    ← Tamil instructions (Google Doc). The "00"
│                                     prefix keeps it first in name-sorted view,
│                                     so it is the first thing a founder sees.
├── 02-ambattur/                   ← shared: Editor, ambattur's contacts only
├── 03-kundrathur/
├── 04-vallalar-nagar/
├── 05-vadakadu/
├── 06-mettur/
├── 07-pollachi/
├── 08-pallikaranai/
├── 09-perur/                      ← no contact on file yet, see §11
├── 10-perunjunai/
├── 11-thindivanam/
├── 12-puthuppattinam/
├── 13-sankarankovil/
├── 14-palladam/
├── 15-singanur/
└── _form-uploads/                 ← the Form's "File responses" folder, moved in here
```

The privacy guarantee is structural. Drive shares are per-node and don't walk upward: a
founder given a direct link to `03-kundrathur/` sees that folder and nothing else. They
can't reach the parent, can't enumerate siblings, can't guess their way across. Sharing
the parent would break this, so the parent stays unshared, permanently. Worth writing on
the folder description so a future-you doesn't undo it.

The numeric prefix keeps the folder list in the same order as the site and makes the
zip sort predictably. The script parses the slug after the first hyphen.

**Why both folders and form upload.** The folder is the primary path — it's the tool
founders already use for photos, it works from the Drive mobile app, and it gives Saran
an at-a-glance view of who has uploaded. The form's file question catches whoever finds
it easier to attach photos while filling the rest in. Both land in the same zip, so the
script doesn't care which was used.

### 4.2 The form

One form, not 15. Each founder gets a **prefilled link** that locks the school field to
their school, so misattribution is impossible. The generic link (dropdown, choose your
own school) is the one that goes in the WhatsApp group.

Prefill format, after the form is built:
`https://docs.google.com/forms/d/e/<FORM_ID>/viewform?usp=pp_url&entry.<SCHOOL_ENTRY_ID>=medavakkam`

Tamil-first, English underneath. These are Tamil-medium schools; a form in English gets
a worse response rate and a slower one.

**Section 1 — intro (no questions)**

> **தாய்த்தமிழ்ப் பள்ளிகள் — இணையதள விவரம் புதுப்பித்தல்**
>
> உங்கள் பள்ளியின் பக்கத்தை ief-global.org இல் புதுப்பிக்க இந்தப் படிவத்தை நிரப்புங்கள். 5 நிமிடம் போதும்.
>
> பள்ளியின் பெயர், முகவரி, தொடங்கிய ஆண்டு, நிறுவனர், பொறுப்பாளர் விவரங்கள் ஏற்கெனவே எங்களிடம் உள்ளன. அவற்றை மீண்டும் கேட்கவில்லை.
>
> தெரிந்த விவரங்களை மட்டும் நிரப்புங்கள். காலியாக விட்ட கேள்விகள் பழையபடியே இருக்கும்.
>
> *(Update your school's page on ief-global.org. Takes about 5 minutes. Fill in only what you know; anything you leave blank stays as it is.)*

**Section 2 — who and which school**

| # | Question (TA / EN) | Type | Req |
|---|---|---|---|
| 1 | பள்ளி / School | Dropdown, 15 entries `name_ta — place_ta` | ✅ (prefilled) |
| 2 | இதை நிரப்புபவர் பெயர் / Your name | Short text | ✅ |
| 3 | தொடர்பு எண் / Your phone | Short text | ✅ |

Q2 and Q3 exist only so Saran can call back on a doubtful entry. They never reach the
public CSV and never reach the website.

**Section 3 — மாணவர்கள் & பணியாளர்கள் / students and staff**

| # | Question | Type | Req |
|---|---|---|---|
| 4 | ஆண் மாணவர்கள் / Boys | Number, 0–5000 | ✗ |
| 5 | பெண் மாணவர்கள் / Girls | Number, 0–5000 | ✗ |
| 6 | ஆசிரியர்கள் / Teachers | Number, 0–500 | ✗ |
| 7 | பகுதிநேர ஆசிரியர்கள் / Part-time teachers | Number, 0–500 | ✗ |
| 8 | பிற பணியாளர்கள் / Support staff | Number, 0–500 | ✗ |

Totals are computed. Asking for them invites arithmetic that disagrees with the parts.

**Section 4 — இணைப்புகள் / links**

| # | Question | Type | Req |
|---|---|---|---|
| 9 | YouTube சேனல் இணைப்பு | Short text, URL validation | ✗ |
| 10 | Facebook பக்க இணைப்பு | Short text, URL | ✗ |
| 11 | Instagram இணைப்பு | Short text, URL | ✗ |
| 12 | பள்ளியின் சொந்த இணையதளம் / School's own website | Short text, URL | ✗ |
| 13–15 | இணையதளத்தில் காட்ட வேண்டிய YouTube காணொளிகள் (3 வரை) | 3 × short text, URL | ✗ |

Helper text on Q9: *"சேனலின் முகப்புப் பக்க இணைப்பை ஒட்டுங்கள்"* (paste the channel home
page link). Founders paste video links into channel fields constantly; the script
catches it, but the hint costs nothing.

**Section 5 — படங்கள் / photos**

Description block, shown above the upload:

> உங்கள் பள்ளிக்கென தனி Drive கோப்புறை உள்ளது. அதன் இணைப்பு உங்கள் மின்னஞ்சலில் உள்ளது. படங்களை அங்கே பதிவேற்றலாம், அல்லது கீழே இங்கேயே சேர்க்கலாம். இரண்டும் ஒன்றுதான்.
>
> உங்கள் பள்ளியின் கோப்புறையை வேறு எந்தப் பள்ளியும் பார்க்க முடியாது.
>
> *(Your school has its own Drive folder; the link is in your email. Upload there, or attach below. Either works. No other school can see your folder.)*

| # | Question | Type | Req |
|---|---|---|---|
| 16 | படங்கள் / Photos | File upload, images only, max 10 files, 10 MB each | ✗ |

**Section 6 — ஒப்புதல் / consent** ⚠️ this one is not optional

| # | Question | Type | Req |
|---|---|---|---|
| 17 | Checkbox, must be ticked | ✅ |

> இந்தப் படங்களை ief-global.org இணையதளத்திலும் அறக்கட்டளையின் சமூக ஊடகங்களிலும் வெளியிட பள்ளிக்கு உரிமை உண்டு. படங்களில் உள்ள மாணவர்களின் பெற்றோர்/பாதுகாவலரிடம் அனுமதி பெறப்பட்டுள்ளது. எந்த மாணவரின் முழுப் பெயரோ தனிப்பட்ட விவரமோ படத்தில் இல்லை.
>
> *(The school has the right to publish these photos on ief-global.org and IEF's social media. Guardian permission has been obtained for students appearing in them. No student's full name or personal details appear in any photo.)*

If this is unticked, the script drops that submission's photos and reports it. Text
fields still apply. See §8 on why this matters.

**Section 7 — திருத்தம் / corrections**

| # | Question | Type | Req |
|---|---|---|---|
| 18 | மேலே உள்ள விவரங்களில் ஏதேனும் தவறு இருந்தால் இங்கே எழுதுங்கள் (முகவரி மாற்றம், பொறுப்பாளர் மாற்றம், போன்றவை) | Paragraph | ✗ |

The escape hatch for frozen fields. Never auto-applied. Surfaces in the report, Saran
edits by hand.

**Form settings:** collect email addresses ON (needed to tie form-uploaded files back to
a school), limit to 1 response OFF (a founder should be able to resubmit and correct),
edit-after-submit ON, response receipt ON.

### 4.3 Responses sheet and the public CSV

The raw responses sheet has founder names, phone numbers, email addresses, and free-text
corrections. None of that gets published.

Add a second tab, `public_export`, that pulls only the publishable columns:

```
=QUERY('Form Responses 1'!A:R, "select A, C, E, F, G, H, I, J, K, L, M, N, O, P, R", 1)
```

(Exact column letters get fixed once the form is built.) The tab carries: timestamp,
school, the 5 counts, the 4 links, the 3 video URLs, the photo *filenames*, and the
consent flag. It excludes submitter name, phone, email, and the corrections free-text.

Then **File → Share → Publish to web → `public_export` → CSV**. Only that tab. The
resulting URL is unlisted-but-public, and everything on it is already headed for the
public website, so there's nothing to leak.

Note the photo column carries filenames only, not Drive URLs. Publishing file IDs would
be harmless (the files aren't shared, so an ID gets a 403) but there's no reason to.

## 5. `tools/sync_schools.py` — the only recurring moving part

```
python tools/sync_schools.py --term 2026-fall --zip _incoming/2026-fall.zip [--apply]
```

CSV URL lives in `tools/sync_config.json` (committed; it's a public URL, not a secret).
Default run is **dry**: it reads, validates, and writes a report. `--apply` is the only
thing that mutates `schools.json` or writes images.

**Steps**

1. **Fetch CSV**, parse, keep the **latest row per school** by timestamp. Older rows are the audit trail, ignored for output.
2. **Unzip** into `_incoming/<term>/` (gitignored). Walk `NN-<slug>/` folders and `_form-uploads/`.
3. **Validate** every field (§5.1). Reject bad values individually; one bad cell never kills a whole row.
4. **Match photos to schools.** Folder name wins. For `_form-uploads/`, match the filename against the CSV `photo_filenames` column; on a tie, disambiguate by the ` - <email>` suffix Google appends. Anything unmatched goes to `_incoming/<term>/_unmatched/` and gets listed in the report.
5. **Process images** (§5.2).
6. **Compute the diff** against current `schools.json`.
7. **Write `_incoming/report-<term>.md`** — per school: what changed, old → new, warnings, photo count, what's still missing. Plus a chase list of non-responders.
8. `--apply` only: back up `schools.json` → `schools.json.bak-<term>`, write the new JSON, write webp assets, re-validate the JSON parses and the record count is still 15.

Exit codes: `0` clean, `1` applied with warnings, `2` validation errors present (never
auto-applies), `3` fetch/unzip failure.

### 5.1 Validation rules

This is a **trust boundary**. Data from 15 outside contributors now renders on a public
501(c)(3) site. Treat every cell as hostile until proven otherwise.

- **Slug** must exist in `schools.json`. Unknown → reject row, report it.
- **Ints:** parse strictly, reject non-numeric and negatives. Ranges: students 0–5000, staff 0–500.
- **Sanity guard:** any count changing by more than 50%, or a school reporting 0 students, becomes a **warning that blocks `--apply` for that field** until Saran confirms. A dropped digit in a student count is the most likely real-world error.
- **URLs:** `https` only. Host allowlist per field. YouTube: `youtube.com`, `www.youtube.com`, `m.youtube.com`, `youtu.be`. Facebook: `facebook.com`, `www.facebook.com`, `fb.com`. Instagram: `instagram.com`, `www.instagram.com`. Website: any host, but reject known shorteners (`bit.ly`, `tinyurl`, `t.co`, …) and reject anything that isn't a bare `https://host/path`.
- **Video IDs:** extract the 11-char ID with a strict regex from `watch?v=`, `youtu.be/`, or `/shorts/`. Anything else → reject. Store the ID, never the raw URL.
- **Text:** strip tags, then reject the value outright if `<`, `>`, `javascript:`, or `data:` survive. Cap at 200 chars.
- **Frozen fields:** the writer asserts none of the §3 frozen keys appear in its change set. If one does, that's a code bug — crash loudly rather than write it.

### 5.2 Image pipeline

Per accepted photo, in order:

1. Sniff magic bytes; if it isn't a real JPEG/PNG/HEIC/WebP, drop it.
2. Open with Pillow. Reject anything over 50 megapixels (decompression-bomb guard).
3. Auto-rotate from EXIF orientation, **then strip EXIF entirely.** Phone photos of a school full of children carry GPS coordinates. Publishing those is not acceptable, and it's silent unless you strip it on purpose.
4. Re-encode (never pass the original through):
   - hero → `html/assets/schools/<slug>.webp`, 1200w, q80 — the existing flat path, so the card keeps working with zero changes
   - gallery → `html/assets/schools/<slug>/g01.webp` … `g10.webp`, 1600w, q80
   - thumbs → `html/assets/schools/<slug>/g01-t.webp` … , 480w, q75
5. Cap at 10 gallery images; extras reported, not silently dropped.
6. Hero selection: keep the existing hero unless the founder uploaded something, in which case the first photo by filename order becomes the hero and the old one moves into the gallery.

YouTube thumbnails download once at sync time to `html/assets/schools/<slug>/v01.webp`.
Serving them locally avoids a third-party request from every visitor and keeps the
detail page fast.

### 5.3 `schools.json` schema additions

```jsonc
{
  "slug": "medavakkam",
  // ... all existing fields unchanged ...
  "website": null,                          // NEW — school's own site
  "social": { "youtube": null, "facebook": null, "instagram": null },
  "videos": [                               // NEW
    { "id": "dQw4w9WgXcQ", "title_ta": null, "title_en": null }
  ],
  "gallery": [                              // NEW
    { "file": "g01.webp", "caption_ta": null, "caption_en": null }
  ],
  "updated": {                              // NEW — audit
    "data": "2026-10-14",
    "photos": "2026-10-14",
    "term": "2026-fall"
  }
}
```

`_meta` gains `schema_version: 2`, `last_sync`, and `frozen_fields` (the §3 list, so the
rule lives in data rather than only in code).

Add `html/data/schools.schema.json` and validate on every build. Cheap insurance now
that the file has outside authors.

## 6. Per-school detail pages

Approved in §0. Each school gets `/en/schools/<slug>.html` and `/ta/schools/<slug>.html`,
generated the same way the cards are.

**Build changes to `compile_site.py`:**

- Convert the hardcoded page list to a loop over a `PAGES` constant. The original blueprint already wanted this (§1.3 there); going from 8 pages to 38 makes it mandatory.
- New templates `html/parts/school-page-en.html` / `school-page-ta.html`, same `{{field}}` / `{{#field}}…{{/field}}` mini-syntax already in `_render_school_card`.
- New pass: loop `schools.json` × 2 languages → write into `dist/<lang>/schools/`.

**Page contents:** hero photo, name, place linking to Maps, address, the stats row,
founder/correspondent/phone/email, gallery grid with an Alpine lightbox matching the
existing gallery UX, video facades (poster image, click to load the iframe, so no
YouTube JS on load), social row, donate button carrying `client_reference_id`, links out
to the TTKP page and the school's own site, and a back link to `/schools`.

**Card change:** the whole-card link retargets from `ttkp_url` to the detail page. TTKP
moves onto the detail page as a secondary link. This also fixes an existing quirk where
a school with a null `ttkp_url` (Perur) has no clickable card at all.

**SEO, which is most of the reason to do this:** per-page title and description, OG
image set to the hero, `hreflang` EN↔TA pairs, canonical, and JSON-LD `School` per page.
`sitemap.xml` grows by 30 URLs. 15 schools currently share one page's worth of search
surface; after this they each have their own.

⚠️ **Astro trigger, flagged not recommended.** `BLUEPRINT-schools-and-donate.md` §Phase D
sets three adopt-triggers: page count above ~15, a third JSON-driven content type, or
per-school detail pages approved. This decision trips two of them, and page count goes
8 → 38. That doesn't mean migrate. It means **write `docs/ADR-001-astro.md` before Phase B
rather than after**, so the call is made deliberately instead of by accumulation.

## 7. Outreach

### 7.1 Founder email

`tools/schools_outreach.py --term 2026-fall` generates 15 prefilled links and 15 Gmail
drafts, one per school, each carrying that school's form link and Drive folder link.
**Drafts only.** Saran reviews and sends. Nothing goes out automatically.

Draft copy (Tamil body, English below it — flag for native review before first send):

> **பொருள்: உங்கள் பள்ளியின் இணையதளப் பக்கத்தைப் புதுப்பிக்க — 5 நிமிடம்**
>
> வணக்கம் [பெயர்],
>
> ief-global.org இல் உங்கள் பள்ளிக்கென ஒரு பக்கம் உள்ளது. மாணவர் எண்ணிக்கை, ஆசிரியர் விவரம், படங்கள் எல்லாம் அங்கே தெரியும். இப்போது உள்ள விவரங்கள் சில பழையவை.
>
> புதுப்பிக்க இரண்டே வேலை:
>
> 1. இந்தப் படிவத்தை நிரப்புங்கள் — [FORM LINK]
> 2. பள்ளியின் புதிய படங்களை உங்கள் Drive கோப்புறையில் சேர்க்குங்கள் — [FOLDER LINK]
>
> அந்தக் கோப்புறை உங்கள் பள்ளிக்கு மட்டும். வேறு எந்தப் பள்ளியும் பார்க்க முடியாது.
>
> பெயர், முகவரி, தொடங்கிய ஆண்டு எல்லாம் ஏற்கெனவே எங்களிடம் உள்ளன. அவற்றை மீண்டும் கேட்கவில்லை.
>
> [DATE] க்குள் அனுப்பினால் நல்லது. ஏதேனும் சந்தேகம் இருந்தால் என்னை நேரடியாகக் கூப்பிடுங்கள்.
>
> நன்றி,
> சரவணன்
> International Educational Foundation

### 7.2 WhatsApp group message

One message, generic form link (founders pick their school from the dropdown), plus a
note that folder links went out by email.

> தாய்த்தமிழ்ப் பள்ளி நண்பர்களே,
>
> ief-global.org இல் உங்கள் பள்ளியின் பக்கத்தைப் புதுப்பிக்கிறோம். மாணவர் எண்ணிக்கை, ஆசிரியர் விவரம், YouTube / Facebook இணைப்புகள், புதிய படங்கள் — இவை மட்டும் தேவை.
>
> படிவம்: [GENERIC FORM LINK] (உங்கள் பள்ளியைப் பட்டியலில் தேர்வு செய்யுங்கள்)
>
> படங்களுக்கு உங்கள் பள்ளியின் தனி Drive கோப்புறை இணைப்பு மின்னஞ்சலில் அனுப்பியுள்ளேன். அது உங்கள் பள்ளிக்கு மட்டும்.
>
> [DATE] க்குள் அனுப்புங்கள். 5 நிமிடம் போதும்.

### 7.3 Automated chasing

A scheduled task on day 10 and day 20 of each window reads the published CSV, compares
against the 15 slugs, and drafts a short Tamil nudge to whoever hasn't submitted. Again:
drafts, Saran sends. It also posts the current response count so he knows whether to
work the phone.

## 8. Security and compliance

### 8.1 ⚠️ P0 — the card generator does not escape anything

`_render_school_card` (compile_site.py:131) substitutes raw values straight into HTML:

```python
html = re.sub(r"\{\{(\w+)\}\}",
              lambda m: "" if fields.get(m.group(1)) is None else str(fields.get(m.group(1))),
              html)
```

Today that's safe, because `schools.json` is hand-curated by one person. The moment a
founder's form response feeds it, it's a stored-XSS path onto a live 501(c)(3) site. A
`"` in a school name breaks out of `alt="…"` and `aria-label="…"`; a crafted `social.youtube`
value lands unescaped inside `href="…"`.

**Must be fixed before the first sync runs, not after:**

- `html.escape(value, quote=True)` for every text substitution
- URL fields validated (scheme + host, per §5.1) and then escaped before they reach an `href`
- same rules in the new detail-page template from day one

Defence in depth: §5.1 validation should already reject these at the door. Fix both
layers anyway. Input validation and output encoding fail in different ways.

### 8.2 Photos of children

The single biggest real-world risk here, well above anything technical.

- **Consent is a required checkbox** (§4.2 §6). Unticked → photos dropped, reported.
- **EXIF stripped on every image** (§5.2 step 3). GPS in a photo of a school full of children is the failure mode people forget.
- **No student names** anywhere in captions or filenames. Captions stay Saran-authored; the form never collects a caption.
- Consider a takedown line on the detail page: one email address, photos removed on request, no questions asked. Cheap, and it's what a careful nonprofit does.

Not legal advice. Worth 20 minutes with someone who knows Indian school-photo norms and
US nonprofit practice before the first batch goes live.

### 8.3 Data already public

The cards already publish each school's `phone` and `email`. That predates this design,
but the outreach email is a natural moment to confirm each founder is fine with it.
See §11.

## 9. The termly loop

| Day | Who | What |
|---|---|---|
| 0 | Saran (Claude Code) | `schools_outreach.py --term 2026-fall` → 15 Gmail drafts + WhatsApp text. Review, send, post |
| 10 | scheduled task | Non-responder list + nudge drafts |
| 20 | scheduled task | Second nudge; phone-call list for the stubborn |
| 25 | Saran | Right-click `IEF Schools Media` → Download. Drop the zip in `_incoming/` |
| 25 | Saran (Claude Code) | `sync_schools.py --term 2026-fall --zip …` → read `report-2026-fall.md` |
| 25 | Saran | Approve, or fix flagged values by hand |
| 25 | Saran (Claude Code) | `--apply` → build → preview :8080 → commit `develop` → validate preview → promote `main` → fast-forward `develop` |

Steps 1 and 4 are the only manual ones, and step 4 is a right-click.

## 10. Failure modes

| What breaks | Blast radius | Handling |
|---|---|---|
| Founder types 6 instead of 60 students | Wrong number live | >50% change blocks `--apply` for that field, warns in report |
| Founder pastes a video link into the channel field | Broken social icon | Host + path validation rejects, reports |
| Photo with GPS EXIF | Location of a school with children published | EXIF stripped unconditionally |
| Hostile string in a text field | Stored XSS on production | §8.1 escaping + §5.1 rejection |
| Two founders submit for the same school | Ambiguity | Latest timestamp wins; earlier rows kept as audit |
| Someone shares their folder link onward | A stranger uploads to one school's folder | Blast radius is one school. Saran reviews every photo in the report before `--apply`. Re-share the folder to rotate the link |
| Parent Drive folder accidentally shared | All 15 schools exposed to each other | Written on the folder description; add to the §9 checklist. This is the one to be careful about |
| Published CSV URL leaks | Public data becomes public | No PII on that tab by construction |
| Sync writes garbage | `schools.json` corrupted | `schools.json.bak-<term>` written before every apply; file is in git; revert commit + rebuild |
| Google Forms changes its export format | Sync breaks | Dry run is the default; failure is loud and blocks nothing on the live site |

**Rollback for a bad deploy:** `git revert` the sync commit, `python html/compile_site.py`,
push. The site is static, so rollback is a rebuild. Images are additive and harmless if
orphaned; the previous JSON stops referencing them.

## 11. Open items for Saran

1. ~~Perur~~ **Resolved 2026-08-12:** ships as a full stub. It gets Drive folder `09-perur/` and a dropdown entry like every other school. Only the outreach is manual until Saran has an email for them.
2. **Native Tamil review** of the form copy, the consent wording, and both outreach drafts before the first send. The consent text especially: it needs to be legally meaningful *and* readable by a school correspondent.
3. **Consent for existing photos.** The 14 photos already live came from TTKP. §0 of the original blueprint says written OK was obtained. Worth confirming it covers photos of students specifically.
4. **Phone and email on public cards** — confirm with each founder in the first outreach email. Easy to include, awkward to retrofit.
5. **Which term to start.** October 2026 is the next natural window; June is past.
6. **Takedown line** on detail pages — yes or no, and which address.
7. ~~Who owns the Drive tree~~ **Resolved 2026-08-12:** Shared Drive on `ief-global.org`. Storage belongs to the org rather than to whoever uploads, so the personal account's quota is never touched and there is no bus factor. See §13.

## 12. Build order

| Phase | Work | Estimate |
|---|---|---|
| **0** | Fix `_render_school_card` escaping (§8.1). Independent of everything else, ship it now | 1 hour |
| **1** | Schema v2 + `schools.schema.json`; `website`, `videos`, `gallery`, `updated` fields added as nulls | 2 hours |
| **2** | Per-school detail pages + `PAGES` loop refactor + card retarget + SEO/JSON-LD/sitemap | 1 day |
| **3** | Build the Google Form, the 15-folder Drive tree, and the `public_export` tab | 2 hours, mostly clicking |
| **4** | `tools/sync_schools.py` — CSV parse, validation, image pipeline, diff report | 1 day |
| **5** | `tools/schools_outreach.py` + prefilled links + Gmail drafts + reminder scheduled task | 3 hours |
| **6** | Dry run against 2 test submissions, then first real cycle | 0.5 day |
| **later** | `docs/ADR-001-astro.md` (§6) | 0.5 day |

Phases 0–2 are useful on their own even if the intake never ships: the escaping fix is a
live bug, and the detail pages are the SEO win. Phases 3–5 are the automation.

Order matters in one place: **phase 0 before phase 4.** Never point outside contributors
at an unescaped template.

## 13. Google account setup (decided 2026-08-12)

Everything lives on `ief-global.org` from day one. No transit through the personal
account, because copying a Drive tree between accounts changes every file ID, and that
breaks the 15 folder links, the form URL, all 15 prefilled links, and the form's link to
its own file-responses folder. Fifteen founders get one clean set of links, once.

**Saran does these four (I have no tool that can):**

1. As `admin@ief-global.org` → drive.google.com → **Shared drives** → **New** → `IEF Schools Media`.
2. Admin console → Apps → Google Workspace → Drive and Docs → Sharing settings → allow **members outside the organisation** on shared drives.
3. In the Shared Drive → **Manage members** → add `asaravanan75@gmail.com` as **Content manager**. Enough to create folders and files, not enough to change drive settings.
4. Be signed into Chrome as `admin@ief-global.org` when we build the form.

**Then I can:** create the 15 numbered folders and their Tamil readme files, and build the
form in Chrome.

**Still manual, permanently:** sharing each of the 15 folders with its school. The Drive
connector exposes `get_file_permissions` (read) but no setter, so there is no tool that
can grant access. Given these are folders of photographs of children, a human granting
each one deliberately is the right outcome anyway.

### Two settings that will silently break things

- **Form → Settings → Responses → "Restrict to users in ief-global.org" must be OFF.** All 15 founders are external Gmail users. Left on, every one of them hits a wall and nobody can submit. This is the single most likely thing to go wrong.
- **The Shared Drive's parent folder is never shared with anyone outside IEF.** Per-school folders are shared individually. Sharing the parent collapses the whole privacy model in one click. Put it in the folder description.

### Drive connector behaviour (tested 2026-08-13)

The connector has a split personality on Shared Drives, worth knowing before anyone
debugs it again:

- **`search_files` cannot see Shared Drive content.** `title contains 'ThaiThamizh'`, `sharedWithMe = true`, and even a bare `mimeType = folder` all return empty. The API needs `includeItemsFromAllDrives` and the connector does not set it.
- **`create_file` works fine, as long as `parentId` is explicit.** All 15 folders and 15 docs were created this way.

So: never rely on search to find anything in this Shared Drive. Keep IDs in
`tools/drive_folders.json` and address files by ID. That file is the index the connector
can't give us.

Also confirmed: files created by the *personal* account inside the Shared Drive are owned
by IEF, not by the creator. That is the whole reason for using a Shared Drive rather than
a shared folder, and it means routine work can run from either account without touching
anyone's personal quota.

### Still manual

Sharing each of the 15 folders with its school. The connector exposes
`get_file_permissions` (read) and no setter, so no tool can grant access. For folders of
photographs of children, a human granting each one deliberately is the right outcome.

## 14. Form build log (2026-08-13)

**Form:** `1NQL69DvuSw4baSqBBK8Mh4Lse85x-ojyFVhdFkJG2hA`
`https://docs.google.com/forms/d/1NQL69DvuSw4baSqBBK8Mh4Lse85x-ojyFVhdFkJG2hA/edit`

**Owner:** `admin@ief-global.org` (My Drive, NOT the Shared Drive). Shared as Editor with
`asaravanan75@gmail.com`.

### ⚠️ Google blocks file upload on forms stored in a Shared Drive

This is the one that cost us. Create a form inside a Shared Drive and the **File upload**
question type is greyed out in the type menu. No error, no explanation, and nothing in
Google's docs says so up front. It only shows when you open the menu.

Moving the form to the owner's My Drive re-enables it immediately. Confirmed both ways.

The move prompts *"Make yourself the new owner? Everyone who can see
ThaiThamizh_Palli_Media will lose access unless this item is shared directly with them."*
So the form left Shared-Drive ownership and became a file owned by `admin@ief-global.org`.
Storage still comes from the IEF Workspace pool, so no personal quota is touched.

**Decided (Saran, 2026-08-13):** keep the form in My Drive and keep photo upload. The cost
is durability, since a Shared Drive survives any single account and an admin-owned file
does not. Mitigation: **put the responses spreadsheet in the Shared Drive** when it is
created, so the actual data has the durable home even if the form does not.

### Progress

- [x] Form created, Tamil title + intro description, file renamed to match
- [x] **All 18 questions built and verified** (see table below)
- [x] Audience: Responder view = **Anyone with the link**. It was `Restricted` by default, which would have blocked all 15 founders. In the current Forms UI this lives in the **Share dialog**, not under Settings
- [x] Settings: collect email = **Verified**, response editing ON, limit-1-response OFF, upload cap raised **1 GB → 100 GB**
- [ ] **Publish** the form (deliberately left for Saran; the form does not accept responses until then)
- [x] Responses sheet created, `public_export` tab built and column mapping verified, sheet moved **into the Shared Drive**
- [x] Support-staff question removed then **restored** (Saran, 2026-08-13). Form asks all three: teachers, part-time, support. Card renders **teachers + support**; part-time is collected but not shown until the first round of responses says whether it is worth surfacing
- [ ] Capture the 15 prefill entry IDs into `tools/drive_folders.json`

| # | Question | Type | Req |
|---|---|---|---|
| 1 | பள்ளி / School | Dropdown, 15 schools in site order | ✅ |
| 2 | இதை நிரப்புபவர் பெயர் / Your name | Short answer | ✅ |
| 3 | தொடர்பு எண் / Your phone | Short answer | ✅ |
| 4 | ஆண் மாணவர்கள் / Boys | Short answer, Number → Whole number | ✗ |
| 5 | பெண் மாணவியர்கள் / Girls | Short answer, Whole number | ✗ |
| 6 | ஆசிரியர்கள் / Teachers | Short answer, Whole number | ✗ |
| 7 | பகுதிநேர ஆசிரியர்கள் / Part-time teachers | Short answer, Whole number | ✗ |
| 8 | பிற பணியாளர்கள் / Support staff | Short answer, Whole number | ✗ |
| 9 | YouTube சேனல் இணைப்பு | Short answer, Text → URL | ✗ |
| 10 | Facebook பக்க இணைப்பு | Short answer, URL | ✗ |
| 11 | Instagram இணைப்பு | Short answer, URL | ✗ |
| 12 | பள்ளியின் சொந்த இணையதளம் | Short answer, URL | ✗ |
| 13–15 | காணொளி 1–3 / Video 1–3 | Short answer, URL | ✗ |
| 16 | படங்கள் / Photos | File upload, Image only, max 10 files, 10 MB each | ✗ |
| 17 | ஒப்புதல் / Consent | Checkboxes, single option | ✅ |
| 18 | corrections free text | Paragraph | ✗ |

### Deliberately not done

- **Section header blocks.** The blueprint sketched 4 grouping headers. Skipped to keep the build tractable; 18 clearly-titled questions on one page reads fine for a 5-minute form. Add later with the `Tt` button if founders find it long.
- **Custom Tamil validation error text.** Google's default message is shown instead. Two attempts to set it silently failed to persist; not worth more UI wrestling.
- **Q5 wording:** `மாணவியர்கள்` is a double plural (`மாணவியர்` is stricter). Kept for symmetry with Q4 `மாணவர்கள்`. Worth a native-speaker call.

### Two traps when typing into the Forms editor

1. **Never hand-encode Tamil as `\u` escapes.** A mangled escape silently produced
   `தீர்ப்புரியும்` in place of the founder/chairman wording, and it looks like valid Tamil.
   Type literal UTF-8 and read back the tool's echo every time.
2. **Options typed across two batches concatenate.** A batch that does not end with Return
   leaves the cursor mid-option, so the next batch's first line joins onto it. That merged
   `பள்ளிக்கரணை, சென்னை` and `பேரூர், கோவை` into one option and silently lost Perur. Both
   fixed. End every option batch with Return, and count the options afterwards.

## 15. Responses sheet (built 2026-08-13)

**Sheet:** `1A5stCzPlztiU8Prbj6B7U0LnZLShEk9-K4pkk42-CQI`, living in the Shared Drive, so
the actual data is org-owned even though the form is not.

Two tabs:

- **`Form Responses 1`** — raw, written by Forms. Holds submitter email, name and phone. Never leaves the Shared Drive.
- **`public_export`** — row 1 is 15 stable English keys (`timestamp, school, boys, girls, teachers, part_time, youtube, facebook, instagram, website, video1, video2, video3, photos, consent`), and `A2` holds:

```
=QUERY('Form Responses 1'!A2:T, "select A, C, F, G, H, I, T, J, K, L, M, N, O, P, Q, R", 0)
```

English keys rather than the Tamil question text on purpose: Saran rewords the Tamil
freely, and the sync script must not break when he does. The QUERY selects by **column
letter**, which only shifts when questions are added, removed or reordered.

> **If you add, remove or reorder a question, re-check that select list.**

This is not theoretical. Restoring the support-staff question proved the sharp edge:
**Forms appends a new question's column at the FAR END of the sheet, not at the question's
position in the form.** Support staff is the 7th question but landed in column **T**, after
the corrections free-text. The select list is therefore `A, C, F, G, H, I, T, J, …` and
looks wrong until you know why. Had it been left as-is, the column would simply have been
missing from the export, silently.

So after any question change: re-dump row 1, find where the new column actually landed,
and rebuild the select list. Verify by running the same select over `A1:T` and reading
the headers back.

Column mapping was verified before any data existed by running the same select over row 1
and reading back the headers: Timestamp, School, Boys, Girls, Teachers, Part-time,
YouTube, Facebook… with email, name, phone and the corrections free-text correctly absent.

### ⚠️ Shared Drive blocks Publish-to-web too

Same shape as the file-upload restriction. With the sheet in the Shared Drive,
**File → Share → Publish to web is greyed out**. Moved it back to My Drive and the option
went live again, so it is the location, not an org policy. Confirmed both directions.

**Decided (Saran, 2026-08-13):** keep the sheet in the Shared Drive and **drop the
published CSV entirely**. Each term he does `File → Download → Comma-separated values` on
the `public_export` tab, in the same sitting as the photo-zip download.

This is a real change to §5: the sync script no longer fetches a URL. It takes two local
files, a CSV and a zip. Nothing about this pipeline is ever published, which is a better
outcome than the original design and costs one extra click per term.

Consequence: the termly pull cannot run unattended on a schedule. Given it needs Saran's
review before `--apply` anyway (§5, §9), that was never really automatic.

### Also worth knowing

- The form's **`படங்கள் / Photos (File responses)` folder was auto-created in admin's My Drive**, not the Shared Drive, because it follows the form. Photos uploaded through the form land there; photos uploaded to the 15 per-school folders land in the Shared Drive. The sync must read both.
- ~~Video question wording~~ **Resolved 2026-08-13:** Saran narrowed it back to *"(YouTube இணைப்பு)"*, so the YouTube-only validator in §5.1 stands. Do not widen the scope now.
