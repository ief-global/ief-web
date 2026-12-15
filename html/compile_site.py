
import os
import re
import json
import shutil
import datetime
import urllib.parse
from html import escape as _html_escape

# Public origin. Used for canonical/og/hreflang URLs and sitemap.xml, which must
# be absolute. Keep in sync with wrangler.toml / the Cloudflare Pages domain.
SITE_ORIGIN = "https://ief-global.org"

# Explicit paths mapping across your NVMe SSD and 1TB HDD storage
source_dir = os.path.dirname(os.path.abspath(__file__))
build_dir = os.path.join(os.path.dirname(source_dir), "dist")
assets_src = os.path.join(source_dir, "assets")  # In-repo media (committed to git); Cloudflare R2 planned for a later release
assets_dst = os.path.join(build_dir, "assets")

# Ensure the workspace directory exists
os.makedirs(os.path.dirname(build_dir), exist_ok=True)

# Clean and rebuild target distribution folder
if os.path.exists(build_dir):
    shutil.rmtree(build_dir)
os.makedirs(os.path.join(build_dir, "en"), exist_ok=True)
os.makedirs(os.path.join(build_dir, "ta"), exist_ok=True)

# Constructing regex with concatenation so chat UIs cannot mistakenly hide it
pattern_str = "<!" + "--#\\s*include\\s+virtual=[\"']([^\"']+)[\"']\\s*--" + ">"
ssi_pattern = re.compile(pattern_str)

def find_file(virtual_path):
    """Finds include files relative to the development source structure."""
    clean_path = virtual_path.lstrip('/')
    
    candidates = [
        os.path.join(source_dir, clean_path),
        os.path.join(source_dir, "parts", os.path.basename(clean_path)),
        os.path.join(source_dir, os.path.basename(clean_path))
    ]
    
    for candidate in candidates:
        if os.path.exists(candidate) and os.path.isfile(candidate):
            return candidate
    return None

def process_file(file_path):
    """Recursively parses HTML components, converting dynamic SSI to static layouts."""
    if not os.path.exists(file_path):
        print(f"⚠️ Warning: Component missing: {file_path}")
        return f""

    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    return process_content(content)


def process_content(content):
    """Resolve SSI includes in an already-loaded string.

    Split out of process_file so the per-school detail pages can substitute
    their {{fields}} FIRST and resolve includes afterwards. That ordering
    matters: it lets one template serve both languages via
    <!--#include virtual="/parts/nav-{{lang}}.html" -->, and it guarantees the
    shared nav/footer/donate-modal partials are never themselves exposed to
    field substitution.
    """

    def replace_match(match):
        if len(match.groups()) > 0:
            virtual_path = match.group(1)
            inc_file = find_file(virtual_path)
            if inc_file:
                print(f"  -> Merging component: {virtual_path}")
                return process_file(inc_file)
            else:
                print(f"  ❌ Error: Could not resolve component: {virtual_path}")
                return f""
        return match.group(0)
            
    # Bounded iteration safety net - completely prevents any chance of terminal hanging
    for _ in range(10):
        if not ssi_pattern.search(content):
            break
        content = ssi_pattern.sub(replace_match, content)
        
    return content

# ── Schools page generator ───────────────────────────────────────────
# The Schools (பள்ளிகள்) page is data-driven: cards are generated from
# html/data/schools.json at build time and injected where the marker
#   <!--#school-cards lang="en"-->  /  <!--#school-cards lang="ta"-->
# appears. Never hand-edit the cards in en/schools.html / ta/schools.html —
# edit the JSON (content) or SCHOOL_CARD_TEMPLATE (style) and rebuild.
schools_data_path = os.path.join(source_dir, "data", "schools.json")

# One template serves both languages. The blueprint specced school-page-en.html
# plus a -ta.html mirror; a single file driven by {{lang}} is used instead so the
# two can never drift apart, which is the failure the bilingual-parity rule in
# CLAUDE.md exists to prevent. Language enters through the labels and through
# <!--#include virtual="/parts/nav-{{lang}}.html" -->.
school_page_path = os.path.join(source_dir, "parts", "school-page.html")

_schools_cache = None


def _load_schools():
    """Read schools.json once; it is walked 32 times per build."""
    global _schools_cache
    if _schools_cache is None:
        with open(schools_data_path, encoding="utf-8") as f:
            _schools_cache = json.load(f)
    return _schools_cache


def _public_url(lang, path):
    """The absolute URL Cloudflare Pages actually serves for a built page.

    Pages 308-redirects `/en/gallery.html` to `/en/gallery`, and
    `/en/index.html` to `/en/`. Pointing a canonical tag, an hreflang
    alternate, or a sitemap entry at the `.html` form makes every one of them
    a redirect — Search Console reports "Page with redirect" and the canonical
    disagrees with the URL that actually gets indexed. That is precisely the
    signal the per-school pages exist to clean up, so metadata uses the served
    form.

    Internal <a href> links deliberately keep `.html`: they cost one redirect
    on Pages but they are what makes `cd dist && python -m http.server` work,
    and that local preview is the documented review step before every deploy.
    """
    if path == "index.html":
        return f"{SITE_ORIGIN}/{lang}/"
    if path.endswith(".html"):
        path = path[:-len(".html")]
    return f"{SITE_ORIGIN}/{lang}/{path}"


SCHOOL_LABELS = {
    "en": {"est": "Est.", "chairman": "Correspondent", "founder": "Founder", "phone": "Phone", "email": "Email",
           "map": "Map", "visit": "School page",
           # Counted labels are (singular, plural) and chosen by the value, so a
           # school with one support staff member does not read "1 Support staff
           # members". Tamil needs this more than English does.
           "counts": {"students": ("Student", "Students"),
                      "teachers": ("Teacher", "Teachers"),
                      "support": ("Support staff", "Support staff"),
                      "years": ("Year of service", "Years of service")},
           # detail page
           "about": "About the school", "contact": "Contact", "address": "Address",
           "follow": "Find them online", "website": "School website",
           "ttkp": "Thaithamizh Kalvippani page",
           "all_schools": "All schools",
           "photos": "Photos", "videos": "Videos",
           "play": "Play video",
           "support_heading": "Support this school",
           "support_body": "Every donation goes towards teaching these children in their mother tongue "
                           "— teachers' salaries, books, uniforms and midday meals. Gifts made here are "
                           "tagged to this school.",
           "donate": "Donate to this school",
           "india_donate": "Donating from India?",
           "donate_note": "Tax-deductible in the United States under IEF's 501(c)(3) status.",
           "brand": "IEF",
           "from_india": "From India", "from_us": "From the United States",
           "direct_to_school": "Straight to this school's own trust account",
           "via_ttkp": "Sent through Thaithamizh Kalvippani, the trust that runs these schools",
           "acct_name": "Account name", "acct_type": "Account type",
           "acct_number": "Account number", "bank": "Bank", "ifsc": "IFSC",
           "upi": "UPI ID", "urn_80g": "80G URN",
           "copy": "Copy", "copied": "Copied",
           "receipt_note": "For an 80G receipt, send the school your name, address and the amount:",
           "school_donate_page": "The school's own donation page",
           "ttkp_panel_link": "Bank details for Thaithamizh Kalvippani",
           "usd_note": "Card or bank transfer via Stripe. Tagged to this school.",
           "og_locale": "en_US"},
    "ta": {"est": "தொடக்கம்", "chairman": "பொறுப்பாளர்", "founder": "நிறுவனர்", "phone": "அலைபேசி", "email": "மின்னஞ்சல்",
           "map": "வரைபடம்", "visit": "பள்ளியின் பக்கம்",
           "counts": {"students": ("மாணவர்", "மாணவர்கள்"),
                      "teachers": ("ஆசிரியர்", "ஆசிரியர்கள்"),
                      "support": ("பணியாளர்", "பணியாளர்கள்"),
                      "years": ("ஆண்டு சேவை", "ஆண்டுகள் சேவை")},
           # detail page
           "about": "பள்ளியைப் பற்றி", "contact": "தொடர்பு", "address": "முகவரி",
           "follow": "இணையத்தில் காண", "website": "பள்ளியின் இணையதளம்",
           "ttkp": "தாய்த்தமிழ் கல்விப்பணி பக்கம்",
           "all_schools": "அனைத்துப் பள்ளிகளும்",
           "photos": "படங்கள்", "videos": "காணொளிகள்",
           "play": "காணொளியைக் காண",
           "support_heading": "இந்தப் பள்ளிக்கு ஆதரவளியுங்கள்",
           "support_body": "உங்கள் ஒவ்வொரு நன்கொடையும் இக்குழந்தைகளுக்குத் தாய்மொழியில் கல்வி வழங்கப் "
                           "பயன்படுகிறது — ஆசிரியர்களின் ஊதியம், புத்தகங்கள், சீருடைகள், மதிய உணவு. "
                           "இங்கே அளிக்கும் நன்கொடை இந்தப் பள்ளிக்கே சேரும்.",
           "donate": "இந்தப் பள்ளிக்கு நன்கொடை அளிக்க",
           "india_donate": "இந்தியாவிலிருந்து அளிக்கிறீர்களா?",
           "donate_note": "அமெரிக்காவில் பன்னாட்டுக் கல்வி அறக்கட்டளையின் 501(c)(3) நிலையின் கீழ் வரிவிலக்கு பெறத்தக்கது.",
           "brand": "பன்னாட்டுக் கல்வி அறக்கட்டளை",
           "from_india": "இந்தியாவிலிருந்து", "from_us": "அமெரிக்காவிலிருந்து",
           "direct_to_school": "இந்தப் பள்ளியின் சொந்த அறக்கட்டளைக் கணக்குக்கு நேரடியாக",
           "via_ttkp": "இப்பள்ளிகளை நடத்தும் தாய்த்தமிழ் கல்விப்பணி வழியாக",
           "acct_name": "கணக்குப் பெயர்", "acct_type": "கணக்கு வகை",
           "acct_number": "கணக்கு எண்", "bank": "வங்கி", "ifsc": "IFSC",
           "upi": "UPI முகவரி", "urn_80g": "80G பதிவெண்",
           "copy": "நகலெடு", "copied": "நகலெடுக்கப்பட்டது",
           "receipt_note": "80G ரசீது பெற, தங்கள் பெயர், முகவரி, அளித்த தொகை ஆகியவற்றைப் பள்ளிக்கு அனுப்பவும்:",
           "school_donate_page": "பள்ளியின் நன்கொடைப் பக்கம்",
           "ttkp_panel_link": "தாய்த்தமிழ் கல்விப்பணி வங்கிக் கணக்கு விவரங்கள்",
           "usd_note": "Stripe வழியாக அட்டை அல்லது வங்கிப் பரிமாற்றம். இந்தப் பள்ளிக்கே பதிவாகும்.",
           "og_locale": "ta_IN"},
}

