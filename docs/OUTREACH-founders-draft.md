# Founder outreach — draft copy for review

**Status:** draft only. Nothing has been sent and no Gmail drafts exist yet.
Saran reviews and corrects the Tamil, then we generate 15 Gmail drafts.

Voice matched to the Tamil Saran wrote on the form itself (direct, warm, short lines,
`நன்றி !`, and his sign-off block). Change anything that doesn't sound like him.

## Placeholders

| Token | Filled from | Notes |
|---|---|---|
| `{{FOUNDER_NAME}}` | `schools.json` → `chairman_ta`, falling back to `founder_ta` | Perur has neither yet |
| `{{SCHOOL_NAME_TA}}` | `schools.json` → `name_ta` | |
| `{{PLACE_TA}}` | `schools.json` → `place_ta` | disambiguates the 10 schools sharing a name |
| `{{FORM_LINK}}` | prefilled form URL, one per school | locks the school dropdown so it can't be misattributed |
| `{{FOLDER_LINK}}` | `tools/drive_folders.json` → `folder_url_template` | that school's folder only |
| `{{DUE_DATE}}` | chosen per term | |

---

## 1. Email, one per school

**Subject**

```
உங்கள் பள்ளியின் இணையதளப் பக்கத்தைப் புதுப்பிக்க
```

**Body**

```
வணக்கம் {{FOUNDER_NAME}},

ief-global.org இல் {{SCHOOL_NAME_TA}} ({{PLACE_TA}}) பள்ளிக்கென ஒரு பக்கம் உள்ளது.
மாணவர் எண்ணிக்கை, ஆசிரியர் விவரம், படங்கள் எல்லாம் அங்கே தெரியும். இப்போது உள்ள
சில விவரங்கள் பழையவை. அவற்றைப் புதுப்பிக்க உங்கள் உதவி வேண்டும்.

இரண்டே வேலை:

1. இந்தப் படிவத்தை நிரப்பவும்:
   {{FORM_LINK}}

2. பள்ளியின் புதிய படங்களை உங்கள் Drive கோப்புறையில் சேர்க்கவும்:
   {{FOLDER_LINK}}

அந்தக் கோப்புறை உங்கள் பள்ளிக்கு மட்டுமானது. வேறு எந்தப் பள்ளியும் அதைப் பார்க்க
முடியாது.

பள்ளியின் பெயர், முகவரி, தொடங்கிய ஆண்டு, நிறுவனர் விவரங்கள் ஏற்கெனவே எங்களிடம்
உள்ளதால், அவற்றை மீண்டும் கேட்கவில்லை.

தெரிந்த விவரங்களை மட்டும் நிரப்பினால் போதும். பதில் இல்லாத கேள்விகளை விட்டு
விடலாம். 15 நிமிடம் போதும்.

{{DUE_DATE}} க்குள் அனுப்பினால் நல்லது.

ஏதேனும் சந்தேகம் இருந்தால் என்னைக் கேளுங்கள்.

நன்றி !

சரண் சரவணன்,
பன்னாட்டுக் கல்வி அறக்கட்டளை,
வட கேரொலைனா, அமெரிக்கா.
```

**English gloss** (for Saran's check, not sent)

> Hello {{FOUNDER_NAME}}, your school has a page on ief-global.org showing student
> numbers, staff details and photos. Some of what's there now is out of date, and I need
> your help to refresh it. Two things: fill in this form, and add new photos to your
> Drive folder. That folder belongs to your school alone; no other school can see it.
> We already have the school's name, address, founding year and founder, so I'm not
> asking for those again. Fill in only what you know, skip anything you don't. About 15
> minutes. Best if it reaches me by {{DUE_DATE}}. Ask me if anything is unclear.

---

## 2. WhatsApp, one message to the founders' group

```
வணக்கம் தாய்த்தமிழ்ப் பள்ளி நண்பர்களே,

ief-global.org இல் உங்கள் பள்ளிகளின் பக்கங்களைப் புதுப்பிக்கிறோம். மாணவர்
எண்ணிக்கை, ஆசிரியர் விவரம், YouTube / Facebook இணைப்புகள், புதிய படங்கள் —
இவை மட்டும் தேவை.

படிவம்:
{{GENERIC_FORM_LINK}}

பட்டியலில் உங்கள் பள்ளியைத் தேர்வு செய்யுங்கள்.

படங்களுக்கு உங்கள் பள்ளியின் தனி Drive கோப்புறை இணைப்பை மின்னஞ்சலில்
அனுப்பியுள்ளேன். அது உங்கள் பள்ளிக்கு மட்டுமானது.

{{DUE_DATE}} க்குள் அனுப்புங்கள். 15 நிமிடம் போதும்.

நன்றி !
சரண் சரவணன், பன்னாட்டுக் கல்வி அறக்கட்டளை
```

`{{GENERIC_FORM_LINK}}` is the plain form URL with no prefill, so founders pick their own
school from the dropdown. Folder links never go in the group: one per school, by email
only, or the privacy model leaks in one paste.

---

## 3. Reminder, day 10 and day 20

Short on purpose. It goes only to schools with no response yet.

```
வணக்கம் {{FOUNDER_NAME}},

{{SCHOOL_NAME_TA}} பள்ளியின் விவரங்களுக்காகக் காத்திருக்கிறேன். இன்னும்
சில நாட்களே உள்ளன.

படிவம்: {{FORM_LINK}}
படங்கள்: {{FOLDER_LINK}}

நேரம் இல்லை என்றால் சொல்லுங்கள், நான் தொலைபேசியில் கேட்டு நிரப்பிக் கொள்கிறேன்.

நன்றி !
சரண்
```

The last line matters. For a founder who is not going to fill a form, offering to take it
over the phone is what actually gets the data.

---

## Open points for Saran

1. **Perur** has no founder name, no email. Its email can't be generated. Either get the contact from TTKP or hand-deliver the two links.
2. **`{{DUE_DATE}}`** not chosen yet. Roughly 3 weeks out reads about right, with the two reminders landing inside that window.
3. **Sign-off block** copied from the Drive instruction docs. Confirm you want the full three-line version in email, or just `சரண்`.
4. **Subject line** is plain by design. A subject that reads like a newsletter gets skipped; one that reads like a person asking for something gets opened.
