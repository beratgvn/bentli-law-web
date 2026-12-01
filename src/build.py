"""Bentli Law — static site builder.
Writes dist/: one-page home (EN), Privacy Policy and Terms of Use pages, assets, contact form handler, SEO files.
Usage: python3 build.py   (other languages exist in content.py; BUILD_LANGS decides what is published)"""
import html, json, math, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(__file__))
from content import C, PATHS, LANG_NAMES, LANGUAGE_LINE, EMAIL, PHONE, INSTAGRAM, ADDRESS, ADDRESS_ONELINE, TEAM_EMAILS

BUILD_LANGS = ["en"]
SITE = "https://bentlilaw.com/"
SRC = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SRC)
DIST = os.path.join(ROOT, "dist")
LOGO_DIR = os.path.join(SRC, "logo")      # Dayanak lockups (outlined Gilroy), from the logo package
FONT_DIR = os.path.join(SRC, "fonts")     # self-hosted OFL fonts (Manrope, Cormorant Garamond) + licences
PREVIEW = os.environ.get("PREVIEW") == "1"  # preview copy (e.g. GitHub Pages): hidden from search engines
VERSION = "1"


def esc(s, quote=False):
    return html.escape(s, quote=quote)


def inline_md(s):
    """**bold** only; everything else escaped"""
    s = esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(info@bentlilaw\.com)", r'<a href="mailto:\1">\1</a>', s)
    return s


# ── logo / mark ──────────────────────────────────────────────────────────────
def svg_parts(name):
    s = open(os.path.join(LOGO_DIR, name)).read()
    vb = re.search(r'viewBox="([^"]+)"', s).group(1)
    ds = re.findall(r'<path id="[^"]+" d="([^"]+)"', s)
    return vb, ds


LOCK_VB, LOCK_D = svg_parts("bentli-law-yatay-siyah.svg")
STACK_VB, STACK_D = svg_parts("bentli-law-dikey-siyah.svg")   # [mark, BENTLI, LAW]


def intro_svg():
    """Vertical lockup split into parts for the opening scroll sequence:
    two upright columns -> the left one leans onto the right (15°, as in the logo) -> BENTLI -> LAW."""
    up_d, slab_d = STACK_D[0].split("ZM")
    up_d, slab_d = up_d + "Z", "M" + slab_d
    x, y, w, h = (float(v) for v in STACK_VB.split())
    return (f'<svg class="intro-logo" viewBox="{x} {y - 4} {w} {h + 8}" fill="currentColor" aria-hidden="true" '
            f'xmlns="http://www.w3.org/2000/svg">'
            f'<g class="col col--r"><path d="{up_d}"/></g>'
            f'<g class="col col--l"><path class="slab" d="{slab_d}"/></g>'
            f'<path class="w w--name" d="{STACK_D[1]}"/><path class="w w--law" d="{STACK_D[2]}"/></svg>')


def logo_svg(cls="", label="Bentli Law"):
    paths = "".join(f'<path d="{d}"/>' for d in LOCK_D)
    return (f'<svg class="{cls}" viewBox="{LOCK_VB}" role="img" aria-label="{esc(label, True)}" fill="currentColor"'
            f' xmlns="http://www.w3.org/2000/svg">{paths}</svg>')


# Dayanak mark on its 256 grid: upright 158..192 x 32..224, slab leaning 15° with a 9-unit gap
SH = 192 * math.tan(math.radians(15))
TRX = 158 - 9
BRX = TRX - SH * (224 - 40) / 192
SLAB = f"M{TRX - 34:.2f} 40L{TRX:.2f} 40L{BRX:.2f} 224L{BRX - 34:.2f} 224Z"
UPRIGHT = "M158 32H192V224H158Z"
MARK_VB = f"{BRX - 34:.2f} 32 {192 - (BRX - 34):.2f} 192"


def mark_svg(cls="", hero=False):
    if hero:
        body = f'<path class="upright" d="{UPRIGHT}"/><path class="slab" d="{SLAB}"/>'
    else:
        body = f'<path d="{UPRIGHT}"/><path d="{SLAB}"/>'
    return f'<svg class="{cls}" viewBox="{MARK_VB}" aria-hidden="true" fill="currentColor" xmlns="http://www.w3.org/2000/svg">{body}</svg>'