SCHOOL_CARD_TEMPLATE = """
        <article class="group relative flex flex-col md:flex-row rounded-3xl overflow-hidden bg-slate-800 ring-1 ring-white/10 shadow-xl hover:ring-blue-400/40 hover:shadow-2xl transition duration-300">
          <!-- Media: top on mobile, left on desktop; bleeds into the card body -->
          <div class="relative md:w-2/5 lg:w-[44%] flex-none h-44 md:h-auto md:min-h-[16rem] overflow-hidden hero-gradient">
            <div class="absolute inset-0 flex items-center justify-center">
              <svg class="w-16 h-16 text-white/20" fill="currentColor" viewBox="0 0 24 24"><path d="M12 3 1 8.5l11 5.5 9-4.5V17h2V8.5L12 3zM5 13.18v3.32L12 20l7-3.5v-3.32l-7 3.5-7-3.5z"/></svg>
            </div>
            {{#has_photo}}<img src="{{photo}}" alt="{{name}} — {{place}}" loading="lazy" class="absolute inset-0 w-full h-full object-cover group-hover:scale-105 transition duration-700">{{/has_photo}}
            <!-- barely-there blend at the seam only; keeps the photo bright (see .school-photo-fade) -->
            <div class="absolute inset-0 school-photo-fade"></div>
            {{#year_started}}<span class="absolute top-4 left-4 text-[11px] font-bold uppercase tracking-widest bg-teal-400 text-slate-950 rounded-full px-3 py-1 shadow-lg">{{est_label}} {{year_started}}</span>{{/year_started}}
          </div>
          <!-- Body -->
          <div class="relative flex flex-col flex-1 p-6 md:p-7">
            <h3 class="text-lg md:text-xl font-black leading-snug text-white mb-2">{{name}}</h3>
            <a href="{{map_url}}" target="_blank" rel="noopener" title="{{place}} — {{map_label}}" class="relative z-20 inline-flex items-start gap-1.5 w-fit text-sm text-blue-300 hover:text-teal-300 hover:underline underline-offset-2 font-semibold mb-4 transition">
              <svg class="w-4 h-4 mt-0.5 flex-none" fill="currentColor" viewBox="0 0 24 24"><path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5A2.5 2.5 0 1 1 12 6a2.5 2.5 0 0 1 0 5.5z"/></svg>
              <span>{{place}}</span></a>
            {{#students_total}}<div class="flex flex-wrap gap-2 md:gap-3 mb-4">
              <div class="flex items-baseline gap-1.5 bg-white/5 rounded-xl px-3 py-2"><span class="text-lg font-black text-white">{{students_total}}</span><span class="text-[11px] uppercase tracking-wide text-blue-200/80">{{students_label}}</span></div>
              <div class="flex items-baseline gap-1.5 bg-white/5 rounded-xl px-3 py-2"><span class="text-lg font-black text-white">{{teachers_total}}</span><span class="text-[11px] uppercase tracking-wide text-blue-200/80">{{teachers_label}}</span></div>
              <div class="flex items-baseline gap-1.5 bg-white/5 rounded-xl px-3 py-2"><span class="text-lg font-black text-white">{{support_total}}</span><span class="text-[11px] uppercase tracking-wide text-blue-200/80">{{support_label}}</span></div>
            </div>{{/students_total}}
            <p class="text-xs text-slate-400 leading-relaxed max-w-prose mb-2">{{address}}</p>
            <div class="text-xs text-slate-400 space-y-1">
              {{#founder}}<p><span class="text-slate-500">{{founder_label}}:</span> {{founder}}</p>{{/founder}}
              {{#chairman}}<p><span class="text-slate-500">{{chairman_label}}:</span> {{chairman}}</p>{{/chairman}}
              {{#phone}}<p><span class="text-slate-500">{{phone_label}}:</span> <a href="tel:{{phone}}" class="relative z-20 hover:text-blue-300 transition">{{phone}}</a></p>{{/phone}}
              {{#email}}<p class="break-all"><span class="text-slate-500">{{email_label}}:</span> <a href="mailto:{{email}}" class="relative z-20 hover:text-blue-300 transition">{{email}}</a></p>{{/email}}
            </div>
            <div class="mt-auto pt-5 flex items-center justify-between gap-4">
              <div class="flex items-center gap-4 text-slate-400">
                {{#website}}<a href="{{website}}" target="_blank" rel="noopener" aria-label="{{website_label}}" title="{{website_label}}" class="relative z-20 hover:text-teal-300 hover:scale-110 transition"><svg class="w-7 h-7" fill="currentColor" viewBox="0 0 24 24"><path d="M3.9 12a5.1 5.1 0 0 1 5.1-5.1h4v-1.9h-4a7 7 0 0 0 0 14h4v-1.9h-4A5.1 5.1 0 0 1 3.9 12zM8 13h8v-2H8v2zm7-8h-4v1.9h4a5.1 5.1 0 0 1 0 10.2h-4V19h4a7 7 0 0 0 0-14z"/></svg></a>{{/website}}
                {{#social_youtube}}<a href="{{social_youtube}}" target="_blank" rel="noopener" aria-label="YouTube" class="relative z-20 hover:text-red-500 hover:scale-110 transition"><svg class="w-7 h-7" fill="currentColor" viewBox="0 0 24 24"><path d="M23.5 6.2a3 3 0 0 0-2.1-2.1C19.5 3.5 12 3.5 12 3.5s-7.5 0-9.4.6A3 3 0 0 0 .5 6.2 31 31 0 0 0 0 12a31 31 0 0 0 .5 5.8 3 3 0 0 0 2.1 2.1c1.9.6 9.4.6 9.4.6s7.5 0 9.4-.6a3 3 0 0 0 2.1-2.1A31 31 0 0 0 24 12a31 31 0 0 0-.5-5.8zM9.6 15.6V8.4l6.2 3.6-6.2 3.6z"/></svg></a>{{/social_youtube}}
                {{#social_facebook}}<a href="{{social_facebook}}" target="_blank" rel="noopener" aria-label="Facebook" class="relative z-20 hover:text-blue-500 hover:scale-110 transition"><svg class="w-7 h-7" fill="currentColor" viewBox="0 0 24 24"><path d="M24 12a12 12 0 1 0-13.9 11.9v-8.4H7v-3.5h3.1V9.4c0-3 1.8-4.7 4.6-4.7 1.3 0 2.7.2 2.7.2v3h-1.5c-1.5 0-2 .9-2 1.9v2.2h3.4l-.5 3.5h-2.9v8.4A12 12 0 0 0 24 12z"/></svg></a>{{/social_facebook}}
                {{#social_instagram}}<a href="{{social_instagram}}" target="_blank" rel="noopener" aria-label="Instagram" class="relative z-20 hover:text-pink-500 hover:scale-110 transition"><svg class="w-7 h-7" fill="currentColor" viewBox="0 0 24 24"><path d="M12 2.2c3.2 0 3.6 0 4.9.1 1.2.1 1.8.3 2.2.4.6.2 1 .5 1.4.9.4.4.7.8.9 1.4.1.4.3 1 .4 2.2.1 1.3.1 1.7.1 4.9s0 3.6-.1 4.9c-.1 1.2-.3 1.8-.4 2.2-.2.6-.5 1-.9 1.4-.4.4-.8.7-1.4.9-.4.1-1 .3-2.2.4-1.3.1-1.7.1-4.9.1s-3.6 0-4.9-.1c-1.2-.1-1.8-.3-2.2-.4-.6-.2-1-.5-1.4-.9-.4-.4-.7-.8-.9-1.4-.1-.4-.3-1-.4-2.2-.1-1.3-.1-1.7-.1-4.9s0-3.6.1-4.9c.1-1.2.3-1.8.4-2.2.2-.6.5-1 .9-1.4.4-.4.8-.7 1.4-.9.4-.1 1-.3 2.2-.4 1.3-.1 1.7-.1 4.9-.1zm0 5.6a4.2 4.2 0 1 0 0 8.4 4.2 4.2 0 0 0 0-8.4zm0 6.9a2.7 2.7 0 1 1 0-5.4 2.7 2.7 0 0 1 0 5.4zm5.3-7.1a1 1 0 1 1-2 0 1 1 0 0 1 2 0z"/></svg></a>{{/social_instagram}}
              </div>
              <span class="shrink-0 inline-flex items-center gap-1 text-sm font-bold text-teal-300 group-hover:text-teal-200 transition">{{visit_label}} <span aria-hidden="true">&#8594;</span></span>
            </div>
          </div>
          <!-- Whole-card link to this school's detail page (stretched; sits under the icon links).
               Unconditional: every school has a detail page, including Perur, which has no
               ttkp_url and so used to render a card nobody could click. -->
          <a href="{{page_url}}" class="absolute inset-0 z-10" aria-label="{{name}}, {{place}} - {{visit_label}}"></a>
        </article>"""

