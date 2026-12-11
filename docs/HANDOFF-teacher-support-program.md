# HANDOFF: Programs tab, Teacher Support Grant page, and Teacher Grant form

> **For Claude Code.** This file hands off planning work done in a separate Claude session (Oct 21–24, 2026).
> Read the repo's `CLAUDE.md`, `WORKFLOW.md` and `docs/BLUEPRINT-schools-data-refresh.md` first. Where they conflict with this file, the repo files win.
> Owner: Saran (IEF President). This file lives at `docs/HANDOFF-teacher-support-program.md`.
> **Revision 2 (2026-10-24):** this adds Saran's answers (section 2), the school list and data plan for the page (sections 5–6), and a new **Teacher Grant form** spec (section 8).

---

## 1. The ask

There are 3 jobs:

1. **Programs section on ief-global.org.** It holds this program and every future one.
2. **First program page:** IEF Teacher Support Grant Program 2026. A static page in English and Tamil. It **names the 15 schools** but **does not name any teacher**.
3. **A new Google Form, "Teacher Grant,"** that collects what IEF needs to pay each teacher and to keep its tax records. It's a **separate** form, linked from the end of the existing school update form, so a school head can finish both in one sitting.

---

## 2. Decisions (Saran, 2026-10-24)

| Topic | Decision |
|---|---|
| Which schools | **The same 15 schools already in `html/data/schools.json`.** |
| Name the schools on the program page | **Yes.** Each one links to its school detail page. |
| Name the teachers on the page | **No.** Show the schools and the number of teachers funded at each. Nothing more about the teachers. |
| Where teacher details are collected | A **separate "Teacher Grant" Google Form.** Don't add it to the existing school update form. |
| Who fills in the form | **The school head, once per teacher**, so up to 5 responses per school. |
| Who builds the form | **Claude Code**, following section 8. |
| Tamil-medium | Yes. These are Thaithamizh (Tamil-medium) schools, so the copy can say so. |

---

## 3. Status and gates

| Item | Status as of 2026-10-24 |
|---|---|
| Program design | Done. A 2-page brief went to the IEF Board. |
| Board approval | **Approved** (confirmed by Saran 2026-12-10). |
| CPA review | **Done.** W-8BEN declaration is enough; Form 990 reporting as planned; 7-year record keeping OK. Added: foreign-grant oversight (local CA audit, local management team, yearly report to the Board). |
| Website page | **Built 2026-12-11** on `develop` (Programs tab + EN/TA program page). Program runs Jan to Mar 2027; ₹20,000 per teacher in 2 payments; 5 teachers at every school. Awaiting Saran's review before `main`. |
| Teacher Grant form | Not started |

**Gates**

- **Website:** build it and push to `develop`, then check it on the preview. **Don't promote it to `main` until Saran confirms the Board has approved the program.**
- **Form:** build it, but **don't publish it** (don't let it accept responses) until Saran says so. This matches how the school form was handled.

---

## 4. Program facts (approved for public use)

| Item | Detail |
|---|---|
| Name | IEF Teacher Support Grant Program 2026 |
| What | A charitable grant to teachers at 15 small, private, Tamil-medium schools in Tamil Nadu, India |
| Amount | ₹10,000 per teacher per month for 2 months (₹20,000 per teacher in total) |
| Reach | Up to 75 teachers: up to 5 at each school |
| Schools | Private and **unaided** (they get no government aid) |
| Payment | Paid directly into each teacher's own bank account in India. No cash, and nothing passes through the school. |
| Nature | A **grant**, never "salary." IEF isn't the teacher's employer. The only condition is that the teacher keeps teaching at their school during the grant months. |
| Who decides | IEF chooses the schools. School heads nominate teachers. **IEF makes the final decision.** Donors give to the program as a whole and can't choose a teacher. |
| Checks | IEF screens each teacher against the US sanctions list. It collects a signed receipt after each payment, and the school head confirms each month that the teacher is still teaching. |
| Who runs it | International Educational Foundation, Inc., a US 501(c)(3) public charity founded in 2005 |

**Wording rules:** always say **"grant."** Never say "salary," "wages," "pay," or "training."

---

## 5. Never publish

- **Teacher names**, photos, addresses, phone numbers, emails, PAN, bank details, W-8BEN forms, dates of birth
- Anything that could identify a teacher (for example, "the 3rd-grade teacher at X")
- Internal material: the FCRA and Indian-law discussion, tax analysis, payment-control details, the US$ budget, and anything marked "CPA to confirm"
- Grant letters, receipt forms, and **anything from the Teacher Grant form or its responses sheet**

**What we do publish:** the school names and places (already public on the Schools page), and the **number** of teachers funded at each school.

---

## 6. What to build: website