ICON_THEME = ('<svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="8.25" fill="none" stroke="currentColor" stroke-width="1.5"/>'
              '<path d="M10 1.75a8.25 8.25 0 0 1 0 16.5Z" fill="currentColor"/></svg>')
ICON_MENU = ('<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M2 6.5h16M2 13.5h16" stroke="currentColor" stroke-width="1.5"/></svg>')
ICON_CLOSE = ('<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M4 4l12 12M16 4L4 16" stroke="currentColor" stroke-width="1.5"/></svg>')
ARROW = '<span class="arrow" aria-hidden="true">→</span>'
SECTION_IDS = ["practice", "approach", "team", "contact"]


# ── shared chrome ────────────────────────────────────────────────────────────
def rel(prefix, path):
    return (prefix + path) or "./"


def head(lang, page, prefix, title, description, canonical, alternates, extra=""):
    t = C[lang]
    alt = "".join(f'<link rel="alternate" hreflang="{l}" href="{SITE}{p}">' for l, p in alternates)
    if alternates:
        alt += f'<link rel="alternate" hreflang="x-default" href="{SITE}{dict(alternates).get("en", "")}">'
    i18n = json.dumps(dict(toLight=t["ui"]["to_light"], toDark=t["ui"]["to_dark"], bioMore=t["ui"]["bio_more"],
                           bioLess=t["ui"]["bio_less"], required=t["ui"]["required"], failed=t["ui"]["failed"],
                           sending=t["ui"]["sending"]), ensure_ascii=False)
    robots = '\n<meta name="robots" content="noindex, nofollow">' if PREVIEW else ""
    # home page opens on the intro: hide the header logo from the first paint (site.js takes over)
    intro_flag = (';if(!(window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches))d.classList.add("at-intro")'
                  if page == "home" else "")
    return f"""<!doctype html>
<html lang="{lang}" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">{robots}
<title>{esc(title)}</title>
<meta name="description" content="{esc(description, True)}">
<link rel="canonical" href="{SITE}{canonical}">
{alt}
<meta name="theme-color" content="#0c0c0c">
<meta name="format-detection" content="telephone=no">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Bentli Law">
<meta property="og:title" content="{esc(title, True)}">
<meta property="og:description" content="{esc(description, True)}">
<meta property="og:url" content="{SITE}{canonical}">
<meta property="og:image" content="{SITE}assets/img/og.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="{dict(en='en_US', tr='tr_TR', ru='ru_RU', es='es_US')[lang]}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{prefix}assets/img/favicon.svg" type="image/svg+xml">
<link rel="icon" href="{prefix}favicon.ico" sizes="32x32">
<link rel="apple-touch-icon" href="{prefix}assets/img/apple-touch-icon.png">
<link rel="preload" href="{prefix}assets/fonts/manrope-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<script>!function(){{var t;try{{t=localStorage.getItem("bl-theme")}}catch(e){{}}var d=document.documentElement;d.setAttribute("data-theme",t==="light"?"light":"dark");d.classList.add("js"){intro_flag}}}();</script>
<link rel="stylesheet" href="{prefix}assets/css/site.css?v={VERSION}">
<script>window.BL={i18n};</script>
{extra}
</head>"""


def header(lang, prefix, on_home):
    t = C[lang]
    base = "" if on_home else rel(prefix, PATHS[lang]["home"])
    nav = "".join(f'<a href="{base}#{sid}">{esc(lbl)}</a>' for sid, lbl in zip(SECTION_IDS, t["nav"]))
    home_href = "#top" if on_home else rel(prefix, PATHS[lang]["home"])
    theme_lbl = esc(t["ui"]["to_light"], True)
    return f"""<a class="skip" href="#main">{esc(t['ui']['skip'])}</a>
<header class="site-header{'' if on_home else ' is-solid'}">
  <div class="container">
    <a class="brand" href="{home_href}" aria-label="Bentli Law">{logo_svg()}</a>
    <nav class="nav" aria-label="Main">{nav}</nav>
    <div class="head-tools">
      <button class="icon-btn theme-btn" type="button" aria-label="{theme_lbl}" title="{theme_lbl}">{ICON_THEME}</button>
      <a class="btn btn--sm" href="{base}#contact">{esc(t['cta'])}</a>
      <button class="icon-btn menu-btn" type="button" aria-label="{esc(t['ui']['menu'], True)}" aria-controls="menu" aria-expanded="false">{ICON_MENU}</button>
    </div>
  </div>
</header>
<div class="menu" id="menu" aria-hidden="true" role="dialog" aria-label="{esc(t['ui']['menu'], True)}">
  <div class="menu-top">
    <a class="brand" href="{home_href}" aria-label="Bentli Law" data-close>{logo_svg()}</a>
    <button class="icon-btn" type="button" data-close aria-label="{esc(t['ui']['close'], True)}">{ICON_CLOSE}</button>
  </div>
  <nav aria-label="Mobile">{nav}</nav>
  <a class="btn" href="{base}#contact">{esc(t['cta'])}</a>
</div>"""