# ── Output safety ────────────────────────────────────────────────────
# schools.json is no longer hand-curated only: from 2026-fall it is fed by a
# Google Form the 15 school founders fill in themselves (see
# docs/BLUEPRINT-schools-data-refresh.md). Everything below the JSON is
# therefore untrusted input. Two independent layers guard the output:
#   1. tools/sync_schools.py validates at intake and rejects bad values.
#   2. this module escapes on output and re-validates every URL.
# Keep both. Input validation and output encoding fail in different ways.

# Hosts each social field is allowed to point at. Anything else is dropped and
# the icon simply does not render.
_SOCIAL_HOSTS = {
    "social_youtube": {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"},
    "social_facebook": {"facebook.com", "www.facebook.com", "m.facebook.com", "fb.com"},
    "social_instagram": {"instagram.com", "www.instagram.com"},
}
_SOCIAL_HOSTS["donate_url"] = {"donate.stripe.com"}
# Every field that lands inside an href/src attribute. Fields listed in
# _SOCIAL_HOSTS are additionally pinned to those hosts; the rest only have to be
# https (or site-relative). `website` is deliberately host-open: it is the
# school's own domain, which is different for all 15 and unknown in advance.
_URL_FIELDS = set(_SOCIAL_HOSTS) | {"ttkp_url", "website", "photo", "hero", "hero_image",
                                    "map_url", "page_url"}

# Pre-rendered HTML/JSON blocks. These are assembled below with their own
# context-correct escaping, so the generic HTML-escape must not touch them.
# Nothing from schools.json may be added here without escaping it at the point
# it is built.
_RAW_FIELDS = {"stat_tiles", "gallery_section", "videos_section", "donate_section", "jsonld"}

# Shapes the sync script and schema already enforce. Re-checked here because
# output encoding and input validation fail in different ways, and both of these
# land inside a JS expression rather than plain text.
_GALLERY_FILE = re.compile(r"g[0-9]{2}\.webp\Z")
_VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}\Z")


def _safe_url(value, allowed_hosts=None):
    """Return value only if it is an https URL (or a site-relative path).

    Blocks javascript:, data:, protocol-relative //evil.com, and anything
    outside allowed_hosts when one is given. Returns None to mean "drop it",
    which the template's conditional blocks already handle.
    """
    if not value:
        return None
    v = str(value).strip()
    if v.startswith("/") and not v.startswith("//"):
        return v  # site-relative asset, e.g. /assets/schools/singanur.webp
    parts = urllib.parse.urlsplit(v)
    if parts.scheme != "https" or not parts.netloc:
        return None
    host = parts.netloc.lower().rsplit("@", 1)[-1].split(":")[0]
    if allowed_hosts is not None and host not in allowed_hosts:
        return None
    return v


def _sanitize_fields(fields):
    """Validate URLs, then HTML-escape every value before substitution."""
    clean = {}
    for key, value in fields.items():
        if value is None or value is False:
            clean[key] = None
            continue
        if key in _RAW_FIELDS:
            clean[key] = value          # already escaped where it was built
            continue
        if key in _URL_FIELDS:
            value = _safe_url(value, _SOCIAL_HOSTS.get(key))
            if value is None:
                clean[key] = None
                continue
        clean[key] = _html_escape(str(value), quote=True)
    return clean


_BLOCK_RE = re.compile(r"\{\{#(\w+)\}\}(.*?)\{\{/\1\}\}", re.S)
_VAR_RE = re.compile(r"\{\{(\w+)\}\}")


def _render_template(template, fields):
    """Substitute {{field}} and {{#field}}...{{/field}} into a template.

    The conditional pass runs to a fixed point so blocks can nest: one re.sub
    only rewrites the outermost pair, leaving any inner tags to be handled on
    the following iteration. Bounded, like the SSI loop above.
    """
    fields = _sanitize_fields(fields)
    html = template
    for _ in range(10):
        rendered = _BLOCK_RE.sub(
            lambda m: m.group(2) if fields.get(m.group(1)) not in (None, "", False) else "", html)
        if rendered == html:
            break
        html = rendered
    return _VAR_RE.sub(
        lambda m: "" if fields.get(m.group(1)) is None else str(fields.get(m.group(1))), html)


def _js_attr(value):
    """Serialise a Python object for use inside an Alpine x-data="" attribute.

    json.dumps handles the JS-string layer (quotes, backslashes, control
    characters); the HTML-escape handles the attribute layer. The browser
    reverses the second before Alpine ever sees the first.
    """
    return _html_escape(json.dumps(value, ensure_ascii=False), quote=True)


def _json_ld(payload):
    """Serialise JSON-LD for a <script> block, where HTML-escaping is wrong.

    Escaping '<' as \\u003c is what stops a value containing '</script>' from
    closing the block early. It is invisible to any JSON parser.
    """
    return json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")

def _asset_exists(url):
    """True if a /assets/... URL resolves to a file in html/assets/."""
    prefix = "/assets/"
    if not url or not url.startswith(prefix):
        return False
    return os.path.exists(os.path.join(assets_src, *url[len(prefix):].split("/")))