Follow the repo's conventions. Below is a suggestion; confirm the URLs with Saran if they differ from the current page pattern.

1. **Programs index page:** `html/en/programs.html` + `html/ta/programs.html`, added to `PAGES` in `compile_site.py` (currently `["index.html", "gallery.html", "schools.html", "privacy.html", "terms.html"]`).
   - A short intro, then one card per program (title, one-line summary, status, link).
2. **Program page:** for example `html/en/programs/teacher-support-2026.html` + the `ta/` mirror. The content is in section 7.
3. **School list on the program page: build it from data. Don't type it by hand.**
   - Add a small data file, for example `html/data/programs.json`:
     ```json
     { "programs": [ { "slug": "teacher-support-2026",
                       "schools": [ { "school": "medavakkam", "teachers": 5 }, ... 15 entries ... ] } ] }
     ```
   - `compile_site.py` joins each `school` slug to `schools.json` for `name_en`/`name_ta` and `place_en`/`place_ta`, and links to `/<lang>/schools/<slug>.html`.
   - **Keep the escaping rules:** every value goes through `_html_escape`. An unknown slug is a **build error**, matching how a missing `SCHOOL_LABELS` key is a build error today.
   - Until the form data comes in and IEF approves the teachers, `teachers` can be `null`. The page then shows "up to 5." Saran fills in the real counts after approval. **Counts only, never names.**
   - The 15 slugs, in site order: `medavakkam, ambattur, kundrathur, vallalar-nagar, vadakadu, mettur, pollachi, pallikaranai, perur, perunjunai, thindivanam, puthuppattinam, sankarankovil, palladam, singanur`.
4. **Navigation:** add "Programs" / "திட்டங்கள்" to `html/parts/nav-en.html` and `nav-ta.html`, in both the desktop and mobile menus, and to the footer if it lists main pages.
5. **Sitemap:** the new pages should land in `sitemap.xml` the same way the existing pages do.
6. **Stack:** static HTML with the include-based parts, plus Tailwind and Alpine as already used. **No new frameworks.**

---

## 7. Program page content (English draft)

Check it against Saran's writing rules (`E:\COWORK\ABOUT ME\anti-ai-writing-style.md`) before publishing: no em dashes, short paragraphs, plain words, and none of the banned words. Saran wants **simple English, in complete sentences**. Items in `[brackets]` need Saran's input.

```
TITLE: Teacher Support Grant Program 2026

LEAD:
In [Month] and [Month] 2026, IEF is giving grants to up to 75 teachers at 15 small Tamil-medium schools in Tamil Nadu, India.
Each teacher receives ₹10,000 a month for 2 months, paid straight into their own bank account.

WHY WE'RE DOING THIS
Children learn best when they're taught in their own language. Many small Tamil-medium schools
can't pay their teachers enough to keep them. A short grant helps good teachers stay in the classroom.

THE GRANT AT A GLANCE
(table) Amount ₹10,000 per month · Length 2 months · Total ₹20,000 per teacher ·
Schools 15 private, unaided schools · Teachers up to 5 per school, 75 in total

THE SCHOOLS
(generated list: school name, place, number of teachers funded, link to the school's page)

WHO CAN RECEIVE A GRANT
A teacher can receive a grant if they teach at one of these 15 schools, live in India, and have a bank account in their own name.
Teachers at government or government-aided schools aren't eligible. Neither is anyone related to IEF's directors, officers, volunteers or donors.

HOW TEACHERS ARE CHOSEN
The head of each school nominates up to 5 teachers, and IEF makes the final decision.
Donors support the program as a whole. They don't choose who receives a grant.

HOW WE PAY
We send each grant directly to the teacher's own bank account in India. We never pay in cash,
and the money never passes through the school. IEF pays the transfer fees, so each teacher receives the full amount.

HOW WE MAKE SURE IT WORKS
Each teacher signs a receipt after every payment. The school head confirms each month that the teacher is still teaching.
We keep careful records, and we report the program to the IRS on IEF's annual Form 990.

YOUR PRIVACY
We don't publish the names or personal details of the teachers who receive grants.

[OPTIONAL: SUPPORT THIS PROGRAM: link to the existing donate modal, if Saran wants it]

Approved by the IEF Board of Directors on [date]. Questions: [contact email]
```

**Tamil (TA) version:** draft a natural Tamil translation (not a word-for-word one) and **mark it for review by a native Tamil speaker** before production. Use "மானியம்" for "grant" and "திட்டங்கள்" for "Programs." If you're unsure of a Tamil phrase, leave a `TODO(ta-review)` comment rather than guessing.

---

## 8. What to build: the "Teacher Grant" Google Form

### 8.1 Why a separate form