def footer(lang, prefix, on_home):
    t = C[lang]
    f = t["footer"]
    base = "" if on_home else rel(prefix, PATHS[lang]["home"])
    nav = "".join(f'<a href="{base}#{sid}">{esc(lbl)}</a>' for sid, lbl in zip(SECTION_IDS, t["nav"]))
    phone = f'<a href="tel:{re.sub(r"[^0-9+]", "", PHONE)}">{esc(PHONE)}</a>' if PHONE else ""
    return f"""<footer class="site-footer">
  <div class="container">
    <div class="foot-top">
      <div class="foot-brand">{logo_svg()}</div>
      <nav class="foot-nav" aria-label="Footer">{nav}</nav>
      <div class="foot-contact">
        <a href="mailto:{EMAIL}">{EMAIL}</a>
        {phone}
        <span>{esc(ADDRESS_ONELINE)}</span>
        <a href="{INSTAGRAM[1]}" target="_blank" rel="noopener">Instagram {esc(INSTAGRAM[0])}</a>
      </div>
    </div>
    <div class="legal-lines">
      <p>{esc(f['license'])}</p>
      <p>{esc(f['disclaimer'])}</p>
    </div>
    <div class="foot-bottom">
      <span>{esc(f['copyright'])}</span>
      <nav aria-label="Legal"><a href="{rel(prefix, PATHS[lang]['privacy'])}">{esc(f['privacy'])}</a><a href="{rel(prefix, PATHS[lang]['terms'])}">{esc(f['terms'])}</a></nav>
    </div>
  </div>
</footer>"""


def mbar(lang, prefix, on_home):
    t = C[lang]
    base = "" if on_home else rel(prefix, PATHS[lang]["home"])
    call = f'<a class="btn btn--ghost" href="tel:{re.sub(r"[^0-9+]", "", PHONE)}">{esc(t["ui"]["phone_l"])}</a>' if PHONE else ""
    return f'<div class="mbar">{call}<a class="btn" href="{base}#contact">{esc(t["cta"])}</a></div>'


def tail(prefix):
    return f'<script src="{prefix}assets/js/site.js?v={VERSION}" defer></script>\n</body>\n</html>\n'


# ── home page ────────────────────────────────────────────────────────────────
def consent_html(text, lang, prefix):
    def link(m):
        kind, label = m.group(1), m.group(2)
        return f'<a href="{rel(prefix, PATHS[lang][kind])}" target="_blank" rel="noopener">{esc(label)}</a>'
    parts = re.split(r"(\{(?:privacy|terms):[^}]+\})", text)
    out = ""
    for p in parts:
        m = re.fullmatch(r"\{(privacy|terms):([^}]+)\}", p)
        out += link(m) if m else esc(p)
    return out


def consent_plain(text):
    return re.sub(r"\{(?:privacy|terms):([^}]+)\}", r"\1", text)