def _hero_image(s):
    """The detail-page cover: `hero` if the founder sent one, else the card photo.

    Kept separate from `photo` so the Schools listing stays visually consistent
    (all 15 cards show the school's entrance board) while a school that has sent
    real photos gets one of them as its cover.
    """
    hero = s.get("hero")
    if _asset_exists(hero):
        return hero
    return s.get("photo") if _asset_exists(s.get("photo")) else None


def _school_photos(s, lang):
    """Cover photo first, then any gallery[] entry that is well-named AND on disk.

    A record can name a photo the founder has not actually uploaded yet, so
    existence on disk is what decides. That keeps a half-synced record from
    rendering broken images.
    """
    slug = s["slug"]
    photos = []
    cover = _hero_image(s)
    if cover:
        photos.append({"url": cover, "caption": None})
    for item in (s.get("gallery") or []):
        name = str(item.get("file") or "")
        if not _GALLERY_FILE.match(name):
            print(f"  ⚠️  {slug}: gallery filename rejected: {name!r}")
            continue
        if not os.path.exists(os.path.join(assets_src, "schools", slug, name)):
            print(f"  ⚠️  {slug}: gallery file listed but missing on disk: {name}")
            continue
        photos.append({"url": f"/assets/schools/{slug}/{name}",
                       "caption": item.get("caption_" + lang) or None})
    return photos


def _school_videos(s, lang):
    """YouTube IDs from videos[], re-checked against the 11-char ID shape."""
    videos = []
    for item in (s.get("videos") or []):
        vid = str(item.get("id") or "")
        if not _VIDEO_ID.match(vid):
            print(f"  ⚠️  {s['slug']}: video id rejected: {vid!r}")
            continue
        videos.append({"id": vid, "title": item.get("title_" + lang) or None})
    return videos


def _count_label(lab, key, value):
    """Pick the singular or plural form for a counted label.

    Tamil needs this more than English does: a school with one support staff
    member reading "1 பணியாளர்கள்" is plainly wrong, where English "1 Support
    staff" is merely awkward.
    """
    singular, plural = lab["counts"][key]
    return singular if value == 1 else plural


def _stat_tiles(s, lab):
    """The home page impact row, personalised: students / teachers / support / years.

    Boys and girls used to be separate tiles with a "Total students" line
    underneath. One Students tile carrying the total says the same thing in less
    space and reuses the label the home page already uses (2026-08-25). The
    boys/girls split stays in schools.json; nothing renders it today.

    Any stat the school has not reported is dropped rather than shown as 0, so a
    partially-filled record still produces a clean row.
    """
    year = s.get("year_started")
    tiles = [
        (s.get("students", {}).get("total"), "students"),
        (s.get("staff", {}).get("teachers"), "teachers"),
        (s.get("staff", {}).get("support"), "support"),
        (datetime.date.today().year - year if year else None, "years"),
    ]
    tiles = [(v, k) for v, k in tiles if v is not None]
    out = []
    for i, (value, key) in enumerate(tiles):
        # Mobile grid is 2-up; a trailing odd tile spans both columns, exactly
        # as the "Years of Impact" tile does on the home page.
        span = " col-span-2 md:col-span-1" if (len(tiles) % 2 and i == len(tiles) - 1) else ""
        delay = f' style="animation-delay:{i * 0.1:.1f}s"' if i else ""
        label = _html_escape(_count_label(lab, key, value), quote=True)
        out.append(
            f'\n            <div class="stat-item{span}"{delay}>'
            f'\n                <p class="text-3xl md:text-4xl font-black text-blue-400">{value}</p>'
            f'\n                <p class="text-xs md:text-sm text-slate-400 font-medium mt-1 uppercase tracking-wider">{label}</p>'
            f'\n            </div>')
    return "".join(out), len(tiles)


_SECTION_HEADING = """
        <div class="flex items-center gap-3 mb-4">
            <svg class="w-6 h-6 text-blue-400 flex-none" {icon_attrs}>{icon_path}</svg>
            <h2 class="text-2xl font-bold text-white tracking-wide">{heading}</h2>
        </div>"""

_PHOTO_ICON = ('fill="none" stroke="currentColor" viewBox="0 0 24 24"',
               '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" '
               'd="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14'
               'm-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"/>')
_VIDEO_ICON = ('fill="currentColor" viewBox="0 0 20 20"',
               '<path d="M10 18a8 8 0 100-16 8 8 0 000 16zM9.555 7.168A1 1 0 008 8v4a1 1 0 '
               '001.555.832l3-2a1 1 0 000-1.664l-3-2z"/>')


def _heading(icon, text):
    return _SECTION_HEADING.format(icon_attrs=icon[0], icon_path=icon[1],
                                   heading=_html_escape(text, quote=True))


# Alpine state shared by both reels. Kept out of the f-strings below because
# the JS is full of braces and escaping them twice makes it unreadable.
#
# Mirrors /gallery.html: the main view advances on a timer, hovering pauses it,
# and the thumbnail strip scrolls to keep the active item in view. The strip is
# horizontal on mobile and vertical on desktop, so scrollReel picks the axis
# from the element rather than from a breakpoint guess.
_REEL_SCRIPT = """
        items: __ITEMS__,
        idx: 0,
        paused: false,
        __EXTRA__
        scrollReel() {
            const reel = this.$refs.reel;
            if (!reel) return;
            const child = reel.children[this.idx];
            if (!child) return;
            if (reel.scrollWidth > reel.clientWidth) {
                reel.scrollTo({ left: child.offsetLeft - reel.offsetLeft, behavior: 'smooth' });
            } else {
                reel.scrollTo({ top: child.offsetTop - reel.offsetTop, behavior: 'smooth' });
            }
        },
        advance() {
            this.idx = (this.idx + 1) % this.items.length;
            this.scrollReel();
        },
        init() {
            if (this.items.length < 2) return;
            if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
            setInterval(() => { if (!this.paused__HOLD__) this.advance(); }, __EVERY__);
        }
"""


def _reel_state(items, every_ms, extra="", hold=""):
    return (_REEL_SCRIPT
            .replace("__ITEMS__", _js_attr(items))
            .replace("__EXTRA__", extra)
            .replace("__EVERY__", str(every_ms))
            .replace("__HOLD__", hold))


def _gallery_section(photos, alt, lab):
    """Photos block. One photo renders as a plain figure; two or more get the
    auto-advancing main-view-plus-reel treatment from /gallery.html."""
    if not photos:
        return ""
    head = _heading(_PHOTO_ICON, lab["photos"])
    alt = _html_escape(alt, quote=True)
    if len(photos) == 1:
        caption = photos[0]["caption"]
        cap_html = (f'\n            <figcaption class="bg-slate-900 text-slate-300 text-xs px-4 py-3">'
                    f'{_html_escape(caption, quote=True)}</figcaption>') if caption else ""
        return f"""
<!-- PHOTOS -->
<section id="photos" class="pb-4 px-6 bg-slate-950">
    <div class="max-w-5xl mx-auto">{head}
        <figure class="rounded-2xl overflow-hidden bg-black shadow-xl border border-white/10">
            <img src="{photos[0]['url']}" alt="{alt}" class="w-full max-h-[460px] object-cover">{cap_html}
        </figure>
    </div>
</section>
"""
    return f"""
<!-- PHOTOS -->
<section id="photos" class="pb-4 px-6 bg-slate-950">
    <div class="max-w-5xl mx-auto" x-data="{{{_reel_state(photos, 3500)}
    }}">{head}
        <div class="flex flex-col md:flex-row gap-4 md:h-[440px]"
             @mouseenter="paused = true" @mouseleave="paused = false">
            <div class="relative w-full aspect-video md:aspect-auto md:flex-1 md:min-w-0 rounded-2xl overflow-hidden bg-black shadow-xl border border-white/10">
                <img :src="items[idx].url" alt="{alt}" class="w-full h-full object-cover transition-all duration-500">
                <p x-show="items[idx].caption" x-cloak x-text="items[idx].caption"
                   class="absolute inset-x-0 bottom-0 bg-slate-950/85 text-slate-200 text-xs px-4 py-3"></p>
            </div>
            <div x-ref="reel" class="gallery-reel w-full md:w-[150px] flex-none flex flex-row md:flex-col overflow-x-auto overflow-y-hidden md:overflow-x-hidden md:overflow-y-auto gap-2 pb-1 md:pb-0 md:pr-1 snap-x md:snap-y snap-mandatory">
                <template x-for="(item, i) in items" :key="item.url">
                    <button type="button" @click="idx = i"
                            class="flex-none w-32 md:w-full aspect-video rounded-xl overflow-hidden border-2 transition-all snap-start focus:outline-none focus:ring-2 focus:ring-blue-500"
                            :class="idx === i ? 'border-blue-500 scale-95' : 'border-transparent opacity-60 hover:opacity-100'">
                        <img :src="item.url" alt="{alt}" class="w-full h-full object-cover" loading="lazy">
                    </button>
                </template>
            </div>
        </div>
    </div>
</section>
"""