The existing school form (blueprint §4, form `1NQL69DvuSw4baSqBBK8Mh4Lse85x-ojyFVhdFkJG2hA`) runs **every term**, and its answers feed the **public** website. The teacher form runs **once**, and it collects **PAN and bank account numbers**. Keeping them apart means:

- bank data never sits in a sheet that has a `public_export` tab,
- school heads aren't asked for teacher details every term, and
- access to the bank data stays limited to the few people at IEF who need it.

### 8.2 Ownership, storage and access

| Item | Setting |
|---|---|
| Form owner | `admin@ief-global.org`, in **My Drive**. Google greys out file upload for forms stored in a Shared Drive (blueprint §14). |
| Responses sheet | A **new, separate** spreadsheet in admin's **My Drive**. Shared with **Saran only**, plus the IEF treasurer if Saran names one. **Not** in the `ThaiThamizh_Palli_Media` Shared Drive. |
| File-upload folder | Created automatically in admin's My Drive. **Never share it.** |
| Publishing | **Never** publish the sheet to the web, and never add a `public_export` tab. |
| Responder access | **Anyone with the link.** The school heads are external Gmail users, so don't restrict it to ief-global.org. |
| Collect email | Verified |
| Limit to 1 response | **OFF** (the head submits once per teacher) |
| Edit after submit | ON (lets the head fix a mistake) |
| Send responders a copy | **OFF**, so bank details aren't emailed around |
| Prefilled links | One per school, with the school dropdown prefilled, the same as the school form. Store the entry ID in `tools/drive_folders.json` (or a new `tools/teacher_form.json`). |

### 8.3 Questions (Tamil first, English underneath, like the school form)

**Intro text (no questions):** this form is for the IEF Teacher Support Grant. Fill it in once for each teacher you nominate, up to 5. **Do not upload an Aadhaar card.** IEF keeps these details private and never publishes them.

| # | Question (TA / EN) | Type and validation | Req |
|---|---|---|---|
| **School and submitter** | | | |
| 1 | பள்ளி / School | Dropdown, the same 15 entries and order as the school form (prefilled) | ✅ |
| 2 | தலைமை ஆசிரியர் பெயர் / Head's name | Short answer | ✅ |
| 3 | தலைமை ஆசிரியர் தொலைபேசி / Head's phone | Short answer | ✅ |
| 4 | ஆசிரியர் வரிசை எண் / Teacher number at this school | Dropdown 1–5 (helps catch duplicates) | ✅ |
| **Teacher** | | | |
| 5 | ஆசிரியரின் முழுப் பெயர் (PAN அட்டையில் உள்ளபடி, ஆங்கிலத்தில்) / Full name exactly as on the PAN card | Short answer | ✅ |
| 6 | ஆசிரியரின் பெயர் (தமிழில்) / Name in Tamil | Short answer (used only for the Tamil grant letter) | ✗ |
| 7 | வீட்டு முகவரி / Home address | Paragraph | ✅ |
| 8 | ஆசிரியர் தொலைபேசி / Teacher's phone | Short answer | ✅ |
| 9 | ஆசிரியர் மின்னஞ்சல் / Teacher's email | Short answer, email validation | ✗ |
| 10 | கற்பிக்கும் வகுப்பு / பாடம் / Class or subject taught | Short answer | ✅ |
| 11 | இப்பள்ளியில் சேர்ந்த ஆண்டு / Year joined this school | Short answer, whole number 1980–2026 | ✅ |
| 12 | முழுநேரம் / பகுதிநேரம் / Full-time or part-time | Multiple choice | ✅ |
| **Bank and PAN** | | | |
| 13 | கணக்கு வைத்திருப்பவர் பெயர் / Account holder name | Short answer. Must be the teacher's own account. | ✅ |
| 14 | வங்கிக் கணக்கு எண் / Account number | Short answer, regex `^[0-9]{9,18}$` | ✅ |
| 15 | கணக்கு எண்ணை மீண்டும் உள்ளிடவும் / Re-enter account number | Same regex. The sheet flags any mismatch (8.4). | ✅ |
| 16 | IFSC குறியீடு / IFSC code | Short answer, regex `^[A-Z]{4}0[A-Z0-9]{6}$` | ✅ |
| 17 | வங்கி மற்றும் கிளை / Bank and branch | Short answer | ✅ |
| 18 | PAN எண் / PAN number | Short answer, regex `^[A-Z]{5}[0-9]{4}[A-Z]$` | ✅ |
| **Documents** (file upload, 1 file each, image or PDF, 10 MB max) | | | |
| 19 | PAN அட்டை நகல் / PAN card copy | File upload | ✅ |
| 20 | வங்கிச் சான்று / Bank proof (cancelled cheque or the front page of the passbook) | File upload | ✅ |
| 21 | கையொப்பமிட்ட W-8BEN / Signed Form W-8BEN | File upload. **Helper text: fill in Part I and Part III only, leave Part II blank, and write the date as MM-DD-YYYY.** | ✅ |
| 22 | ஆசிரியரின் கையொப்பமிட்ட உறுதிமொழி / Teacher's signed declaration | File upload. A 1-page sheet IEF provides (8.5). | ✅ |
| **Head's confirmation** (one required checkbox each) | | | |
| 23 | இந்த ஆசிரியர் எங்கள் பள்ளியில் கற்பிக்கிறார் / This teacher teaches at our school | Checkbox | ✅ |
| 24 | எங்கள் பள்ளி தனியார் பள்ளி; அரசு உதவி பெறுவதில்லை / Our school is private and gets no government aid | Checkbox | ✅ |
| 25 | இந்த மானியத்தின் எந்தப் பகுதியையும் பள்ளி கேட்காது, ஏற்காது / The school will not ask for or take any part of this grant | Checkbox | ✅ |
| 26 | மேலே உள்ள விவரங்கள் உண்மையானவை / The details above are true | Checkbox | ✅ |