def home(lang):
    t = C[lang]
    prefix = "../" * PATHS[lang]["home"].count("/")
    h, fm, pr, ap, tm, ct = t["hero"], t["firm"], t["practice"], t["approach"], t["team"], t["contact"]
    alternates = [(l, PATHS[l]["home"]) for l in BUILD_LANGS] if len(BUILD_LANGS) > 1 else []

    ld = {
        "@context": "https://schema.org", "@type": "LegalService", "name": "Bentli Law LLC",
        "url": SITE, "email": EMAIL, "image": SITE + "assets/img/og.jpg", "logo": SITE + "assets/img/logo.png",
        "description": C["en"]["description"],
        "address": {"@type": "PostalAddress", "streetAddress": "181 W Madison St, Suite 4700", "addressLocality": "Chicago",
                    "addressRegion": "IL", "postalCode": "60602", "addressCountry": "US"},
        "areaServed": {"@type": "Country", "name": "United States"},
        "knowsLanguage": ["en", "tr", "ru", "es"],
        "sameAs": [INSTAGRAM[1]],
    }
    if PHONE:
        ld["telephone"] = PHONE
    extra = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'

    out = [head(lang, "home", prefix, t["title"], t["description"], PATHS[lang]["home"], alternates, extra),
           '<body id="top">', header(lang, prefix, True), '<main id="main">']

    # opening sequence (decorative, scroll-driven; skipped without JS or with reduced motion)
    out.append(f"""<div class="intro" aria-hidden="true">
  <div class="intro-stage">
    {intro_svg()}
    <span class="intro-hint"><i></i>Scroll</span>
  </div>
</div>""")

    # hero
    out.append(f"""<section class="hero" aria-labelledby="hero-title">
  <div class="container">
    <div class="hero-main">
    {mark_svg("hero-mark", hero=True)}
    <p class="eyebrow" data-in="1">{esc(h['eyebrow'])}</p>
    <h1 id="hero-title" data-in="2"><span class="l">{esc(h['title'][0])}</span><span class="l serif">{esc(h['title'][1])}</span></h1>
    <p class="sub" data-in="3">{esc(h['sub'])}</p>
    <div class="actions" data-in="4">
      <a class="btn" href="#contact">{esc(h['btn1'])}</a>
      <a class="btn btn--ghost" href="#practice">{esc(h['btn2'])}</a>
    </div>
    </div>
    <div class="hero-foot" data-in="5">
      <span>{esc(LANGUAGE_LINE)}</span>
      <a class="scroll-cue" href="#firm" aria-label="{esc(fm['label'], True)}"><i></i>{esc(fm['label'])}</a>
    </div>
  </div>
</section>""")

    # the firm
    facts = "".join(f'<div class="fact"><h3>{esc(a)}</h3><p>{esc(b)}</p></div>' for a, b in fm["boxes"])
    paras = "".join(f'<p class="lede">{esc(p)}</p>' for p in fm["p"])
    out.append(f"""<section class="section firm" id="firm" aria-labelledby="firm-title">
  <div class="container grid">
    <div class="firm-head" data-reveal><span class="label">{esc(fm['label'])}</span><h2 class="h2" id="firm-title">{esc(fm['title'])}</h2></div>
    <div class="firm-body" data-reveal>{paras}</div>
    <div class="facts" data-reveal>{facts}</div>
  </div>
</section>""")

    # practice areas
    cards = ""
    for i, (title, desc, items) in enumerate(pr["cards"], 1):
        lis = "".join(f"<li>{esc(x)}</li>" for x in items)
        cards += (f'<article class="card" data-reveal><span class="num">{i:02d}</span><h3>{esc(title)}</h3>'
                  f'<p class="desc">{esc(desc)}</p><ul>{lis}</ul></article>')
    out.append(f"""<section class="section practice" id="practice" aria-labelledby="practice-title">
  <div class="container">
    <div class="sec-head" data-reveal><div class="h"><span class="label">{esc(pr['label'])}</span><h2 class="h2" id="practice-title">{esc(pr['title'])}</h2></div>
      <p class="lede">{esc(pr['intro'])}</p></div>
    <div class="cards">{cards}</div>
    <div class="closing" data-reveal><p>{esc(pr['closing'])}</p><a class="link" href="#contact">{esc(pr['link'])} {ARROW}</a></div>
  </div>
</section>""")

    # approach
    steps = "".join(f'<div class="step" data-reveal><h3>{esc(a)}</h3><p>{esc(b)}</p></div>'
                    for a, b in ap["items"])
    out.append(f"""<section class="section approach" id="approach" aria-labelledby="approach-title">
  <div class="container">
    <div class="sec-head" data-reveal><div class="h"><span class="label">{esc(ap['label'])}</span><h2 class="h2" id="approach-title">{esc(ap['title'])}</h2></div></div>
    <div class="steps">{steps}</div>
  </div>
</section>""")

    # team
    people = ""
    for p in tm["people"]:
        img_src = os.path.join(SRC, "img", f"team-{p['key']}.jpg")
        if os.path.exists(img_src):
            photo = f'<img src="{prefix}assets/img/team-{p["key"]}.jpg" alt="{esc(p["name"], True)}" loading="lazy" width="800" height="1000">'
        else:
            photo = f'<div class="ph">{mark_svg()}<span>{esc(t["ui"]["portrait"])}</span></div>'
        first, rest = p["bio"][0], p["bio"][1:]
        more = "".join(f"<p>{esc(x)}</p>" for x in rest)
        email = TEAM_EMAILS[p["key"]]
        people += f"""<article class="person" data-reveal>
      <div class="photo">{photo}</div>
      <h3>{esc(p['name'])}</h3>
      <p class="role">{esc(p['role'])}</p>
      <p class="small">{esc(p['small'])}</p>
      <dl class="meta"><div><dt>{esc(t['ui']['langs'])}</dt><dd>{esc(p['langs'])}</dd></div><div><dt>{esc(t['ui']['email_l'])}</dt><dd><a href="mailto:{email}">{email}</a></dd></div></dl>
      <div class="bio"><p>{esc(first)}</p><details><summary><span class="pm" aria-hidden="true"></span><span class="t">{esc(t['ui']['bio_more'])}</span></summary><div>{more}</div></details></div>
    </article>"""
    out.append(f"""<section class="section team" id="team" aria-labelledby="team-title">
  <div class="container">
    <div class="sec-head" data-reveal><div class="h"><span class="label">{esc(tm['label'])}</span><h2 class="h2" id="team-title">{esc(tm['title'])}</h2></div></div>
    <div class="people">{people}</div>
  </div>
</section>""")

    # contact
    fl = ct["fields"]
    sel = esc(t["ui"]["select"])
    lang_opts = "".join(f"<option>{esc(LANG_NAMES[l])}</option>" for l in ["en", "tr", "ru", "es"])
    topic_opts = "".join(f"<option>{esc(x)}</option>" for x in ct["topics"])
    c1, c2, c3 = ct["consent"]
    phone_row = (f'<div><dt>{esc(t["ui"]["phone_l"])}</dt><dd><a href="tel:{re.sub(r"[^0-9+]", "", PHONE)}">{esc(PHONE)}</a></dd></div>'
                 if PHONE else "")
    addr = "<br>".join(esc(x) for x in ADDRESS)
    req = '<span class="req" aria-hidden="true"> *</span>'
    out.append(f"""<section class="section contact" id="contact" aria-labelledby="contact-title">
  <div class="container grid">
    <div class="contact-info" data-reveal>
      <span class="label">{esc(ct['label'])}</span>
      <h2 class="h2" id="contact-title">{esc(ct['title'])}</h2>
      <p class="lede">{esc(ct['text'])}</p>
      <dl class="info">
        <div><dt>{esc(t['ui']['email_l'])}</dt><dd><a href="mailto:{EMAIL}">{EMAIL}</a></dd></div>
        {phone_row}
        <div><dt>{esc(t['ui']['address_l'])}</dt><dd>{addr}<p class="note">{esc(ct['by_appt'])}</p></dd></div>
        <div><dt>Instagram</dt><dd><a href="{INSTAGRAM[1]}" target="_blank" rel="noopener">{esc(INSTAGRAM[0])}</a></dd></div>
      </dl>
    </div>
    <div class="contact-form form-wrap" data-reveal>
      <form action="{prefix}send.php" method="post" novalidate>
        <div class="fields">
          <div class="field"><label for="f-name">{esc(fl['name'])}{req}</label><input id="f-name" name="name" type="text" autocomplete="name" required></div>
          <div class="field"><label for="f-email">{esc(fl['email'])}{req}</label><input id="f-email" name="email" type="email" autocomplete="email" required></div>
          <div class="field"><label for="f-phone">{esc(fl['phone'])}</label><input id="f-phone" name="phone" type="tel" autocomplete="tel"></div>
          <div class="field"><label for="f-lang">{esc(fl['lang'])}</label><select id="f-lang" name="preferred_language"><option value="">{sel}</option>{lang_opts}</select></div>
          <div class="field field--full"><label for="f-topic">{esc(fl['topic'])}</label><select id="f-topic" name="topic"><option value="">{sel}</option>{topic_opts}</select></div>
          <div class="field field--full"><label for="f-msg">{esc(fl['message'])}{req}</label><textarea id="f-msg" name="message" rows="6" required></textarea></div>
        </div>
        <div class="checks">
          <label class="check"><input type="checkbox" name="consent_terms" value="yes" required><span>{consent_html(c1, lang, prefix)}</span></label>
          <label class="check"><input type="checkbox" name="consent_sms" value="yes"><span>{esc(c2)}</span></label>
          <label class="check"><input type="checkbox" name="consent_news" value="yes"><span>{esc(c3)}</span></label>
        </div>
        <input type="hidden" name="consent_terms_text" value="{esc(consent_plain(c1), True)}">
        <input type="hidden" name="consent_sms_text" value="{esc(c2, True)}">
        <input type="hidden" name="consent_news_text" value="{esc(c3, True)}">
        <input type="hidden" name="page" value="{SITE}{PATHS[lang]['home']}">
        <input type="hidden" name="t" value="">
        <div class="hp" aria-hidden="true"><label>Company<input type="text" name="company" tabindex="-1" autocomplete="off"></label></div>
        <p class="form-note">{esc(ct['note'])}</p>
        <div class="form-actions"><button class="btn" type="submit">{esc(ct['button'])}</button><p class="form-status" role="status" aria-live="polite"></p></div>
      </form>
      <div class="thanks"><p>{esc(ct['thanks'])}</p></div>
    </div>
  </div>
</section>""")

    out += ["</main>", footer(lang, prefix, True), mbar(lang, prefix, True), tail(prefix)]
    return "\n".join(out)