def _videos_section(videos, lab):
    """Video block using a facade: a YouTube poster image stands in until the
    visitor clicks, so no YouTube player script loads with the page.

    The posters rotate on the same timer as /gallery.html, but rotation stops
    for good once someone actually plays something - swapping the video out
    from under a viewer would be worse than not rotating at all.
    """
    if not videos:
        return ""
    head = _heading(_VIDEO_ICON, lab["videos"])
    play = _html_escape(lab["play"], quote=True)
    embed = ("'https://www.youtube-nocookie.com/embed/' + items[idx].id + "
             "'?rel=0&amp;modestbranding=1&amp;autoplay=1'")
    poster = "'https://img.youtube.com/vi/' + items[idx].id + '/hqdefault.jpg'"
    reel_poster = "'https://img.youtube.com/vi/' + item.id + '/mqdefault.jpg'"
    state = _reel_state(videos, 6000, extra="playing: false,", hold=" && !this.playing")
    return f"""
<!-- VIDEOS -->
<section id="videos" class="py-10 px-6 bg-slate-950">
    <div class="max-w-5xl mx-auto" x-data="{{{state}
    }}">{head}
        <div class="flex flex-col md:flex-row gap-4 md:h-[440px]"
             @mouseenter="paused = true" @mouseleave="paused = false">
            <div class="relative w-full aspect-video md:aspect-auto md:flex-1 md:min-w-0 rounded-2xl overflow-hidden bg-black shadow-xl border border-white/10">
                <template x-if="playing">
                    <iframe class="absolute inset-0 w-full h-full" :src="{embed}" :title="items[idx].title || '{play}'"
                            frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
                            allowfullscreen></iframe>
                </template>
                <button type="button" x-show="!playing" @click="playing = true"
                        class="group absolute inset-0 w-full h-full focus:outline-none focus:ring-2 focus:ring-blue-500">
                    <img :src="{poster}" alt="" class="w-full h-full object-cover">
                    <span class="absolute inset-0 flex items-center justify-center bg-black/30 group-hover:bg-black/15 transition">
                        <svg class="w-16 h-16 text-white drop-shadow-lg" fill="currentColor" viewBox="0 0 20 20">
                            <path d="M10 18a8 8 0 100-16 8 8 0 000 16zM9.555 7.168A1 1 0 008 8v4a1 1 0 001.555.832l3-2a1 1 0 000-1.664l-3-2z"/>
                        </svg>
                    </span>
                    <span class="sr-only">{play}</span>
                </button>
                <p x-show="!playing &amp;&amp; items[idx].title" x-cloak x-text="items[idx].title"
                   class="pointer-events-none absolute inset-x-0 bottom-0 bg-slate-950/85 text-slate-200 text-xs px-4 py-3"></p>
            </div>
            <div x-ref="reel" class="gallery-reel w-full md:w-[150px] flex-none flex flex-row md:flex-col overflow-x-auto overflow-y-hidden md:overflow-x-hidden md:overflow-y-auto gap-2 pb-1 md:pb-0 md:pr-1 snap-x md:snap-y snap-mandatory">
                <template x-for="(item, i) in items" :key="item.id">
                    <button type="button" @click="idx = i; playing = true"
                            class="relative flex-none w-32 md:w-full aspect-video rounded-xl overflow-hidden border-2 transition-all snap-start focus:outline-none focus:ring-2 focus:ring-blue-500"
                            :class="idx === i ? 'border-blue-500 scale-95' : 'border-transparent opacity-60 hover:opacity-100'">
                        <img :src="{reel_poster}" alt="" class="w-full h-full object-cover" loading="lazy">
                        <span class="absolute inset-0 flex items-center justify-center bg-black/20">
                            <svg class="w-7 h-7 text-white drop-shadow" fill="currentColor" viewBox="0 0 20 20">
                                <path d="M10 18a8 8 0 100-16 8 8 0 000 16zM9.555 7.168A1 1 0 008 8v4a1 1 0 001.555.832l3-2a1 1 0 000-1.664l-3-2z"/>
                            </svg>
                        </span>
                        <span class="sr-only">{play}</span>
                    </button>
                </template>
            </div>
        </div>
    </div>
</section>
"""


def _js_str(value):
    """A JS string literal, safe to sit inside an Alpine attribute expression."""
    return _html_escape(json.dumps(str(value), ensure_ascii=False), quote=True)


def _copy_row(label, value, key, mono=True):
    """One <dt>/<dd> pair with a copy-to-clipboard button, matching the India
    panel already on schools.html."""
    lab = _html_escape(label, quote=True)
    val = _html_escape(str(value), quote=True)
    font = "font-mono " if mono else ""
    return f"""
                        <div class="flex justify-between gap-4 items-center"><dt class="text-blue-200/70">{lab}</dt>
                            <dd class="flex items-center gap-2"><span class="{font}font-semibold text-white text-right break-all">{val}</span>
                                <button type="button" @click="copy({_js_str(value)}, {_js_str(key)})" aria-label="{lab}" class="flex-none text-blue-200/70 hover:text-teal-300 transition">
                                    <svg x-show="copied !== {_js_str(key)}" class="w-4 h-4" fill="currentColor" viewBox="0 0 24 24"><path d="M16 1H4a2 2 0 0 0-2 2v14h2V3h12V1zm3 4H8a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h11a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2zm0 16H8V7h11v14z"/></svg>
                                    <svg x-show="copied === {_js_str(key)}" x-cloak class="w-4 h-4 text-teal-300" fill="currentColor" viewBox="0 0 24 24"><path d="M9 16.2 4.8 12l-1.4 1.4L9 19 21 7l-1.4-1.4L9 16.2z"/></svg>
                                </button></dd></div>"""


def _plain_row(label, value):
    return (f"""
                        <div class="flex justify-between gap-4"><dt class="text-blue-200/70">{_html_escape(label, quote=True)}</dt>"""
            f"""<dd class="font-semibold text-white text-right">{_html_escape(str(value), quote=True)}</dd></div>""")