The Tamil wording above is a draft. **Get it checked by a native Tamil speaker** before the form is published.

### 8.4 Responses sheet: an internal tracker tab

Add a second tab, `tracker`, for IEF's own use. It is **never published**. Columns: school, teacher number, name, account-number match (formula: Q14 = Q15), IFSC format OK, **IEF approved (Y/N)**, approved by, approval date, OFAC check date, grant letter signed (Y/N), month 1 paid date and transfer reference, month 1 receipt (Y/N), month 2 paid date and transfer reference, month 2 receipt (Y/N), notes.

This tab is IEF's record for the IRS: name, address, amount, purpose, how each teacher was selected, and the no-relationship declaration. It also feeds the per-school `teachers` count in `programs.json`, as **counts only**.

Same trap as the school form (blueprint §15): **Forms adds a new question's column at the far end of the sheet.** So the tracker should look up columns **by header name**, not by letter.

### 8.5 Teacher declaration sheet (upload for Q22)

Make a 1-page bilingual PDF the head prints, the teacher signs, and the head uploads. Take the text from the "Teacher's acceptance" block of the grant letter in the working doc (link in section 10). It covers:

- the teacher is not related to anyone at IEF,
- the teacher is not a government servant or public servant,
- the teacher agrees that IEF may use their details to run the grant and keep its records, and
- the details given are true.

Put this PDF in admin's My Drive and link it in the form's intro text.

### 8.6 Link from the school form

In the existing school form, set the **confirmation message** to say (Tamil first, then English): "If your school is in the IEF Teacher Support Grant program, please fill in this form once for each teacher you nominate," followed by the Teacher Grant form link. Google Forms usually turns a URL in the confirmation message into a clickable link. **Check that it does.**

### 8.7 Traps to avoid (learned building the school form)

- Type Tamil as plain text. **Never hand-encode it as `\u` escapes.** Read back what the tool shows you every time (blueprint §14).
- End every batch of dropdown options with Return, then **count the options** afterwards (blueprint §14).
- Responder view must be **Anyone with the link**. In the current Forms UI that setting is in the Share dialog.
- **Leave the form unpublished** until Saran approves it.

---

## 9. Open questions for Saran (still to ask)

1. The grant months (which 2 months?)
2. The Board approval date, and the contact email for the page
3. Should the program page include a "Support this program" donate button?
4. Where should "Programs" sit in the main navigation?
5. Besides Saran, who should have access to the Teacher Grant responses sheet (a treasurer, for example)?

---

## 10. Background and references

- **IEF:** a US 501(c)(3) **public charity** for about 20 years that files Form 990 every year. Its mission is native-language K–12 education.
- **The other organization:** called this kind of payment "training." IEF uses **"grant"** because there's no training, and the label has to match what actually happens.
- **Indian rules** (FCRA, Indian income tax) are the teachers' own responsibility. IEF has briefed its partner in India. **Don't mention FCRA on the public page.**
- **On IEF's side**, the controls are: IEF makes every selection decision, there's no donor earmarking, no one involved is related to IEF, the teacher keeps the whole grant, IEF screens names against the OFAC sanctions list, and it keeps records under Rev. Rul. 56-304. The grants are reported on Form 990, Part IX line 3 and Schedule F Part III (totals only, no names).
- **Reference documents** (not in the repo; don't copy them in):
  - Board brief PDF: `E:\COWORK\OUTPUTS\IEF\IEF-Teacher-Support-Grant-Program-Brief-v2.pdf`
  - Working doc with the full policy, the grant letter (EN/TA) and the receipt form: https://claude.ai/artifact/7MqKn5LX9hdJd8nnAnqBDy