# ── legal pages ──────────────────────────────────────────────────────────────
def legal_body(md):
    lines = md.strip().splitlines()
    out, ul, title, eff = [], [], "", ""
    def flush():
        if ul:
            out.append("<ul>" + "".join(f"<li>{inline_md(x)}</li>" for x in ul) + "</ul>")
            ul.clear()
    for ln in lines:
        s = ln.strip()
        if not s:
            flush(); continue
        if s.startswith("# "):
            title = s[2:]; continue
        if not eff and not out and title and not s.startswith("#"):
            eff = s; continue
        if s.startswith("## "):
            flush(); out.append(f"<h2>{esc(s[3:])}</h2>"); continue
        if s.startswith("- "):
            ul.append(s[2:]); continue
        if s == "@ADDRESS":
            flush()
            out.append("<address>" + "<br>".join(esc(x) for x in ADDRESS) + f'<br><a href="mailto:{EMAIL}">{EMAIL}</a></address>')
            continue
        flush(); out.append(f"<p>{inline_md(s)}</p>")
    flush()
    return title, eff, "\n".join(out)


def legal(lang, kind):
    t = C[lang]
    path = PATHS[lang][kind]
    prefix = "../" * path.count("/")
    md = open(os.path.join(SRC, "legal", f"{lang}-{kind}.md")).read()
    title, eff, body = legal_body(md)
    short = t["footer"][kind]
    alternates = [(l, PATHS[l][kind]) for l in BUILD_LANGS] if len(BUILD_LANGS) > 1 else []
    page_title = f"{short} | Bentli Law"
    desc = f"{title}. Bentli Law LLC, Chicago."
    out = [head(lang, kind, prefix, page_title, desc, path, alternates), '<body id="top">', header(lang, prefix, False),
           f"""<main id="main" class="legal"><div class="container"><article>
<a class="back" href="{rel(prefix, PATHS[lang]['home'])}"><span aria-hidden="true">←</span> {esc(t['ui']['home'])}</a>
<h1>{esc(title)}</h1>
<p class="eff">{esc(eff)}</p>
{body}
</article></div></main>""", footer(lang, prefix, False), mbar(lang, prefix, False), tail(prefix)]
    return "\n".join(out)