def _india_panel(s, lang, lab):
    """The rupee route. A school with its own trust account gets that; the rest
    fall back to the shared Thaithamizh Kalvippani panel on the Schools page.

    Saran's rule (2026-08-24): direct to the school where one exists, because a
    rupee gift should not take a detour through the parent trust when the school
    can bank it itself.
    """
    direct = (s.get("donate") or {}).get("direct")
    head = f"""
                <div class="flex items-center gap-2 mb-1 text-teal-300">
                    <svg class="w-5 h-5 flex-none" fill="currentColor" viewBox="0 0 24 24"><path d="M12 2 2 7v2h20V7L12 2zM4 11v7H2v2h20v-2h-2v-7h-2v7h-3v-7h-2v7h-3v-7H6v7H4v-7z"/></svg>
                    <h3 class="text-sm font-bold uppercase tracking-widest">{_html_escape(lab['from_india'], quote=True)}</h3>
                    <span class="text-[10px] font-bold uppercase tracking-widest bg-teal-400 text-slate-950 rounded-full px-2 py-0.5">80G</span>
                </div>"""

    if not direct:
        # No account of its own: point at the TTKP panel, which is on the page
        # the visitor just came from.
        return f"""
            <div class="rounded-2xl bg-slate-950/50 ring-1 ring-white/15 p-5 text-left">{head}
                <p class="text-xs text-blue-100/80 leading-relaxed mb-4">{_html_escape(lab['via_ttkp'], quote=True)}</p>
                <a href="/{lang}/schools.html#india-donate" class="inline-flex items-center gap-1.5 text-sm font-bold text-teal-300 hover:text-teal-200 transition">
                    {_html_escape(lab['ttkp_panel_link'], quote=True)} <span aria-hidden="true">&#8594;</span>
                </a>
            </div>"""

    rows = [_plain_row(lab["acct_name"], direct.get("account_name_" + lang) or direct["account_name_ta"])]
    if direct.get("account_type_" + lang):
        rows.append(_plain_row(lab["acct_type"], direct["account_type_" + lang]))
    rows.append(_copy_row(lab["acct_number"], direct["account_number"], "acc"))
    if direct.get("bank_" + lang):
        rows.append(_plain_row(lab["bank"], direct["bank_" + lang]))
    rows.append(_copy_row(lab["ifsc"], direct["ifsc"], "ifsc"))
    if direct.get("upi"):
        rows.append(_copy_row(lab["upi"], direct["upi"], "upi"))
    if direct.get("tax_80g"):
        rows.append(_plain_row(lab["urn_80g"], direct["tax_80g"]))

    # How to claim the 80G receipt. Deliberately says "contact the school" and
    # nothing more: their own page asks for Aadhaar and PAN copies, and IEF's
    # site is not the place to solicit government ID.
    contacts = []
    if direct.get("receipt_whatsapp"):
        wa = re.sub(r"[^0-9]", "", direct["receipt_whatsapp"])
        contacts.append(f'<a href="https://wa.me/{wa}" target="_blank" rel="noopener" '
                        f'class="font-semibold text-teal-300 hover:text-teal-200 transition">WhatsApp</a>')
    if direct.get("receipt_email"):
        em = _html_escape(direct["receipt_email"], quote=True)
        contacts.append(f'<a href="mailto:{em}" class="font-semibold text-teal-300 hover:text-teal-200 '
                        f'transition break-all">{em}</a>')
    receipt = ""
    if contacts:
        receipt = (f"""
                <p class="text-[11px] text-blue-100/70 leading-relaxed mt-4 pt-4 border-t border-white/10">"""
                   f"""{_html_escape(lab['receipt_note'], quote=True)} {' &middot; '.join(contacts)}</p>""")

    own_page = ""
    if _safe_url(direct.get("url")):
        own_page = (f"""
                <p class="mt-3"><a href="{_html_escape(direct['url'], quote=True)}" target="_blank" rel="noopener" """
                    f"""class="inline-flex items-center gap-1.5 text-xs font-bold text-teal-300 hover:text-teal-200 transition">"""
                    f"""{_html_escape(lab['school_donate_page'], quote=True)} <span aria-hidden="true">&#8599;</span></a></p>""")

    return f"""
            <div class="rounded-2xl bg-slate-950/50 ring-1 ring-white/15 p-5 text-left"
                 x-data="{{ copied: '', copy(text, key) {{ navigator.clipboard.writeText(text); this.copied = key; setTimeout(() => this.copied = '', 1500); }} }}">{head}
                <p class="text-xs text-blue-100/80 leading-relaxed mb-4">{_html_escape(lab['direct_to_school'], quote=True)}</p>
                <dl class="space-y-2.5 text-sm">{''.join(rows)}
                </dl>{receipt}{own_page}
            </div>"""


def _donate_section(s, lang, lab, donate_url):
    """Two routes side by side: rupees to India, dollars through IEF's 501(c)(3).

    Both always render. A donor in India who lands here should not have to work
    out that the Stripe button charges in dollars, and a US donor should still
    see that the school banks its own rupee gifts.
    """
    india = _india_panel(s, lang, lab)
    return f"""
<!-- SUPPORT THIS SCHOOL -->
<section class="py-14 px-6 bg-slate-950">
    <div class="max-w-5xl mx-auto rounded-3xl hero-gradient p-8 md:p-10 shadow-xl">
        <div class="text-center mb-8">
            <h2 class="text-2xl md:text-3xl font-black text-white mb-3">{_html_escape(lab['support_heading'], quote=True)}</h2>
            <p class="text-blue-100 text-sm md:text-base leading-relaxed max-w-2xl mx-auto">{_html_escape(lab['support_body'], quote=True)}</p>
        </div>
        <div class="grid md:grid-cols-2 gap-4 items-start">{india}
            <div class="rounded-2xl bg-slate-950/50 ring-1 ring-white/15 p-5 text-left flex flex-col h-full">
                <div class="flex items-center gap-2 mb-1 text-teal-300">
                    <svg class="w-5 h-5 flex-none" fill="currentColor" viewBox="0 0 24 24"><path d="M20 4H4c-1.11 0-1.99.89-1.99 2L2 18c0 1.11.89 2 2 2h16c1.11 0 2-.89 2-2V6c0-1.11-.89-2-2-2zm0 14H4V6h16v12z"/></svg>
                    <h3 class="text-sm font-bold uppercase tracking-widest">{_html_escape(lab['from_us'], quote=True)}</h3>
                    <span class="text-[10px] font-bold uppercase tracking-widest bg-teal-400 text-slate-950 rounded-full px-2 py-0.5">501(c)(3)</span>
                </div>
                <p class="text-xs text-blue-100/80 leading-relaxed mb-5">{_html_escape(lab['usd_note'], quote=True)}</p>
                <a href="{_html_escape(donate_url, quote=True)}" target="_blank" rel="noopener"
                   class="mt-auto inline-flex items-center justify-center gap-2 bg-white text-blue-900 px-6 py-3.5 rounded-full font-bold hover:shadow-2xl hover:scale-[1.02] transition">
                    <svg class="w-5 h-5" fill="currentColor" viewBox="0 0 24 24"><path d="M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 5.42 4.42 3 7.5 3c1.74 0 3.41.81 4.5 2.09C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z"/></svg>
                    {_html_escape(lab['donate'], quote=True)}
                </a>
                <p class="text-[11px] text-blue-200/70 mt-3">{_html_escape(lab['donate_note'], quote=True)}</p>
            </div>
        </div>
    </div>
</section>
"""


def _page_description(s, lang):
    """Meta/OG description, assembled clause by clause so a record missing its
    year or its counts still reads as a sentence."""
    name = s.get("name_" + lang) or ""
    place = s.get("place_" + lang) or ""
    year = s.get("year_started")
    students = s.get("students", {}).get("total")
    teachers = s.get("staff", {}).get("teachers")
    if lang == "en":
        parts = [f"{name} is a Thaithamizh mother-tongue school" + (f" in {place}." if place else ".")]
        if year:
            parts.append(f"Started in {year}.")
        if students and teachers:
            parts.append(f"Today {teachers} teachers educate {students} children there.")
        elif students:
            parts.append(f"It educates {students} children.")
        parts.append("Supported by the International Educational Foundation.")
    else:
        parts = [(f"{place}-இல் உள்ள {name}" if place else name) + ", ஒரு தாய்த்தமிழ்ப் பள்ளி."]
        if year:
            parts.append(f"{year} ஆம் ஆண்டு தொடங்கப்பட்டது.")
        if students and teachers:
            parts.append(f"இன்று {teachers} ஆசிரியர்கள் {students} குழந்தைகளுக்குக் கல்வி வழங்குகின்றனர்.")
        elif students:
            parts.append(f"{students} குழந்தைகள் இங்கே கற்கின்றனர்.")
        parts.append("சர்வதேசக் கல்வி அறக்கட்டளையின் ஆதரவுடன் இயங்குகிறது.")
    return " ".join(parts)