# ── assets ───────────────────────────────────────────────────────────────────
def build_assets():
    from PIL import Image, ImageDraw
    import cairosvg, io
    a = os.path.join(DIST, "assets")
    for d in ("css", "js", "fonts", "img"):
        os.makedirs(os.path.join(a, d), exist_ok=True)
    shutil.copy(os.path.join(SRC, "site.css"), os.path.join(a, "css", "site.css"))
    shutil.copy(os.path.join(SRC, "site.js"), os.path.join(a, "js", "site.js"))
    for f in sorted(os.listdir(FONT_DIR)):
        shutil.copy(os.path.join(FONT_DIR, f), os.path.join(a, "fonts", f))
    # team photos, if supplied
    for key in TEAM_EMAILS:
        p = os.path.join(SRC, "img", f"team-{key}.jpg")
        if os.path.exists(p):
            shutil.copy(p, os.path.join(a, "img"))

    # favicon (adapts to the browser's light/dark UI), touch icon, .ico
    cx, side = (BRX - 34 + 192) / 2, 212
    fav = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{cx - side / 2:.2f} {128 - side / 2:.2f} {side} {side}">'
           f'<style>path{{fill:#0c0c0c}}@media (prefers-color-scheme:dark){{path{{fill:#f2f2f0}}}}</style>'
           f'<g transform="translate(0 0)"><path d="{UPRIGHT}"/><path d="{SLAB}"/></g></svg>')
    open(os.path.join(a, "img", "favicon.svg"), "w").write(fav)

    def mark_png(size, fg, bg, scale=0.62):
        s = size * scale / 192
        x0 = (size - (192 - (BRX - 34)) * s) / 2 - (BRX - 34) * s
        y0 = (size - 192 * s) / 2 - 32 * s
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">'
               + (f'<rect width="{size}" height="{size}" fill="{bg}"/>' if bg else "")
               + f'<g transform="translate({x0:.3f} {y0:.3f}) scale({s:.5f})" fill="{fg}"><path d="{UPRIGHT}"/><path d="{SLAB}"/></g></svg>')
        return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode()))).convert("RGBA")

    mark_png(180, "#f2f2f0", "#0c0c0c").save(os.path.join(a, "img", "apple-touch-icon.png"))
    ico = mark_png(256, "#0c0c0c", None, 0.86)
    ico.save(os.path.join(DIST, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48)])
    mark_png(512, "#f2f2f0", "#0c0c0c").save(os.path.join(a, "img", "icon-512.png"))

    # logo png (for structured data) and social share image
    lock = open(os.path.join(LOGO_DIR, "bentli-law-yatay-siyah.svg")).read()
    Image.open(io.BytesIO(cairosvg.svg2png(bytestring=lock.encode(), output_width=600))).save(os.path.join(a, "img", "logo.png"))
    white = open(os.path.join(LOGO_DIR, "bentli-law-yatay-beyaz.svg")).read()
    lg = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=white.encode(), output_width=520))).convert("RGBA")
    og = Image.new("RGB", (1200, 630), (12, 12, 12))
    big = mark_png(900, "#191919", None, 0.98)
    og.paste(big, (620, -135), big)
    og.paste(lg, (96, (630 - lg.height) // 2), lg)
    og.save(os.path.join(a, "img", "og.jpg"), quality=90)


def write(path, text):
    full = os.path.join(DIST, path, "index.html")
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w", encoding="utf-8").write(text)


def main():
    if os.path.exists(DIST):
        shutil.rmtree(DIST)
    os.makedirs(DIST)
    build_assets()
    urls = []
    for lang in BUILD_LANGS:
        write(PATHS[lang]["home"], home(lang)); urls.append(PATHS[lang]["home"])
        for kind in ("privacy", "terms"):
            write(PATHS[lang][kind], legal(lang, kind)); urls.append(PATHS[lang][kind])
    shutil.copy(os.path.join(SRC, "send.php"), os.path.join(DIST, "send.php"))
    robots = ("User-agent: *\nDisallow: /\n" if PREVIEW
              else f"User-agent: *\nAllow: /\nDisallow: /send.php\n\nSitemap: {SITE}sitemap.xml\n")
    open(os.path.join(DIST, "robots.txt"), "w").write(robots)
    open(os.path.join(DIST, ".nojekyll"), "w").write("")
    sm = "".join(f"<url><loc>{SITE}{u}</loc></url>" for u in urls)
    open(os.path.join(DIST, "sitemap.xml"), "w").write(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>\n')
    print("built", len(urls), "pages ->", DIST, "(preview: noindex)" if PREVIEW else "")


if __name__ == "__main__":
    main()