def _school_jsonld(s, lang, canonical, og_image):
    """schema.org/School. 15 schools currently share one page's worth of search
    surface; this is the per-school replacement."""
    payload = {
        "@context": "https://schema.org",
        "@type": "School",
        "name": s.get("name_" + lang),
        "url": canonical,
        "description": _page_description(s, lang),
        "inLanguage": lang,
    }
    if og_image:
        payload["image"] = og_image
    address = s.get("address_" + lang)
    if address:
        payload["address"] = {"@type": "PostalAddress", "streetAddress": address,
                              "addressRegion": "Tamil Nadu", "addressCountry": "IN"}
    if s.get("phone"):
        payload["telephone"] = s["phone"]
    if s.get("email"):
        payload["email"] = s["email"]
    if s.get("year_started"):
        payload["foundingDate"] = str(s["year_started"])
    # sameAs must clear the same per-field host allowlist the visible links do.
    # Validating it as a generic URL let an off-allowlist "youtube" link through
    # into the structured data while the icon itself was correctly dropped.
    social = s.get("social") or {}
    same_as = []
    for field, value in (("social_youtube", social.get("youtube")),
                         ("social_facebook", social.get("facebook")),
                         ("social_instagram", social.get("instagram")),
                         ("website", s.get("website")),
                         ("ttkp_url", s.get("ttkp_url"))):
        url = _safe_url(value, _SOCIAL_HOSTS.get(field))
        if url and url.startswith("https://"):
            same_as.append(url)
    if same_as:
        payload["sameAs"] = same_as
    payload["parentOrganization"] = {
        "@type": "NGO",
        "name": "International Educational Foundation",
        "url": SITE_ORIGIN,
    }
    return _json_ld(payload)


def _school_fields(s, lang, lab):
    """Fields common to the card and the detail page, so the two can never
    disagree about a school's name, numbers, or links."""
    # English postal address geocodes most reliably; use it for the Maps query in both languages.
    addr_for_map = s.get("address_en") or s.get("address_ta")
    map_url = ("https://www.google.com/maps/search/?api=1&query=" +
               urllib.parse.quote(addr_for_map)) if addr_for_map else None
    return {
        "lang": lang,
        "slug": s["slug"],
        "name": s.get("name_" + lang),
        "place": s.get("place_" + lang),
        "address": s.get("address_" + lang),
        "map_url": map_url,
        "page_url": f"/{lang}/schools/{s['slug']}.html",
        "year_started": s.get("year_started"),
        "students_total": s.get("students", {}).get("total"),
        # Cards show teachers + support staff. part_time is collected on the intake
        # form but deliberately NOT rendered: Saran will decide whether to surface
        # part-time teachers once the first round of responses shows how many
        # schools actually have them (2026-08-13).
        "teachers_total": s.get("staff", {}).get("teachers"),
        "support_total": s.get("staff", {}).get("support"),
        "phone": s.get("phone"),
        "email": s.get("email"),
        "chairman": s.get("chairman_" + lang),
        "founder": s.get("founder_" + lang),
        "photo": s.get("photo"),
        "has_photo": "1" if _asset_exists(s.get("photo")) else None,
        "social_youtube": s.get("social", {}).get("youtube"),
        "social_facebook": s.get("social", {}).get("facebook"),
        "social_instagram": s.get("social", {}).get("instagram"),
        "website": s.get("website"),
        "ttkp_url": s.get("ttkp_url"),
        "est_label": lab["est"],
        "students_label": _count_label(lab, "students", s.get("students", {}).get("total")),
        "teachers_label": _count_label(lab, "teachers", s.get("staff", {}).get("teachers")),
        "support_label": _count_label(lab, "support", s.get("staff", {}).get("support")),
        "chairman_label": lab["chairman"], "founder_label": lab["founder"],
        "phone_label": lab["phone"], "email_label": lab["email"],
        "visit_label": lab["visit"], "map_label": lab["map"],
        "website_label": lab["website"],
    }


def render_school_cards(lang):
    data = _load_schools()
    lab = SCHOOL_LABELS[lang]
    cards = [_render_template(SCHOOL_CARD_TEMPLATE, _school_fields(s, lang, lab))
             for s in data["schools"]]
    print(f"  -> Generated {len(cards)} school cards ({lang})")
    return "\n".join(cards)


def render_school_page(s, lang, data):
    """One school, one language. Returns HTML with SSI includes still unresolved."""
    lab = SCHOOL_LABELS[lang]
    slug = s["slug"]
    fields = _school_fields(s, lang, lab)

    canonical = _public_url(lang, f"schools/{slug}.html")
    cover = _hero_image(s)
    og_image = f"{SITE_ORIGIN}{cover}" if cover else f"{SITE_ORIGIN}/assets/logo.webp"
    name, place = fields["name"] or "", fields["place"] or ""
    alt = f"{name} - {place}" if place else name

    tiles, tile_count = _stat_tiles(s, lab)
    stripe = data["_meta"]["shared_stripe_link"]
    donate_ref = (s.get("donate") or {}).get("ref")
    donate_url = f"{stripe}?client_reference_id={urllib.parse.quote(donate_ref)}" if donate_ref else stripe

    fields.update({
        "page_title": f"{name} - {place} | {lab['brand']}" if place else f"{name} | {lab['brand']}",
        "page_description": _page_description(s, lang),
        "canonical_url": canonical,
        "alt_en_url": _public_url("en", f"schools/{slug}.html"),
        "alt_ta_url": _public_url("ta", f"schools/{slug}.html"),
        "og_locale": lab["og_locale"],
        "og_image": og_image,
        "hero_image": cover,
        "has_hero": "1" if cover else None,
        "jsonld": _school_jsonld(s, lang, canonical, og_image if cover else None),
        "stat_tiles": tiles,
        "stats_cols": tile_count or 5,
        "has_stats": "1" if tiles else None,
        "about_label": lab["about"], "contact_label": lab["contact"],
        "address_label": lab["address"], "follow_label": lab["follow"],
        "ttkp_label": lab["ttkp"], "all_schools_label": lab["all_schools"],
        "has_links": "1" if any(fields.get(k) for k in
                                ("website", "social_youtube", "social_facebook", "social_instagram")) else None,
        "gallery_section": _gallery_section(_school_photos(s, lang), alt, lab),
        "videos_section": _videos_section(_school_videos(s, lang), lab),
        "donate_section": _donate_section(s, lang, lab, donate_url),
    })
    with open(school_page_path, encoding="utf-8") as f:
        template = f.read()
    return _render_template(template, fields)


school_marker = re.compile(r"<!--#\s*school-cards\s+lang=[\"'](\w+)[\"']\s*-->")


# ── Language toggle ──────────────────────────────────────────────────
# The nav partials carry <!--#lang-toggle lang="en"--> instead of a hard-coded
# link. A partial doesn't know which page it is being inlined into, so the
# marker is swapped after includes are resolved, once the page path is known.
# The old link always went to /ta (the home page) and readers had to find
# their page again (2026-12-11). The other-language link keeps any #section
# the reader is on, e.g. /en/index.html#mission -> /ta/index.html#mission.
lang_toggle_marker = re.compile(r"<!--#\s*lang-toggle\s+lang=[\"'](\w+)[\"']\s*-->")

_LANG_TOGGLE_TEXT = {
    "en": {"group": "Language", "to_en": "Read in English", "to_ta": "Read in Tamil"},
    "ta": {"group": "மொழி", "to_en": "ஆங்கிலத்தில் படிக்க", "to_ta": "தமிழில் படிக்க"},
}


def render_lang_toggle(lang, rel_path):
    """EN | தமிழ் pill. The current language is a filled label; the other links
    to the same page in that language. IEF blue, after the f-section toggle."""
    text = _LANG_TOGGLE_TEXT[lang]
    target = "" if rel_path == "index.html" else rel_path
    parts = []
    for code, label in (("en", "EN"), ("ta", "தமிழ்")):
        if code == lang:
            parts.append(f'<span class="px-3 py-1 bg-blue-600 text-white" lang="{code}" aria-current="true">{label}</span>')
        else:
            href = _html_escape(f"/{code}/{target}", quote=True)
            title = _html_escape(text[f"to_{code}"], quote=True)
            parts.append(
                f'<a href="{href}" hreflang="{code}" lang="{code}" title="{title}" '
                "onclick=\"this.href=this.href.split('#')[0]+location.hash\" "
                f'class="px-3 py-1 text-blue-600 hover:bg-blue-50 transition">{label}</a>')
    group = _html_escape(text["group"], quote=True)
    return (f'<div class="flex flex-none rounded-full border-2 border-blue-600 overflow-hidden '
            f'text-xs sm:text-sm font-bold leading-5" role="group" aria-label="{group}">'
            + "".join(parts) + "</div>")


def finish_page(html, lang, rel_path):
    """Last pass on every built page: fill in the language toggle."""
    return lang_toggle_marker.sub(lambda m: render_lang_toggle(m.group(1), rel_path), html)


# ── Programs ─────────────────────────────────────────────────────────
# Program pages are authored HTML (en/ + ta/), but the school list on each one
# comes from html/data/programs.json joined to schools.json, so the 15 names
# are never typed twice. Marker: <!--#program-schools slug="..." lang="en"-->.
# programs.json is published: it holds counts only, never a teacher's name.
programs_data_path = os.path.join(source_dir, "data", "programs.json")
program_schools_marker = re.compile(
    r"<!--#\s*program-schools\s+slug=[\"']([\w-]+)[\"']\s+lang=[\"'](\w+)[\"']\s*-->")

PROGRAM_LABELS = {
    "en": {"teachers": ("teacher", "teachers"), "up_to": "Up to {n} teachers"},
    "ta": {"teachers": ("ஆசிரியர்", "ஆசிரியர்கள்"), "up_to": "{n} ஆசிரியர்கள் வரை"},
}


def render_program_schools(slug, lang):
    with open(programs_data_path, encoding="utf-8") as f:
        programs = {p["slug"]: p for p in json.load(f)["programs"]}
    if slug not in programs:
        raise SystemExit(f"❌ programs.json has no program '{slug}'")
    program = programs[slug]
    schools = {s["slug"]: s for s in _load_schools()["schools"]}
    lab = PROGRAM_LABELS[lang]
    rows = []
    for entry in program["schools"]:
        s = schools.get(entry["school"])
        if s is None:
            raise SystemExit(f"❌ programs.json ({slug}): unknown school slug '{entry['school']}'")
        n = entry.get("teachers")
        if n is None:
            count = lab["up_to"].format(n=program["max_teachers_per_school"])
        else:
            count = f"{int(n)} {lab['teachers'][0 if int(n) == 1 else 1]}"
        name = _html_escape(s.get(f"name_{lang}") or s["name_en"], quote=True)
        place = _html_escape(s.get(f"place_{lang}") or s.get("place_en") or "", quote=True)
        href = _html_escape(f"/{lang}/schools/{s['slug']}.html", quote=True)
        rows.append(
            f'\n            <li><a href="{href}" class="group flex flex-col items-start gap-2 sm:flex-row sm:items-center sm:justify-between sm:gap-4 '
            f'rounded-2xl bg-white/5 ring-1 ring-white/10 hover:ring-blue-400/60 hover:bg-white/10 transition px-5 py-4">'
            f'\n                <span class="min-w-0"><span class="block font-bold text-white group-hover:text-blue-300 transition">{name}</span>'
            f'\n                <span class="block text-sm text-slate-400">{place}</span></span>'
            f'\n                <span class="flex-none text-xs font-bold uppercase tracking-wider text-teal-300 bg-teal-400/10 rounded-full px-3 py-1">'
            f'{_html_escape(count, quote=True)}</span></a></li>')
    print(f"  -> Listed {len(rows)} schools for program {slug} ({lang})")
    return "".join(rows)

print("🚀 Starting Production Build Pipeline...")
print(f"📄 Code Directory:   {source_dir}")
print(f"🖼️ Media Directory:  {assets_src}")
print(f"📦 Output Target:     {build_dir}\n")

# Every authored page, compiled for both languages. This used to be four
# copy-pasted blocks plus two list-driven ones; the per-school detail pages take
# the page count from 10 to 40, so the list is now the only way pages are added.
# Add a page here and it is built in en/ and ta/ together — bilingual parity by
# construction rather than by remembering.
LANGS = ("en", "ta")
PAGES = ["index.html", "gallery.html", "schools.html", "programs.html",
         "programs/teacher-support-2027.html", "privacy.html", "terms.html"]

# Relative paths (no language prefix) that will go into sitemap.xml. Each one
# exists in both languages and the two are declared as hreflang alternates.
sitemap_paths = list(PAGES)

for lang_dir in LANGS:
    for page in PAGES:
        print(f"\nCompiling {lang_dir}/{page}...")
        compiled = process_file(os.path.join(source_dir, lang_dir, page))
        # Schools page only: swap the marker for the generated card list.
        compiled = school_marker.sub(lambda m: render_school_cards(m.group(1)), compiled)
        # Program pages: the school list comes from programs.json.
        compiled = program_schools_marker.sub(
            lambda m: render_program_schools(m.group(1), m.group(2)), compiled)
        compiled = finish_page(compiled, lang_dir, page)
        out_path = os.path.join(build_dir, lang_dir, page)
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(compiled)

# Per-school detail pages: /en/schools/<slug>.html + the /ta/ mirror, generated
# from schools.json exactly like the cards are. Fields are substituted before
# SSI resolution so one template can pull the right nav and footer.
print("\nCompiling per-school detail pages...")
_schools = _load_schools()["schools"]
for lang_dir in LANGS:
    out_dir = os.path.join(build_dir, lang_dir, "schools")
    os.makedirs(out_dir, exist_ok=True)
    for school in _schools:
        page_html = finish_page(process_content(render_school_page(school, lang_dir, _load_schools())),
                                lang_dir, f"schools/{school['slug']}.html")
        with open(os.path.join(out_dir, school["slug"] + ".html"), "w", encoding="utf-8") as f:
            f.write(page_html)
    print(f"  -> Generated {len(_schools)} school pages ({lang_dir})")
sitemap_paths += [f"schools/{s['slug']}.html" for s in _schools]

# sitemap.xml + robots.txt. The whole point of giving each school its own page
# is search surface, and neither file existed before.
_sitemap = ['<?xml version="1.0" encoding="UTF-8"?>',
            '<urlset xmlns="http://www.sitemap' + 's.org/schemas/sitemap/0.9" '
            'xmlns:xhtml="http://www.w3.org/1999/xhtml">']
for path in sitemap_paths:
    for lang_dir in LANGS:
        _sitemap.append("  <url>")
        _sitemap.append(f"    <loc>{_public_url(lang_dir, path)}</loc>")
        for alt in LANGS:
            _sitemap.append(f'    <xhtml:link rel="alternate" hreflang="{alt}" '
                            f'href="{_public_url(alt, path)}"/>')
        _sitemap.append(f'    <xhtml:link rel="alternate" hreflang="x-default" '
                        f'href="{_public_url("en", path)}"/>')
        _sitemap.append("  </url>")
_sitemap.append("</urlset>")
with open(os.path.join(build_dir, "sitemap.xml"), "w", encoding="utf-8") as f:
    f.write("\n".join(_sitemap) + "\n")
with open(os.path.join(build_dir, "robots.txt"), "w", encoding="utf-8") as f:
    f.write(f"User-agent: *\nAllow: /\n\nSitemap: {SITE_ORIGIN}/sitemap.xml\n")
print(f"\n🔎 Wrote sitemap.xml ({len(sitemap_paths) * len(LANGS)} URLs) and robots.txt")


# 5. Create Root Redirect File
root_index_content = """<!DOCTYPE html>
<html>
<head>
    <meta http-equiv="refresh" content="0; url=/en/">
    <link rel="icon" href="/assets/favicon.ico" sizes="any">
    <script type="text/javascript">
        window.location.href = "/en/"
    </script>
    <title>International Educational Foundation</title>
</head>
<body>
    <p>Redirecting to the main page... If you are not forwarded, <a href="/en/">click here</a>.</p>
</body>
</html>
"""
with open(os.path.join(build_dir, "index.html"), "w", encoding="utf-8") as f:
    f.write(root_index_content)

# 6. Pull media assets from the 1TB HDD volume
if os.path.exists(assets_src):
    print(f"\n📦 Copying production media assets from HDD vault ({assets_src})...")
    shutil.copytree(assets_src, assets_dst)
    print(f"✅ Successfully compiled {len(os.listdir(assets_dst))} media assets.")
    # Also place favicon.ico at the site root so bare /favicon.ico requests resolve.
    root_favicon = os.path.join(assets_src, "favicon.ico")
    if os.path.exists(root_favicon):
        shutil.copy(root_favicon, os.path.join(build_dir, "favicon.ico"))
        print("✅ Placed favicon.ico at site root.")
else:
    print(f"\n⚠️  Media directory not found at {assets_src}")
    print(f"   Skipping assets — existing Cloudflare CDN assets will be preserved.")
    print(f"   (Run deploy.sh locally to do a full asset deploy)")

print(f"\n🎉 Build Complete! Clean production distribution compiled at: {build_dir}")

