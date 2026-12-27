#!/usr/bin/env python3
"""Zaytun nashriyoti sayti: data.json + news.json dan statik sayt yasaydi.
Ishlatish: python3 build.py data.json news.json covers_dir out_dir [--preview]
"""
import json, os, re, sys, shutil, html, datetime, math
from urllib.parse import quote
import hashlib
_SD=os.path.join(os.path.dirname(os.path.abspath(__file__)),"static")
def _av(n):
    try: return hashlib.md5(open(os.path.join(_SD,n),"rb").read()).hexdigest()[:8]
    except Exception: return "1"
ASSET_V={"css":_av("style.css"),"js":_av("app.js")}

DATA, NEWS, COVERS, OUT = sys.argv[1:5]
PREVIEW = '--preview' in sys.argv

SITE = os.environ.get('SITE_URL', 'https://zaytunnashriyoti.pages.dev').rstrip('/')
GH = 'https://github.com/kutubxonamiz/kutubxonamiz-kitoblar/releases/download/kitoblar'
LINKS = {
    'telegram': os.environ.get('TG_URL') or 'https://t.me/Daraxtnashri',
    'telegram2': os.environ.get('TG2_URL') or 'https://t.me/Daraxtimiz',
    'instagram': os.environ.get('IG_URL', ''),
    'youtube': os.environ.get('YT_URL') or 'https://www.youtube.com/@AbdullohUstoz',
}
SOCIAL = (('telegram', 'Telegram — Daraxt nashri'), ('telegram2', 'Telegram — Daraxtimiz'), ('instagram', 'Instagram'), ('youtube', 'YouTube — Abdulloh ustoz'))
TODAY = datetime.date.today()

D = json.load(open(DATA))
NEWS_ITEMS = json.load(open(NEWS)).get('items', []) if os.path.exists(NEWS) else []
RAW_NEWS = 'https://raw.githubusercontent.com/kutubxonamiz/kutubxonamiz-kitoblar/main/news/'
def local_news(u):
    u = (u or '').split('?')[0]
    return u.replace(RAW_NEWS, 'news/') if u.startswith(RAW_NEWS) else u
for _n in NEWS_ITEMS:
    _n['cover'] = local_news(_n.get('cover'))
    for _b in _n.get('blocks', []):
        if _b.get('type') == 'img':
            _b['url'] = local_news(_b.get('url'))
BOOKS = D['books']
HIK = D['hikmatlar']

esc = lambda s: html.escape(str(s or ''), quote=True)

# ---------- lotin → kirill (interfeys matnlari uchun) ----------
def kir(s):
    s = s.replace('ʻ', "'").replace('‘', "'").replace('’', "'")
    pairs = [("O'", 'Ў'), ("o'", 'ў'), ("G'", 'Ғ'), ("g'", 'ғ'), ('Sh', 'Ш'), ('SH', 'Ш'), ('sh', 'ш'), ('Ch', 'Ч'), ('CH', 'Ч'), ('ch', 'ч'),
             ('Yo', 'Ё'), ('yo', 'ё'), ('Yu', 'Ю'), ('yu', 'ю'), ('Ya', 'Я'), ('ya', 'я'), ('Ye', 'Е'), ('ye', 'е')]
    out, i = '', 0
    single = {'a': 'а', 'b': 'б', 'd': 'д', 'e': 'е', 'f': 'ф', 'g': 'г', 'h': 'ҳ', 'i': 'и', 'j': 'ж', 'k': 'к', 'l': 'л', 'm': 'м', 'n': 'н', 'o': 'о',
              'p': 'п', 'q': 'қ', 'r': 'р', 's': 'с', 't': 'т', 'u': 'у', 'v': 'в', 'x': 'х', 'y': 'й', 'z': 'з', 'c': 'с', 'w': 'в', "'": 'ъ'}
    while i < len(s):
        ch = s[i]
        if s[i] == '<' or s[i] == '&':  # html teglar/entity ichiga tegmaymiz
            j = s.find('>' if ch == '<' else ';', i)
            j = len(s) - 1 if j < 0 else j
            out += s[i:j + 1]; i = j + 1; continue
        done = False
        for a, b in pairs:
            if s.startswith(a, i):
                out += b; i += len(a); done = True; break
        if done:
            continue
        low = ch.lower()
        if low == 'e' and (i == 0 or not s[i - 1].isalpha()):
            r = 'э'
        elif low in single:
            r = single[low]
        else:
            out += ch; i += 1; continue
        out += r.upper() if ch.isupper() else r
        i += 1
    return out

# ---------- yordamchilar ----------
def slugify(s):
    s = s.lower().replace("o'", 'o').replace("g'", 'g').replace('ʻ', '').replace("'", '').replace('’', '').replace('‘', '')
    s = re.sub(r'[^a-z0-9]+', '-', s).strip('-')
    return s

def nice_name(s):
    return re.sub(r'[^A-Za-z0-9]+', '-', s.replace("o'", 'o').replace("g'", 'g').replace("'", '')).strip('-')

def fmt_mb(n):
    return f'{n / 1048576:.0f} MB' if n else ''

def money(n):
    return n

UZ_MONTHS = ['yanvar', 'fevral', 'mart', 'aprel', 'may', 'iyun', 'iyul', 'avgust', 'sentabr', 'oktabr', 'noyabr', 'dekabr']
def uzdate(iso):
    try:
        d = datetime.datetime.fromisoformat(iso.replace('Z', '+00:00'))
        return f'{d.day}-{UZ_MONTHS[d.month - 1]} {d.year}'
    except Exception:
        return ''

CAT_LABEL = {'Asma ul husna': 'Asmaul husna'}
def cat_label(c):
    return CAT_LABEL.get(c, c)

# ---------- kitoblarni juftlash (lotin + kirill) ----------
groups = {}
for b in BOOKS:
    groups.setdefault(b['group'], {})[b['lang']] = b
PAIRS = []
for g, v in groups.items():
    L, K = v.get('lotin'), v.get('kirill')
    if not L:
        continue
    slug = slugify(L['title'])
    PAIRS.append({'slug': slug, 'L': L, 'K': K, 'cat': L['category'], 'catOrder': L['catOrder'], 'added': L['added']})
PAIRS.sort(key=lambda p: p['added'], reverse=True)
BY_SLUG = {p['slug']: p for p in PAIRS}
CATS = sorted({(p['cat'], p['catOrder']) for p in PAIRS}, key=lambda t: (t[1], t[0]))
CATS = [c for c, _ in CATS]
CAT_SLUG = {c: slugify(cat_label(c)) for c in CATS}

def series_key(title):
    m = re.match(r"^(.*?)\s*(?:\((\d+)-(?:kitob|jild)\)|(\d+))\s*$", title)
    if m:
        return m.group(1).strip(), int(m.group(2) or m.group(3))
    return None, None

SERIES = {}
for p in PAIRS:
    name, n = series_key(p['L']['title'])
    if name:
        SERIES.setdefault(name, []).append((n, p))
SERIES = {k: sorted(v, key=lambda t: t[0]) for k, v in SERIES.items() if len(v) >= 2}
SERIES_PLAN = {"Qissalarning go'zali": 10, 'Asmaul husna': 14}
SERIES_DESC = {
    "Qissalarning go'zali": "Yusuf surasining tafsiri. Ahsanul qasas turkumi",
    'Asmaul husna': "Allohning go'zal ismlari sharhi",
    'Iblisning nayranglari': "Shaytonning vasvasalari va ulardan saqlanish",
    "G'ulom izidan hidoyat": "Ashobul uxdud qissasidan saboqlar",
    'Kun hikmati': "Har kuni bitta hikmat: salaflar so'zlari",
    'Xotiralar': "Hayotiy xotiralar va ibratlar",
}
for name in SERIES:
    for n, p in SERIES[name]:
        p['series'] = (name, n)

def cover_url(b, rel):
    return f'{rel}covers/{b["id"]}.jpg'

def pdf_url(b, rel, dl=False, name=''):
    if PREVIEW:
        return f'{GH}/{b["id"]}.pdf'
    return f'{rel}pdf/{b["id"]}.pdf' + (f'?dl=1&n={quote(name)}' if dl else '')

def book_url(p, rel, lang='lotin'):
    return f'{rel}{"kirill/" if lang == "kirill" else ""}kitob/{p["slug"]}/'

# ---------- sahifa qolipi ----------

# ---------- belgilar ----------
def svg(d, s=20, w=2):
    return f'<svg width="{s}" height="{s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{d}</svg>'
ICON = {
    'tg': svg('<path d="m21 4-18 7 6 2 2 6 3-4 5 4z"/>', 18),
    'read': svg('<path d="M2 5h7a3 3 0 0 1 3 3v12a2 2 0 0 0-2-2H2zM22 5h-7a3 3 0 0 0-3 3v12a2 2 0 0 1 2-2h8z"/>', 18),
    'dl': svg('<path d="M12 3v12m-5-5 5 5 5-5M4 20h16"/>', 18),
    'save': svg('<path d="M6 4h12v17l-6-4-6 4z"/>'),
    'share': svg('<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.6 13.5 6.8 4M15.4 6.5l-6.8 4"/>'),
    'search': svg('<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>', 20, 2.2),
    'menu': svg('<path d="M4 7h16M4 12h16M4 17h10"/>'),
    'arrow': svg('<path d="M5 12h14m-6-6 6 6-6 6"/>', 18),
    'phone': svg('<rect x="6" y="2" width="12" height="20" rx="3"/><path d="M11 18h2"/>', 22),
    'quiz': svg('<circle cx="12" cy="12" r="9"/><path d="M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.7.3-1 .9-1 1.7M12 17h.01"/>', 22),
}
TOPIC_ICON = {
    'book': '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 19a2 2 0 0 1 2-2h13"/>',
    'star': '<path d="M12 2l2.9 6.9L22 10l-5.5 4.7L18 22l-6-3.8L6 22l1.5-7.3L2 10l7.1-1.1z"/>',
    'heart': '<path d="M12 21s-8-5.3-8-11a4.5 4.5 0 0 1 8-2.8A4.5 4.5 0 0 1 20 10c0 5.7-8 11-8 11z"/>',
    'leaf': '<path d="M5 19c8 0 14-6 14-15-9 0-15 6-15 14z"/><path d="M5 19 13 11"/>',
    'shield': '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/>',
    'moon': '<path d="M20 14.5A8.5 8.5 0 1 1 9.5 4a7 7 0 0 0 10.5 10.5z"/>',
    'chat': '<path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z"/>',
    'compass': '<circle cx="12" cy="12" r="9"/><path d="m15.5 8.5-2 5-5 2 2-5z"/>',
    'cloud': '<path d="M7 18a5 5 0 1 1 1-9.9A6 6 0 0 1 19 10a4 4 0 0 1-1 8z"/>',
    'cap': '<path d="M2 9l10-5 10 5-10 5z"/><path d="M6 11v5c3 2 9 2 12 0v-5"/>',
    'scale': '<path d="M12 3v18M5 7h14M5 7l-3 7a3 3 0 0 0 6 0zM19 7l-3 7a3 3 0 0 0 6 0z"/>',
    'scroll': '<path d="M8 3h11v14a3 3 0 0 1-3 3H6a3 3 0 0 1-3-3v-1h11v1a3 3 0 0 0 3 3"/><path d="M8 3a3 3 0 0 0-3 3v10"/>',
}
ORN = '<svg class="orn" width="120" height="22" viewBox="0 0 120 22" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><path d="M0 11h44M76 11h44"/><path d="M60 2l4.5 9L60 20l-4.5-9z"/><path d="M50 11l5-4 5 4-5 4zM60 11l5-4 5 4-5 4z"/></svg>'
BNAV_ICONS = {
    'home': 'M3 11 12 4l9 7v9h-6v-6H9v6H3z', 'books': 'M5 4h10a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3zM5 17a3 3 0 0 1 3-3h10',
    'search': 'M11 4a7 7 0 1 1 0 14 7 7 0 0 1 0-14zM20 20l-3.5-3.5', 'saved': 'M6 4h12v17l-6-4-6 4z', 'hikmat': 'M12 3c3 4 5 7 5 10a5 5 0 0 1-10 0c0-3 2-6 5-10z'}

def social_links(cls='btn btn-ghost'):
    out = []
    for k, label in SOCIAL:
        if LINKS[k]:
            out.append(f'<a class="{cls}" href="{esc(LINKS[k])}" rel="noopener" target="_blank">{label}</a>')
    return ''.join(out)

def page(path, title, desc, body, *, lang='lotin', active='', alt=None, jsonld=None, canonical=None, image=None, robots=None):
    depth = path.strip('/').count('/') + (1 if path.strip('/') else 0)
    rel = '../' * depth
    K = (lambda s: kir(s)) if lang == 'kirill' else (lambda s: s)
    url = SITE + '/' + path.strip('/') + ('/' if path.strip('/') else '')
    canonical = canonical or url
    hl = 'uz-Cyrl' if lang == 'kirill' else 'uz'
    alt_links = ''
    if alt:
        lat, cyr = alt
        alt_links = (f'<link rel="alternate" hreflang="uz" href="{SITE}/{lat}">'
                     f'<link rel="alternate" hreflang="uz-Cyrl" href="{SITE}/{cyr}">'
                     f'<link rel="alternate" hreflang="x-default" href="{SITE}/{lat}">')
    nav_items = [('kitoblar', 'Kitoblar', 'kitoblar/'), ('turkum', 'Turkumlar', 'turkumlar/'), ('mavzu', "Bo'limlar", 'bolimlar/'),
                 ('hikmat', 'Hikmatlar', 'hikmatlar/'), ('yangilik', 'Yangiliklar', 'yangiliklar/'), ('ilova', 'Ilova', 'ilova/')]
    navh = ''.join(f'<a href="{rel}{h}"{" aria-current=page" if active == k else ""}>{K(t)}</a>' for k, t, h in nav_items)
    a0, a1 = alt if alt else ('', 'kirill/')
    segl = f'<div class="seg" role="group" aria-label="Yozuv"><a href="{rel}{a0}"{" aria-current=true" if lang == "lotin" else ""}>Lotin</a><a href="{rel}{a1}"{" aria-current=true" if lang == "kirill" else ""}>Кирилл</a></div>'
    tg = f'<a class="btn btn-gold" href="{esc(LINKS["telegram"])}" rel="noopener" target="_blank" style="min-height:42px;padding:9px 16px">{ICON["tg"]}Telegram</a>' if LINKS['telegram'] else ''
    bn = [('home', 'Bosh', 'kirill/' if lang == 'kirill' else ''), ('books', 'Kitoblar', 'kirill/kitoblar/' if lang == 'kirill' else 'kitoblar/'), ('search', 'Qidiruv', 'qidiruv/'), ('saved', 'Saqlangan', 'saqlangan/'), ('hikmat', 'Hikmat', 'hikmatlar/')]
    bnav = ''.join(f'<a href="{rel}{h}"{" aria-current=page" if active == k or (k == "books" and active == "kitoblar") else ""}><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="{BNAV_ICONS[k]}"/></svg>{K(t)}</a>' for k, t, h in bn)
    ld = ''
    for j in (jsonld or []):
        ld += '<script type="application/ld+json">' + json.dumps(j, ensure_ascii=False).replace('</', '<\\/') + '</script>'
    img = image or SITE + '/static/og.jpg'
    ttl = title if 'Zaytun' in title or 'Зайтун' in title else f'{title} — Zaytun nashriyoti'
    cats_f = ''.join(f'<a href="{rel}bolim/{CAT_SLUG[c]}/">{esc(K(cat_label(c)))}</a>' for c in CATS[:6])
    soc = ''.join(f'<a href="{esc(LINKS[k])}" rel="noopener" target="_blank">{n}</a>' for k, n in SOCIAL if LINKS[k])
    return f'''<!doctype html>
<html lang="{hl}" class="no-js">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(ttl)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(canonical)}">
{alt_links}
<meta name="robots" content="{robots or 'index, follow, max-image-preview:large'}">
<meta property="og:type" content="website"><meta property="og:site_name" content="Zaytun nashriyoti">
<meta property="og:title" content="{esc(ttl)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(canonical)}"><meta property="og:image" content="{esc(img)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#1B200F">
<link rel="icon" href="{rel}static/logo-64.png">
<link rel="apple-touch-icon" href="{rel}static/logo-180.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Lora:ital,wght@0,500;0,600;1,400;1,500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{rel}static/style.css?v={ASSET_V["css"]}">
<script>document.documentElement.classList.remove('no-js')</script>
{ld}
</head>
<body>
<a class="skip" href="#main">{K("Asosiy qismga o'tish")}</a>
<header class="top">
  <div class="wrap bar">
    <a class="brand" href="{rel}{'kirill/' if lang == 'kirill' else ''}"><img src="{rel}static/logo-88.png" alt="" width="46" height="46"><span><b>{K("Zaytun nashriyoti")}</b><small>{K("Onlayn kutubxona")}</small></span></a>
    <nav class="nav" aria-label="{K('Asosiy menyu')}">{navh}</nav>
    <div class="tools">{segl}{tg}<button class="menu-btn" aria-label="{K('Menyu')}" aria-expanded="false">{ICON['menu']}</button></div>
  </div>
</header>
<main id="main">
{body}
</main>
<footer class="f">
  <div class="wrap">
    <div class="fgrid">
      <div><a class="brand" href="{rel}"><img src="{rel}static/logo-88.png" alt="" width="46" height="46"><span><b>{K("Zaytun nashriyoti")}</b><small>{K("Onlayn kutubxona")}</small></span></a>
      <p style="margin-top:16px;font-size:15px;max-width:320px">{K("Islomiy kitoblar o'zbek tilida, lotin va kirill yozuvida. Barchasi bepul.")}</p></div>
      <div><h4>{K("Kutubxona")}</h4><a href="{rel}kitoblar/">{K("Barcha kitoblar")}</a><a href="{rel}turkumlar/">{K("Turkumlar")}</a><a href="{rel}hikmatlar/">{K("Hikmatlar")}</a><a href="{rel}tanlash/">{K("Qaysi kitobdan boshlay?")}</a></div>
      <div><h4>{K("Bo'limlar")}</h4>{cats_f}</div>
      <div><h4>{K("Nashriyot")}</h4><a href="{rel}biz-haqimizda/">{K("Biz haqimizda")}</a><a href="{rel}yangiliklar/">{K("Yangiliklar")}</a><a href="{rel}ilova/">{K("Kutubxonamiz ilovasi")}</a>{soc}</div>
    </div>
    <div class="fbot"><span>© {TODAY.year} {K("Zaytun nashriyoti. Kitoblar bepul tarqatiladi.")}</span><span><a href="{rel}qidiruv/" style="color:inherit">{K("Qidiruv")}</a> · <a href="{rel}sitemap.xml" style="color:inherit">Sitemap</a></span></div>
  </div>
</footer>
<nav class="bnav" aria-label="{K('Pastki menyu')}">{bnav}</nav>
<script src="{rel}static/app.js?v={ASSET_V["js"]}" defer></script>
</body>
</html>'''

def write(path, content):
    fp = os.path.join(OUT, path.strip('/'), 'index.html') if not path.endswith(('.xml', '.txt', '.json', '.html')) else os.path.join(OUT, path)
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    if PREVIEW and fp.endswith('.html'):
        content = re.sub(r'(href="(?!https?:|#|mailto:)[^"]*?/)(#[^"]*)?"', lambda m: m.group(1) + 'index.html' + (m.group(2) or '') + '"', content)
        content = re.sub(r'href=""', 'href="index.html"', content)
        content = content.replace('<meta name="description"', '<meta name="claude:search" content="Zaytun nashriyoti onlayn kutubxonasi sayti namunasi: islomiy kitoblar katalogi, kitob sahifalari, hikmatlar va qidiruv. To‘q zaytun rangli, oltin bezakli, kitob muqovalari ko‘rsatilgan zamonaviy sayt."><meta name="description"', 1)
    with open(fp, 'w', encoding='utf-8') as f:
        f.write(content)

SITEMAP = []
def reg(path, lastmod=None, prio='0.6'):
    SITEMAP.append((SITE + '/' + path.strip('/') + ('/' if path.strip('/') else ''), lastmod or TODAY.isoformat(), prio))

ORG = {'@type': 'Organization', '@id': SITE + '/#org', 'name': 'Zaytun nashriyoti', 'url': SITE + '/', 'logo': SITE + '/static/logo-512.png',
       'sameAs': [v for v in LINKS.values() if v]}
AUTHOR = {'@type': 'Person', 'name': 'Abu Yahyo'}

def bookimg(b, rel, eager=False, w=300):
    return f'<span class="book"><img src="{cover_url(b, rel)}" alt="{esc(b["title"])} muqovasi" width="{w}" height="{int(w * 1.42)}"{"" if eager else " loading=lazy"}></span>'

def book_card(p, rel, lang='lotin'):
    b = p['L'] if lang == 'lotin' or not p['K'] else p['K']
    meta = cat_label(p['cat']) if lang == 'lotin' else kir(cat_label(p['cat']))
    return (f'<a class="bk" href="{book_url(p, rel, lang)}" data-c="{CAT_SLUG[p["cat"]]}">{bookimg(b, rel)}'
            f'<div class="t">{esc(b["title"])}</div><div class="m">{esc(meta)}</div></a>')

def phead(kick, h1, lead, crumbs='', extra=''):
    return f'''<section class="dark phead"><div class="wrap">{crumbs}<div class="kick">{esc(kick)}</div><h1>{esc(h1)}</h1><p class="lead">{esc(lead)}</p>{extra}</div></section>'''

def crumbs_html(items):
    out = []
    for i, (t, h) in enumerate(items):
        out.append(f'<span>{esc(t)}</span>' if h is None else f'<a href="{h}">{esc(t)}</a>')
    return '<nav class="crumbs" aria-label="Yo‘l">' + ' / '.join(out) + '</nav>'

TOPICS = [  # nom, havola, belgi
    ("Yusuf alayhissalom qissasi", 'turkum/qissalarning-gozali/', 'book'),
    ("Allohning ismlari va sifatlari", 'turkum/asmaul-husna/', 'star'),
    ("Ayollar va qizlar uchun", 'bolim/ayol-va-qizlar-uchun/', 'heart'),
    ("Hikmatlar va ibratlar", 'hikmatlar/', 'leaf'),
    ("Shayton va vasvasa", 'turkum/iblisning-nayranglari/', 'shield'),
    ("Ramazon", 'bolim/ramazon/', 'moon'),
    ("Suhbat odobi", 'bolim/odob/', 'chat'),
    ("Siyrat va siyosat", 'bolim/siyosat/', 'compass'),
    ("Tush tabiri", 'bolim/tushlar/', 'cloud'),
    ("Ilm talabi", 'bolim/tolibi-ilmlar-uchun/', 'cap'),
    ("Fatvolar", 'kitob/muslima-ayolga-tegishli-fatvolar/', 'scale'),
    ("Xotiralar", 'turkum/xotiralar/', 'scroll'),
]

def faq_block(items):
    return '<div class="faq">' + ''.join(f'<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in items) + '</div>'

FAQ = [
    ('Kitoblar pullikmi?', "Yo'q. Zaytun nashriyotining barcha kitoblari bepul: o'qish ham, PDF yuklab olish ham."),
    ("Ro'yxatdan o'tish kerakmi?", "Kerak emas. Saytga kirasiz va darhol o'qiysiz. Saqlagan kitoblaringiz va qayerda to'xtaganingiz qurilmangizning o'zida eslab qolinadi."),
    ('Kitoblar kirill yozuvida ham bormi?', "Ha, har bir kitobning lotin va kirill nashri bor. Yozuvni sahifa tepasidagi tugmadan tanlaysiz."),
    ("Telefonda internetsiz o'qisa bo'ladimi?", "Ha. Kutubxonamiz ilovasini o'rnating yoki PDF faylni yuklab oling. Ilova hozircha Android uchun."),
    ('Kitoblar muallifi kim?', "Kitoblarning aksariyati Abu Yahyo qalamiga mansub. Ba'zilari Abu Yahyo sharhi yoki tarjimasida."),
    ('Yangi kitoblar qachon chiqadi?', "Odatda har oy yangi kitob chiqadi. Qissalarning go'zali va Asmaul husna turkumlari davom etmoqda."),
]

# ====================================================================
os.makedirs(OUT, exist_ok=True)
shutil.copytree(os.path.join(os.path.dirname(__file__), 'static'), os.path.join(OUT, 'static'), dirs_exist_ok=True)
os.makedirs(os.path.join(OUT, 'covers'), exist_ok=True)
_nd = os.path.join(os.path.dirname(NEWS), 'news')
if os.path.isdir(_nd):
    shutil.copytree(_nd, os.path.join(OUT, 'news'), dirs_exist_ok=True)
for b in BOOKS:
    src = os.path.join(COVERS, b['id'] + '.jpg')
    if os.path.exists(src):
        shutil.copy(src, os.path.join(OUT, 'covers', b['id'] + '.jpg'))

search = []
for p in PAIRS:
    for lang in ('lotin', 'kirill'):
        b = p['L'] if lang == 'lotin' else p['K']
        if not b:
            continue
        toc_txt = ' '.join(t['t'] for t in b.get('toc', [])[:60])
        search.append({'id': b['id'], 't': b['title'], 'u': '/' + book_url(p, '', lang), 'c': '/covers/' + b['id'] + '.jpg',
                       'k': cat_label(p['cat']) if lang == 'lotin' else kir(cat_label(p['cat'])),
                       's': ' '.join([b['title'], b.get('description') or '', cat_label(p['cat']), toc_txt])})
json.dump(search, open(os.path.join(OUT, 'search.json'), 'w'), ensure_ascii=False)

hk_pages = 100
hik_json = []
for i, h in enumerate(HIK):
    pg = i // hk_pages + 1
    hik_json.append({'n': h['n'], 'q': h['q'], 'who': h['who'], 'bt': h['bt'], 'href': f'/hikmatlar/{pg}/#h{h["n"]}'})
json.dump(hik_json, open(os.path.join(OUT, 'hikmat.json'), 'w'), ensure_ascii=False)

def hikmat_today():
    day = (datetime.date.today() - datetime.date(1970, 1, 1)).days
    return hik_json[day % len(hik_json)] if hik_json else None

def progress(total, done):
    return '<div class="progress" aria-label="' + f'{total} tadan {done} tasi chiqdi">' + ''.join(f'<span class="{"on" if i < done else ""}"></span>' for i in range(total)) + '</div>'

# ===================== BOSH SAHIFA =====================
def home(lang='lotin'):
    rel = '' if lang == 'lotin' else '../'
    K = (lambda s: kir(s)) if lang == 'kirill' else (lambda s: s)
    pick = lambda p: p['L'] if lang == 'lotin' else (p['K'] or p['L'])
    newest = PAIRS[0]
    nb = pick(newest)
    n_books = len(PAIRS)
    h = hikmat_today()
    lessons = ''.join(f'<li><b>{esc(t["t"].split(":")[0])}</b><span>{esc(t["t"].split(":", 1)[1].strip() if ":" in t["t"] else t["t"])}</span></li>' for t in (nb.get('toc') or [])[:4])
    def ser_block(name, cls):
        items = SERIES.get(name, [])
        if not items:
            return ''
        plan = SERIES_PLAN.get(name, len(items))
        word = 'kitob' if 'Qissa' in name else 'jild'
        books = ''.join(f'<a href="{book_url(sp, rel, lang)}" title="{esc(pick(sp)["title"])}"><i>{n}</i>{bookimg(pick(sp), rel, w=92)}</a>' for n, sp in items)
        return f'''<article class="ser {cls} rv">
  <div class="kick">{K("Turkum")}</div>
  <h3>{esc(K(name))}</h3>
  <p>{esc(K(SERIES_DESC.get(name, '')))}</p>
  <div class="meta">{progress(plan, len(items))}<a class="more" href="{rel}{'kirill/' if lang == 'kirill' else ''}turkum/{slugify(name)}/">{K(f"{plan} {word}dan {len(items)} tasi")} {ICON['arrow']}</a></div>
  <div class="shelf">{books}</div><div class="ledge"></div>
</article>'''
    topics = ''.join(f'<a class="topic rv" href="{rel}{t[1]}"><i>{svg(TOPIC_ICON[t[2]], 22, 1.8)}</i><span><b>{esc(K(t[0]))}</b></span></a>' for t in TOPICS)
    tabs = f'<a class="chip" href="#" data-cat="*" aria-current="true">{K("Hammasi")} <b>{n_books}</b></a>' + ''.join(
        f'<a class="chip" href="{rel}bolim/{CAT_SLUG[c]}/" data-cat="{CAT_SLUG[c]}">{esc(K(cat_label(c)))}</a>' for c in CATS)
    cards = ''.join(book_card(p, rel, lang) for p in PAIRS)
    news = ''.join(f'<a class="rv" href="{rel}yangiliklar/{n["id"]}/"><img src="{rel}{esc(n["cover"])}" alt="" loading="lazy"><div class="tx"><div class="d">{uzdate(n["date"])}</div><div class="t">{esc(n["title"])}</div></div></a>' for n in NEWS_ITEMS[:3])
    hk = ''
    if h:
        hk = f'''<section class="dark hik" id="hikmat" data-src="{rel}hikmat.json"><div class="wrap">
  <div class="kick">{K("Bugungi hikmat")}</div>
  {ORN}
  <blockquote>“{esc(h["q"])}”</blockquote>
  <div class="who"><span class="hw">{esc(h["who"])}</span> · <a class="hb" href="{rel}{h["href"][1:]}">{esc(h["bt"])}, {h["n"]}-hikmat</a></div>
  <div class="acts"><a class="btn btn-ghost" href="{rel}hikmatlar/">{K("Barcha hikmatlar")} · {len(HIK)}</a></div>
</div></section>'''
    total_ed = sum(1 for p in PAIRS for x in (p['L'], p['K']) if x)
    body = f'''
<section class="hero">
  <div class="wrap">
    <div class="eyebrow">{K("Zaytun nashriyoti · onlayn kutubxona")}</div>
    <h1>{K("Ilm daraxti —")} <em>{K("har bir sahifada")}</em></h1>
    <p class="lead">{K(f"Zaytun nashriyotining {n_books} ta islomiy kitobi lotin va kirill yozuvida. Ro'yxatdan o'tmasdan o'qing yoki PDF yuklab oling — hammasi bepul.")}</p>
    <form class="search" action="{rel}qidiruv/" method="get" role="search"><label for="qh" class="vh">{K("Qidirish")}</label><input id="qh" name="q" placeholder="{K('Kitob yoki mavzu: sabr, Yusuf qissasi, ayollar fiqhi…')}" autocomplete="off"><button class="btn btn-gold" type="submit">{ICON['search']}<span>{K("Topish")}</span></button></form>
    <div class="hint">{K("Ko'p qidirilgan:")} <a href="{rel}turkum/asmaul-husna/">{K("Allohning ismlari")}</a><a href="{rel}turkum/qissalarning-gozali/">{K("Yusuf qissasi")}</a><a href="{rel}bolim/ramazon/">Ramazon</a><a href="{rel}hikmatlar/">{K("Hikmatlar")}</a></div>
  </div>
</section>
<section class="stats"><div class="wrap">
  <div class="stat"><b>{n_books}</b><span>{K("kitob")}</span></div>
  <div class="stat"><b>{total_ed}</b><span>{K("nashr: lotin va kirill")}</span></div>
  <div class="stat"><b>{len(HIK)}</b><span>{K("hikmat")}</span></div>
  <div class="stat"><b>0 {K("so'm")}</b><span>{K("hammasi bepul")}</span></div>
</div></section>

<section class="sec"><div class="wrap spot">
  <a class="rv" href="{book_url(newest, rel, lang)}">{bookimg(nb, rel, eager=True, w=360)}</a>
  <div class="rv">
    <span class="badge">{K("Yangi nashr")} · {uzdate(newest['added'])}</span>
    <h2>{esc(nb['title'])}</h2>
    <p class="desc">{esc(nb.get('description') or '')}{(' · ' + str(nb['pages']) + ' ' + K('bet')) if nb.get('pages') else ''} · {K("Muallif")}: {esc(nb.get('author') or 'Abu Yahyo')}</p>
    {('<ul class="lessons">' + lessons + '</ul>') if lessons else ''}
    <div class="acts"><a class="btn btn-dark" href="{book_url(newest, rel, lang)}">{ICON['read']}{K("Kitobni ochish")}</a><a class="btn btn-line" href="{rel}{'kirill/' if lang == 'kirill' else ''}turkum/qissalarning-gozali/">{K("Turkumning barcha kitoblari")}</a></div>
  </div>
</div></section>

<section class="sec paper"><div class="wrap">
  <div class="sec-t"><div><div class="kick">{K("Turkumlar")}</div><h2>{K("Davom etayotgan turkumlar")}</h2><p>{K("Har oy yangi jildlar qo'shilib boradi.")}</p></div><a class="more" href="{rel}turkumlar/">{K("Barcha turkumlar")} {ICON['arrow']}</a></div>
  <div class="series">{ser_block("Qissalarning go'zali", 'o')}{ser_block('Asmaul husna', 'g')}</div>
</div></section>

<section class="sec"><div class="wrap">
  <div class="sec-t"><div><div class="kick">{K("Mavzular")}</div><h2>{K("Savolingiz qaysi mavzuda?")}</h2><p>{K("Mavzuni tanlang — unga oid kitoblarni ko'rsatamiz.")}</p></div><a class="more" href="{rel}bolimlar/">{K("Barcha bo'limlar")} {ICON['arrow']}</a></div>
  <div class="topics">{topics}</div>
</div></section>

{hk}

<section class="sec"><div class="wrap">
  <div class="sec-t"><div><div class="kick">{K("Kutubxona")}</div><h2>{K("Barcha kitoblar")}</h2></div><div class="filters" data-filter>{tabs}</div></div>
  <div class="grid">{cards}</div>
</div></section>

<section class="sec paper" style="padding-top:70px"><div class="wrap">
  <div class="duo">
    <article class="panel dark rv" style="background:var(--olive)">
      <div class="kick">{K("Kutubxonamiz ilovasi")}</div>
      <h3>{K("Barcha kitoblar telefoningizda")}</h3>
      <p>{K("Internetsiz o'qing, xatcho'p qo'ying. Yangi kitoblar ilovaga o'zi qo'shiladi. Hozircha Android uchun.")}</p>
      <a class="btn btn-gold" href="{rel}ilova/">{ICON['phone']}{K("Ilovani yuklab olish")}</a>
      <img class="bigicon" src="{rel}static/logo-512.png" alt="" loading="lazy">
    </article>
    <article class="panel gold rv">
      <div class="kick">{K("Qaysi kitobdan boshlay?")}</div>
      <h3>{K("3 ta savol — sizga mos kitob")}</h3>
      <p>{K("Kim o'qiydi, qaysi mavzu qiziq va qancha vaqtingiz bor — shunga qarab kitob tavsiya qilamiz.")}</p>
      <a class="btn btn-dark" href="{rel}tanlash/">{ICON['quiz']}{K("Boshlash")}</a>
    </article>
  </div>
</div></section>

{('<section class="sec"><div class="wrap"><div class="sec-t"><div><div class="kick">' + K("Yangiliklar") + '</div><h2>' + K("Nashriyot yangiliklari") + '</h2></div><a class="more" href="' + rel + 'yangiliklar/">' + K("Hammasi") + ' ' + ICON['arrow'] + '</a></div><div class="news">' + news + '</div></div></section>') if news else ''}

<section class="sec paper"><div class="wrap">
  <div class="sec-t"><div><div class="kick">{K("Savollar")}</div><h2>{K("Ko'p beriladigan savollar")}</h2></div></div>
  {faq_block([(K(q), K(a)) for q, a in FAQ])}
</div></section>'''
    ld = [dict(ORG, **{'@context': 'https://schema.org'}),
          {'@context': 'https://schema.org', '@type': 'WebSite', 'name': 'Zaytun nashriyoti', 'url': SITE + '/', 'inLanguage': ['uz', 'uz-Cyrl'],
           'publisher': {'@id': SITE + '/#org'},
           'potentialAction': {'@type': 'SearchAction', 'target': SITE + '/qidiruv/?q={q}', 'query-input': 'required name=q'}},
          {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
              {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in FAQ]}]
    t = K("Zaytun nashriyoti — islomiy kitoblar onlayn kutubxonasi")
    d = K(f"Zaytun nashriyotining {n_books} ta islomiy kitobi bepul: Qissalarning go'zali (Yusuf surasi tafsiri), Asmaul husna, Kun hikmati va boshqalar. Lotin va kirill yozuvida o'qing yoki PDF yuklab oling.")
    path = '' if lang == 'lotin' else 'kirill/'
    write(path, page(path, t, d, body, lang=lang, active='home', jsonld=ld, alt=('', 'kirill/')))
    reg(path, prio='1.0')

home('lotin'); home('kirill')

# ===================== KITOB SAHIFALARI =====================
def toc_html(toc, K, limit=24):
    if not toc:
        return ''
    lis = []
    for i, t in enumerate(toc):
        hidden = ' hidden data-more' if i >= limit else ''
        if t.get('h'):
            lis.append(f'<li class="h"{hidden}><span class="p"></span><span>{esc(t["t"])}</span></li>')
        else:
            lis.append(f'<li{hidden}><span class="p">{t.get("p") or ""}</span><span>{esc(t["t"])}</span></li>')
    more = ''
    if len(toc) > limit:
        more = f'<button class="btn btn-soft toc-more" type="button" onclick="this.previousElementSibling.querySelectorAll(\'[data-more]\').forEach(function(x){{x.hidden=false}});this.remove()">{K("Hammasini ko‘rsatish")} ({len(toc)})</button>'
    return f'<ol class="toc">{"".join(lis)}</ol>{more}'

def book_page(p, lang):
    b = p['L'] if lang == 'lotin' else p['K']
    if not b:
        return
    other = p['K'] if lang == 'lotin' else p['L']
    K = (lambda s: kir(s)) if lang == 'kirill' else (lambda s: s)
    pick = lambda q: q['L'] if lang == 'lotin' else (q['K'] or q['L'])
    path = book_url(p, '', lang)
    rel = '../' * path.strip('/').count('/') + '../'
    lat_path, cyr_path = book_url(p, '', 'lotin'), book_url(p, '', 'kirill')
    cat = cat_label(p['cat'])
    fname = nice_name(p['L']['title']) + ('-kirill' if lang == 'kirill' else '-lotin') + '.pdf'
    open_data = esc(json.dumps({'href': '/' + path, 'title': b['title'], 'cover': '/covers/' + b['id'] + '.jpg', 'pages': b.get('pages')}, ensure_ascii=False))
    reader = f'{rel}oqish/?id={b["id"]}&s={p["slug"]}{"&k=1" if lang == "kirill" else ""}'
    ser = p.get('series')
    tags = f'<span class="badge dk">{esc(K(cat))}</span>'
    if ser:
        tags += f'<span class="badge dk">{esc(K(f"Turkumning {ser[1]}-kitobi" if "Qissa" in ser[0] else f"Turkumning {ser[1]}-jildi"))}</span>'
    if p is PAIRS[0] or (TODAY - datetime.date.fromisoformat(p['added'][:10])).days < 21:
        tags += f'<span class="badge">{K("Yangi")}</span>'
    author = b.get('author') or 'Abu Yahyo'
    desc = b.get('description') or ''
    pages = b.get('pages')
    facts = [('Hajmi', f'{pages} bet' if pages else '—'), ('Yozuv', 'Lotin' if lang == 'lotin' else 'Кирилл'), ('Nashriyot', 'Zaytun'), ('PDF', fmt_mb(b.get('size')) or '—')]
    facts_html = ''.join(f'<div><small>{K(l)}</small><b>{esc(v if l == "Yozuv" else K(v))}</b></div>' for l, v in facts)
    ser_html = ''
    if ser:
        items = SERIES[ser[0]]
        cells = ''.join(f'<a class="bk" href="{book_url(sp, rel, lang)}"{" aria-current=page" if sp is p else ""}>{bookimg(pick(sp), rel)}<div class="t">{n}-{K("kitob" if "Qissa" in ser[0] else "jild")}{" · " + K("shu kitob") if sp is p else ""}</div><div class="m">{esc(pick(sp).get("description") or "")}</div></a>' for n, sp in items)
        plan = SERIES_PLAN.get(ser[0])
        ser_html = f'''<section class="sec paper"><div class="wrap"><div class="sec-t"><div><div class="kick">{K("Turkum")}</div><h2>{esc(K(ser[0]))}</h2><p>{K(f"{plan} tadan {len(items)} tasi chiqdi." if plan else f"Turkumda {len(items)} ta kitob.")}</p></div>{progress(plan, len(items)) if plan else ''}</div><div class="grid">{cells}</div></div></section>'''
    sim = [q for q in PAIRS if q['cat'] == p['cat'] and q is not p and (not ser or q.get('series', (None,))[0] != ser[0])][:5]
    if len(sim) < 5:
        sim += [q for q in PAIRS if q is not p and q not in sim and q.get('series', (None,))[0] != (ser[0] if ser else '')][:5 - len(sim)]
    exc = b.get('excerpt') or ''
    toc = b.get('toc') or []
    if lang == 'lotin':
        about = f"«{b['title']}» — {author} qalamiga mansub kitob. Zaytun nashriyoti tomonidan chop etilgan."
    else:
        about = f"«{b['title']}» — {author} қаламига мансуб китоб. Зайтун нашриёти томонидан чоп этилган."
    if desc:
        about += ' ' + desc + ('.' if not desc.endswith('.') else '')
    if pages:
        about += ' ' + (f'Kitob {pages} betdan iborat.' if lang == 'lotin' else f'Китоб {pages} бетдан иборат.')
    about += ' ' + K("Kitobni bepul onlayn o'qish yoki PDF ko'rinishida yuklab olish mumkin.")
    faq = [
        (K('Bu kitob nima haqida?'), (desc + '. ' if desc else '') + (exc[:220] + '…' if exc else about)),
        (K('Kitobni qanday yuklab olsam bo‘ladi?'), K("«PDF yuklab olish» tugmasini bosing. Lotin yoki kirill nashrini tepadagi tugmadan tanlaysiz. Yuklab olish bepul.")),
        (K("Ro'yxatdan o'tish kerakmi?"), K("Yo'q. Kitobni ro'yxatdan o'tmasdan o'qiysiz va yuklab olasiz.")),
    ]
    if ser:
        faq.append((K('Turkumning boshqa kitoblari bormi?'), K(f"Ha, {ser[0]} turkumining {len(SERIES[ser[0]])} ta kitobi kutubxonada bor.")))
    cr = [(K("Bosh sahifa"), rel + ('kirill/' if lang == 'kirill' else '')), (K(cat), f'{rel}bolim/{CAT_SLUG[p["cat"]]}/')]
    if ser:
        cr.append((K(ser[0]), f'{rel}turkum/{slugify(ser[0])}/'))
    cr.append((b['title'], None))
    seg = ''
    if other:
        seg = f'<div class="seg2" role="group" aria-label="Yozuv"><a href="{rel}{lat_path}"{" aria-current=true" if lang == "lotin" else ""}>Lotin yozuvi</a><a href="{rel}{cyr_path}"{" aria-current=true" if lang == "kirill" else ""}>Кирилл ёзуви</a></div>'
    right = ''
    if exc:
        right = f'<aside class="box excerpt"><div class="kick" style="color:#7A5E12">{K("Kitobdan parcha")}</div><p class="q">{esc(exc)}</p><a class="more" href="{reader}" data-open="{open_data}" style="margin-top:18px;color:#6B5210">{K("Davomini o‘qish")} {ICON["arrow"]}</a></aside>'
    body = f'''
<section class="bhero"><div class="bg" style="background-image:url({cover_url(b, rel)})"></div>
  <div class="wrap">
    <div>{bookimg(b, rel, eager=True, w=310)}</div>
    <div>
      {crumbs_html(cr)}
      <div class="tags">{tags}</div>
      <h1>{esc(b['title'])}</h1>
      <p class="sub">{esc(desc)}{' · ' if desc else ''}{K('Muallif')}: <b>{esc(author)}</b></p>
      {seg}
      <div class="acts">
        <a class="btn btn-gold" href="{reader}" data-open="{open_data}">{ICON['read']}{K("Onlayn o'qish")}</a>
        <a class="btn btn-ghost" href="{pdf_url(b, rel, True, fname)}" data-open="{open_data}" download="{esc(fname)}">{ICON['dl']}{K('PDF yuklab olish')}</a>
        <button class="icon-btn" type="button" data-save="{b['id']}" aria-label="{K('Saqlash')}" aria-pressed="false">{ICON['save']}</button>
        <button class="icon-btn" type="button" data-share="{SITE}/{path}" data-done="{K('Havola nusxalandi')}" aria-label="{K('Ulashish')}">{ICON['share']}</button>
      </div>
    </div>
  </div>
</section>
<div class="wrap"><div class="facts">{facts_html}</div></div>
<section class="sec" style="padding-top:56px"><div class="wrap bcols">
  <div class="box">
    <h2>{K("Kitob haqida")}</h2>
    <p class="about">{esc(about)}</p>
    {('<h3>' + K("Mundarija") + '</h3>' + toc_html(toc, K)) if toc else ''}
  </div>
  {right}
</div></section>
{ser_html}
<section class="sec"><div class="wrap"><div class="sec-t"><div><div class="kick">{K("Savollar")}</div><h2>{K("Savol-javob")}</h2></div></div>{faq_block(faq)}</div></section>
<section class="sec paper"><div class="wrap"><div class="sec-t"><div><div class="kick">{K("Tavsiya")}</div><h2>{K("Sizga yoqishi mumkin")}</h2></div></div><div class="grid">{"".join(book_card(q, rel, lang) for q in sim)}</div></div></section>'''
    ld_book = {
        '@context': 'https://schema.org', '@type': 'Book', '@id': SITE + '/' + lat_path + '#book', 'name': p['L']['title'],
        'author': AUTHOR if author == 'Abu Yahyo' else {'@type': 'Person', 'name': p['L'].get('author')},
        'publisher': {'@type': 'Organization', 'name': 'Zaytun nashriyoti', 'url': SITE + '/'},
        'inLanguage': 'uz', 'genre': cat, 'description': desc or about, 'image': SITE + '/covers/' + p['L']['id'] + '.jpg',
        'url': SITE + '/' + lat_path, 'isAccessibleForFree': True, 'datePublished': p['added'][:10],
        'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'USD', 'availability': 'https://schema.org/InStock', 'url': SITE + '/' + lat_path},
        'workExample': [],
    }
    for lg, bb in (('uz-Latn', p['L']), ('uz-Cyrl', p['K'])):
        if bb:
            ld_book['workExample'].append({'@type': 'Book', 'name': bb['title'], 'inLanguage': lg, 'bookFormat': 'https://schema.org/EBook',
                                           'numberOfPages': bb.get('pages'), 'url': SITE + '/' + book_url(p, '', 'lotin' if lg == 'uz-Latn' else 'kirill'),
                                           'image': SITE + '/covers/' + bb['id'] + '.jpg'})
    if ser:
        ld_book['isPartOf'] = {'@type': 'BookSeries', 'name': ser[0], 'url': SITE + '/turkum/' + slugify(ser[0]) + '/'}
        ld_book['position'] = ser[1]
    crumbs = [('Bosh sahifa', SITE + '/'), (cat, SITE + '/bolim/' + CAT_SLUG[p['cat']] + '/')]
    if ser:
        crumbs.append((ser[0], SITE + '/turkum/' + slugify(ser[0]) + '/'))
    crumbs.append((b['title'], SITE + '/' + path))
    ld_bc = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': u} for i, (n, u) in enumerate(crumbs)]}
    ld_faq = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]}
    title = f"{b['title']} — {author} | PDF"
    d = ((desc + '. ' if desc else '') + about)[:300]
    write(path, page(path, title, d, body, lang=lang, active='kitoblar', alt=(lat_path, cyr_path) if other else None,
                     jsonld=[ld_book, ld_bc, ld_faq], image=SITE + '/covers/' + b['id'] + '.jpg'))
    reg(path, p['added'][:10], '0.9')

for p in PAIRS:
    book_page(p, 'lotin')
    book_page(p, 'kirill')

# ===================== RO'YXATLAR =====================
def list_page(path, title, h1, intro, pairs, *, lang='lotin', active='kitoblar', filt=True, ld=None, alt=None, kick='Kutubxona'):
    rel = '../' * (path.strip('/').count('/') + 1)
    K = (lambda s: kir(s)) if lang == 'kirill' else (lambda s: s)
    tabs = ''
    if filt:
        tabs = f'<div class="filters" data-filter style="margin-bottom:34px"><a class="chip" href="#" data-cat="*" aria-current="true">{K("Hammasi")} <b>{len(pairs)}</b></a>' + ''.join(
            f'<a class="chip" href="{rel}bolim/{CAT_SLUG[c]}/" data-cat="{CAT_SLUG[c]}">{esc(K(cat_label(c)))}</a>' for c in CATS) + '</div>'
    cards = ''.join(book_card(p, rel, lang) for p in pairs)
    cr = crumbs_html([(K('Bosh sahifa'), rel + ('kirill/' if lang == 'kirill' else '')), (h1, None)])
    body = phead(K(kick), h1, intro, cr) + f'<section class="sec"><div class="wrap">{tabs}<div class="grid">{cards}</div></div></section>'
    ldl = [{'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': h1, 'url': SITE + '/' + path, 'description': intro,
            'mainEntity': {'@type': 'ItemList', 'itemListElement': [
                {'@type': 'ListItem', 'position': i + 1, 'url': SITE + '/' + book_url(p, '', lang), 'name': (p['L'] if lang == 'lotin' else (p['K'] or p['L']))['title']}
                for i, p in enumerate(pairs)]}}] + (ld or [])
    write(path, page(path, title, intro, body, lang=lang, active=active, jsonld=ldl, alt=alt))
    reg(path, prio='0.8')

list_page('kitoblar/', 'Barcha kitoblar', 'Barcha kitoblar',
          f"Zaytun nashriyotining {len(PAIRS)} ta kitobi. Har biri lotin va kirill yozuvida, bepul.", PAIRS, alt=('kitoblar/', 'kirill/kitoblar/'))
list_page('kirill/kitoblar/', kir('Barcha kitoblar'), kir('Barcha kitoblar'),
          kir(f"Zaytun nashriyotining {len(PAIRS)} ta kitobi. Har biri lotin va kirill yozuvida, bepul."), PAIRS, lang='kirill', alt=('kitoblar/', 'kirill/kitoblar/'))

bl = ''
for c in CATS:
    ps = [p for p in PAIRS if p['cat'] == c]
    lab = cat_label(c)
    list_page(f'bolim/{CAT_SLUG[c]}/', f'{lab} — kitoblar', lab, f"{lab} bo'limidagi {len(ps)} ta kitob. Bepul o'qing va PDF yuklab oling.", ps, active='mavzu', filt=False, kick="Bo'lim")
    bl += f'<a class="chip" href="../bolim/{CAT_SLUG[c]}/">{esc(lab)} <b>{len(ps)}</b></a>'
topics_html = ''.join(f'<a class="topic" href="../{t[1]}"><i>{svg(TOPIC_ICON[t[2]], 22, 1.8)}</i><span><b>{esc(t[0])}</b></span></a>' for t in TOPICS)
write('bolimlar/', page('bolimlar/', "Bo'limlar va mavzular", "Zaytun nashriyoti kitoblari bo'limlar va mavzular bo'yicha.",
      phead('Kutubxona', "Bo'limlar va mavzular", "Kitoblarni mavzu bo'yicha toping.", crumbs_html([('Bosh sahifa', '../'), ("Bo'limlar", None)])) +
      f'<section class="sec"><div class="wrap"><div class="sec-t"><h2>Mavzular</h2></div><div class="topics">{topics_html}</div></div></section>'
      f'<section class="sec paper"><div class="wrap"><div class="sec-t"><h2>Bo\'limlar</h2></div><div class="filters">{bl}</div></div></section>', active='mavzu'))
reg('bolimlar/', prio='0.7')

tl = ''
for name, items in SERIES.items():
    ps = [p for _, p in items]
    plan = SERIES_PLAN.get(name)
    intro = (SERIES_DESC.get(name, '') + '. ' if SERIES_DESC.get(name) else '') + (f"Rejadagi {plan} kitobdan {len(ps)} tasi chiqdi." if plan else f"Turkumda {len(ps)} ta kitob.")
    ld = [{'@context': 'https://schema.org', '@type': 'BookSeries', 'name': name, 'url': SITE + f'/turkum/{slugify(name)}/', 'author': AUTHOR,
           'publisher': {'@type': 'Organization', 'name': 'Zaytun nashriyoti'}, 'hasPart': [{'@type': 'Book', 'name': p['L']['title'], 'url': SITE + '/' + book_url(p, '')} for p in ps]}]
    list_page(f'turkum/{slugify(name)}/', f'{name} — barcha kitoblari', name, intro, ps, active='turkum', filt=False, ld=ld, alt=(f'turkum/{slugify(name)}/', f'kirill/turkum/{slugify(name)}/'), kick='Turkum')
    list_page(f'kirill/turkum/{slugify(name)}/', kir(f'{name} — barcha kitoblari'), (ps[0]['K'] or ps[0]['L'])['title'].split(' (')[0], kir(intro), ps, lang='kirill', active='turkum', filt=False, alt=(f'turkum/{slugify(name)}/', f'kirill/turkum/{slugify(name)}/'), kick='Turkum')
    shelf = ''.join(f'<a href="../{book_url(sp, "")}"><i>{n}</i>{bookimg(sp["L"], "../", w=92)}</a>' for n, sp in items)
    tl += f'''<article class="ser {'g' if 'Asma' in name else 'o'}"><div class="kick">Turkum · {len(ps)} ta kitob</div><h3><a href="../turkum/{slugify(name)}/" style="color:inherit">{esc(name)}</a></h3><p>{esc(SERIES_DESC.get(name, ''))}</p><div class="meta">{progress(plan, len(ps)) if plan else '<span></span>'}<a class="more" href="../turkum/{slugify(name)}/">Ochish {ICON['arrow']}</a></div><div class="shelf">{shelf}</div><div class="ledge"></div></article>'''
write('turkumlar/', page('turkumlar/', 'Kitob turkumlari', "Zaytun nashriyotining kitob turkumlari: Qissalarning go'zali, Asmaul husna va boshqalar.",
      phead('Kutubxona', 'Kitob turkumlari', "Ko'p jildli kitoblar bir joyda.", crumbs_html([('Bosh sahifa', '../'), ('Turkumlar', None)])) +
      f'<section class="sec"><div class="wrap"><div class="series">{tl}</div></div></section>', active='turkum'))
reg('turkumlar/', prio='0.7')

# ===================== HIKMATLAR =====================
n_pg = max(1, math.ceil(len(hik_json) / hk_pages))
def pager(cur):
    return '<nav class="pager" aria-label="Sahifalar">' + ''.join(f'<a href="../{i}/"{" aria-current=page" if i == cur else ""}>{i}</a>' for i in range(1, n_pg + 1)) + '</nav>'
for pg in range(1, n_pg + 1):
    chunk = HIK[(pg - 1) * hk_pages: pg * hk_pages]
    items = ''.join(f'<article class="hk" id="h{h["n"]}"><div class="n">{h["n"]}-HIKMAT</div><blockquote>“{esc(h["q"])}”</blockquote><div class="w">{esc(h["who"])}{(" · " + esc(h["src"])) if h["src"] else ""}</div></article>' for h in chunk)
    lo, hi = chunk[0]['n'], chunk[-1]['n']
    bp = next((p for p in PAIRS if p['L']['id'] == chunk[0]['book']), None)
    extra = f'<div class="acts" style="margin-top:22px"><a class="btn btn-ghost" href="../../{book_url(bp, "")}">{ICON["read"]}«{esc(chunk[0]["bt"])}» kitobini o‘qish</a></div>' if bp else ''
    body = phead('Hikmatlar', f'Hikmatlar: {lo}–{hi}', f"Sahobalar va salaf ulamolarining hikmatli so'zlari. «{chunk[0]['bt']}» kitobidan.", crumbs_html([('Bosh sahifa', '../../'), ('Hikmatlar', '../'), (f'{lo}–{hi}', None)]), extra) + \
        f'<section class="sec" style="padding-top:40px"><div class="wrap">{pager(pg)}<div class="hlist">{items}</div>{pager(pg)}</div></section>'
    ld = [{'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': f'Hikmatlar {lo}–{hi}', 'isPartOf': SITE + '/hikmatlar/', 'about': 'Salaf ulamolarining hikmatli so‘zlari'}]
    write(f'hikmatlar/{pg}/', page(f'hikmatlar/{pg}/', f'Hikmatlar {lo}–{hi} — salaflar so‘zlari', f"Salaf ulamolarining hikmatli so'zlari, {lo}–{hi}-hikmatlar. Kun hikmati kitobidan.", body, active='hikmat', jsonld=ld))
    reg(f'hikmatlar/{pg}/', prio='0.6')
h = hikmat_today()
idx = ''.join(f'<a class="chip" href="{i}/">{(i - 1) * hk_pages + 1}–{min(i * hk_pages, len(HIK))}</a>' for i in range(1, n_pg + 1))
write('hikmatlar/', page('hikmatlar/', 'Hikmatlar — salaf ulamolarining so‘zlari', f"{len(HIK)} ta hikmat: sahobalar va salaf ulamolarining so'zlari. Kun hikmati 1 va 2 kitoblaridan.",
      phead('Hikmatlar', 'Hikmatlar', f"{len(HIK)} ta hikmat: sahobalar va salaf ulamolarining so'zlari. «Kun hikmati» kitoblaridan.", crumbs_html([('Bosh sahifa', '../'), ('Hikmatlar', None)])) +
      f'''<section class="sec"><div class="wrap"><article class="box excerpt" id="hikmat" data-src="../hikmat.json" style="position:static;text-align:center;padding:48px"><div class="kick" style="color:#7A5E12">Bugungi hikmat</div><blockquote class="q" style="margin:10px auto;max-width:760px;font-size:24px">“{esc(h['q'])}”</blockquote><div style="font-size:15px;color:#5E4E1E"><span class="hw">{esc(h['who'])}</span> · <a class="hb" href="{h['href'][1:].replace('hikmatlar/', '')}" style="color:#6B5210;font-weight:600">{esc(h['bt'])}, {h['n']}-hikmat</a></div></article>
<div class="sec-t" style="margin-top:56px"><h2>Barcha hikmatlar</h2></div><div class="filters">{idx}</div></div></section>''', active='hikmat'))
reg('hikmatlar/', prio='0.7')

# ===================== YANGILIKLAR =====================
cards = ''
for n in NEWS_ITEMS:
    blocks = ''
    for bl_ in n.get('blocks', []):
        if bl_['type'] == 'img':
            blocks += f'<img src="../../{esc(bl_["url"])}" alt="" loading="lazy">'
        elif bl_['type'] == 'h':
            blocks += f'<h2>{esc(bl_["text"])}</h2>'
        elif bl_['type'] == 'p':
            blocks += f'<p>{esc(bl_["text"])}</p>'
    path = f'yangiliklar/{n["id"]}/'
    body = phead(uzdate(n['date']), n['title'], n.get('excerpt', '')[:220], crumbs_html([('Bosh sahifa', '../../'), ('Yangiliklar', '../'), (n['title'][:40] + ('…' if len(n['title']) > 40 else ''), None)])) + \
        f'<section class="sec"><div class="wrap"><article class="prose">{blocks}</article></div></section>'
    ld = [{'@context': 'https://schema.org', '@type': 'NewsArticle', 'headline': n['title'], 'datePublished': n['date'], 'dateModified': n.get('modified', n['date']),
           'image': [SITE + '/' + n['cover']], 'publisher': {'@type': 'Organization', 'name': 'Zaytun nashriyoti', 'logo': {'@type': 'ImageObject', 'url': SITE + '/static/logo-512.png'}}}]
    write(path, page(path, n['title'], n.get('excerpt', '')[:200], body, active='yangilik', jsonld=ld, image=SITE + '/' + n['cover']))
    reg(path, n['date'][:10], '0.5')
    cards += f'<a href="{n["id"]}/"><img src="../{esc(n["cover"])}" alt="" loading="lazy"><div class="tx"><div class="d">{uzdate(n["date"])}</div><div class="t">{esc(n["title"])}</div></div></a>'
write('yangiliklar/', page('yangiliklar/', 'Yangiliklar', 'Zaytun nashriyotining yangi kitoblari va yangiliklari.',
      phead('Nashriyot', 'Yangiliklar', 'Yangi kitoblar va nashriyot yangiliklari.', crumbs_html([('Bosh sahifa', '../'), ('Yangiliklar', None)])) +
      f'<section class="sec"><div class="wrap"><div class="news">{cards}</div></div></section>', active='yangilik'))
reg('yangiliklar/', prio='0.6')

# ===================== ILOVA =====================
app = D.get('app', {})
apk = 'https://github.com/kutubxonamiz/kutubxonamiz-kitoblar/releases/latest/download/Kutubxonamiz.apk' if PREVIEW else '../yuklab/ilova'
write('ilova/', page('ilova/', 'Kutubxonamiz ilovasi — Android', "Kutubxonamiz: Zaytun nashriyotining barcha kitoblari bitta ilovada. Internetsiz o'qish, lotin va kirill yozuvi. Android uchun bepul.",
      phead('Android · bepul', 'Kutubxonamiz ilovasi', "Barcha kitoblar bitta ilovada. Internetsiz o'qing, xatcho'p qo'ying, yangi kitoblar ilovaga o'zi qo'shiladi.", crumbs_html([('Bosh sahifa', '../'), ('Ilova', None)]),
            f'<div class="acts" style="margin-top:26px"><a class="btn btn-gold" href="{apk}" download>{ICON["dl"]}Ilovani yuklab olish</a><span class="badge dk">Versiya {esc(app.get("versionName", ""))}</span></div>') +
      '''<section class="sec"><div class="wrap duo"><article class="box"><h2>Qanday o'rnatiladi</h2><ol style="margin:0;padding-left:22px;line-height:1.9;font-size:16.5px"><li>«Ilovani yuklab olish» tugmasini bosing.</li><li>Yuklangan faylni oching.</li><li>Telefon ruxsat so'rasa, «Ruxsat berish»ni tanlang.</li><li>O'rnatish tugagach, ilovani oching.</li></ol></article>
<article class="box excerpt" style="position:static"><h2>Xavotir olmang</h2><p class="about">Ilova Google Play'da bo'lmagani uchun telefon ogohlantirish ko'rsatishi mumkin. Ilova xavfsiz: o'rnatish jarayonidagi so'rovlarni tasdiqlab, bemalol o'rnatavering.</p></article></div></section>''',
      active='ilova', jsonld=[{'@context': 'https://schema.org', '@type': 'MobileApplication', 'name': 'Kutubxonamiz', 'operatingSystem': 'Android',
                               'applicationCategory': 'BookApplication', 'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'USD'}, 'publisher': {'@id': SITE + '/#org'}}]))
reg('ilova/', prio='0.7')

# ===================== BIZ HAQIMIZDA =====================
write('biz-haqimizda/', page('biz-haqimizda/', 'Biz haqimizda', "Zaytun nashriyoti — islomiy kitoblarni bepul tarqatadigan nashriyot.",
      phead('Nashriyot', 'Zaytun nashriyoti', "Islomiy kitoblarni o'zbek tilida, lotin va kirill yozuvida chop etamiz va bepul tarqatamiz.", crumbs_html([('Bosh sahifa', '../'), ('Biz haqimizda', None)])) +
      f'''<section class="sec"><div class="wrap bcols"><article class="box prose" style="max-width:none"><h2>Biz kimmiz</h2><p>Zaytun nashriyoti kitoblarining aksariyati Abu Yahyo qalamiga mansub: «Qissalarning go'zali» (Yusuf surasi tafsiri), «Asmaul husna», «Kun hikmati», «Iblisning nayranglari» va boshqalar. Hozirgacha {len(PAIRS)} ta kitob chop etildi.</p><p>Kitoblarimiz sotilmaydi. Barchasi shu saytda, Kutubxonamiz ilovasida va Telegram kanalimizda bepul.</p></article>
<aside class="box excerpt" style="position:static"><h2>Biz bilan bog'lanish</h2><div class="acts" style="margin-top:12px">{social_links('btn btn-dark') or '<p class="about">Ijtimoiy tarmoq havolalari tez orada qo‘shiladi.</p>'}</div></aside></div></section>
<section class="sec paper"><div class="wrap"><div class="sec-t"><h2>Ko'p beriladigan savollar</h2></div>{faq_block(FAQ)}</div></section>''', jsonld=[dict(ORG, **{'@context': 'https://schema.org'})]))
reg('biz-haqimizda/', prio='0.5')

# ===================== QIDIRUV, SAQLANGAN, TANLASH =====================
write('qidiruv/', page('qidiruv/', 'Qidiruv', 'Zaytun nashriyoti kitoblari bo‘yicha qidiruv.',
      phead('Qidiruv', 'Kitob yoki mavzu qidiring', 'Kitob nomi, mavzu yoki dars nomi bo‘yicha qidiring.', crumbs_html([('Bosh sahifa', '../'), ('Qidiruv', None)]),
            f'<form id="sform" class="search" role="search" data-src="../search.json" data-found="Topildi" data-none="Hech narsa topilmadi. Boshqa so‘z bilan urinib ko‘ring."><label for="qs" class="vh">Qidirish</label><input id="qs" name="q" placeholder="Masalan: Asmaul husna, Yusuf, ramazon" autocomplete="off"><button class="btn btn-gold" type="submit">{ICON["search"]}<span>Topish</span></button></form>') +
      '<section class="sec"><div class="wrap" id="sres" aria-live="polite"></div></section>', active='search', robots='noindex, follow'))
write('saqlangan/', page('saqlangan/', 'Saqlangan kitoblar', 'Saqlagan kitoblaringiz.',
      phead('Shaxsiy javon', 'Saqlangan kitoblar', "Kitob sahifasidagi saqlash belgisini bossangiz, kitob shu yerda chiqadi. Ro'yxatdan o'tish shart emas.", crumbs_html([('Bosh sahifa', '../'), ('Saqlangan', None)])) +
      '<section class="sec"><div class="wrap"><p id="saved-empty" class="muted">Hozircha saqlangan kitob yo\'q.</p><div class="grid" id="saved" data-src="../search.json"></div></div></section>', active='saved', robots='noindex, follow'))

TOPIC_OF = {'Tafsir': 'tafsir', 'Asma ul husna': 'aqida', 'Ayol va qizlar uchun': 'ayol', 'Hikmatlar': 'hikmat', 'Odob': 'odob', 'Iblis': 'aqida',
            'Ramazon': 'ibodat', 'Tushlar': 'umumiy', 'Tolibi ilmlar uchun': 'ilm', 'Siyosat': 'siyrat', 'Umumiy': 'umumiy'}
qd = [{'u': '/' + book_url(p, ''), 'c': '/covers/' + p['L']['id'] + '.jpg', 't': p['L']['title'], 'pages': p['L'].get('pages'),
       'topic': TOPIC_OF.get(p['cat'], 'umumiy')} for p in sorted(PAIRS, key=lambda p: (p.get('series', ('', 0))[1] or 0))]
def opts(name, items):
    return ''.join(f'<label class="opt"><input type="radio" name="{name}" value="{v}"{" checked" if i == 0 else ""}><span>{t}</span></label>' for i, (v, t) in enumerate(items))
write('tanlash/', page('tanlash/', 'Qaysi kitobdan boshlay?', '3 ta savolga javob bering — sizga mos kitobni tavsiya qilamiz.',
      phead('Tavsiya', 'Qaysi kitobdan boshlay?', '3 ta savolga javob bering, sizga mos kitoblarni tavsiya qilamiz.', crumbs_html([('Bosh sahifa', '../'), ('Tavsiya', None)])) +
      f'''<section class="sec"><div class="wrap"><form id="quiz" class="quiz box">
<fieldset><legend>1. Kim o'qiydi?</legend>{opts('who', [('any', 'Men o‘zim'), ('ayol', 'Ayol yoki qiz'), ('yosh', 'Yoshlar')])}</fieldset>
<fieldset><legend>2. Qaysi mavzu qiziq?</legend>{opts('topic', [('any', 'Farqi yo‘q'), ('tafsir', 'Qur’on tafsiri'), ('aqida', 'Alloh va aqida'), ('hikmat', 'Hikmatlar'), ('odob', 'Odob-axloq'), ('ayol', 'Ayollar uchun'), ('ibodat', 'Ibodat, Ramazon'), ('siyrat', 'Siyrat'), ('ilm', 'Ilm talabi')])}</fieldset>
<fieldset><legend>3. Qancha vaqtingiz bor?</legend>{opts('len', [('any', 'Katta kitob ham bo‘laveradi'), ('short', 'Qisqaroq kitob (250 betgacha)')])}</fieldset>
<button class="btn btn-dark" type="submit">Tavsiyani ko'rish {ICON['arrow']}</button></form>
<script type="application/json" id="quiz-data">{json.dumps(qd, ensure_ascii=False).replace('</', '<\\/')}</script>
<div id="quiz-res" aria-live="polite" style="margin-top:40px"></div></div></section>'''))
reg('tanlash/', prio='0.5')
# ===================== O'QISH (PDF.js) =====================
reader_html = '''<!doctype html><html lang="uz"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Onlayn o'qish — Zaytun nashriyoti</title><meta name="robots" content="noindex">
<link rel="icon" href="../static/logo-64.png">
<style>
body{margin:0;background:#2B2F22;color:#F7F1DC;font:500 15px Inter,system-ui,sans-serif}
.tb{position:sticky;top:0;z-index:5;display:flex;align-items:center;gap:8px;padding:10px 12px;background:#1E2410;flex-wrap:wrap}
.tb a,.tb button{display:inline-grid;place-items:center;min-width:44px;height:44px;padding:0 12px;border-radius:12px;border:0;background:#2F3A17;color:#F7F1DC;font:600 15px Inter,sans-serif;cursor:pointer;text-decoration:none}
.tb .gold{background:#D4AE45;color:#1E2410}
.tb .t{flex:1;min-width:120px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-weight:700}
.tb input{width:64px;height:40px;border-radius:10px;border:0;text-align:center;font:600 15px Inter,sans-serif}
#pages{display:flex;flex-direction:column;align-items:center;gap:14px;padding:16px 8px 60px}
canvas{max-width:100%;height:auto;background:#fff;box-shadow:0 10px 30px #0006;border-radius:4px}
.ph{background:#E8E2CF;border-radius:4px}
#msg{padding:40px 20px;text-align:center;max-width:520px;margin:0 auto;line-height:1.6}
#msg a{color:#D4AE45}
</style></head><body>
<div class="tb"><a href="#" id="back" aria-label="Orqaga">←</a><span class="t" id="title">Kitob</span>
<button id="prev" aria-label="Oldingi bet">‹</button><label><span style="position:absolute;left:-9999px">Bet</span><input id="pg" inputmode="numeric" value="1"></label><span id="tot"></span><button id="next" aria-label="Keyingi bet">›</button>
<button id="zo" aria-label="Kichraytirish">−</button><button id="zi" aria-label="Kattalashtirish">+</button><a class="gold" id="dl" href="#">PDF</a></div>
<div id="msg">Kitob yuklanmoqda…</div><div id="pages"></div>
<script src="https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js"></script>
<script>
(function(){
var P=new URLSearchParams(location.search),id=(P.get('id')||'').replace(/[^0-9a-f]/g,''),slug=(P.get('s')||'').replace(/[^a-z0-9-]/g,''),kir=P.get('k')==='1';
var back=document.getElementById('back');back.href='/'+(kir?'kirill/':'')+'kitob/'+slug+'/';
var src='/pdf/'+id+'.pdf';document.getElementById('dl').href=src+'?dl=1';
var store={get:function(k,d){try{var v=localStorage.getItem('zn:'+k);return v?JSON.parse(v):d}catch(e){return d}},set:function(k,v){try{localStorage.setItem('zn:'+k,JSON.stringify(v))}catch(e){}}};
var prog=store.get('prog',{}),start=prog[id]||1,scale=1,doc=null,cur=start,rendered={},io;
fetch('/search.json').then(function(r){return r.json()}).then(function(a){a.forEach(function(b){if(b.id===id){document.getElementById('title').textContent=b.t;document.title=b.t+' — o‘qish';window._b=b}})}).catch(function(){});
pdfjsLib.GlobalWorkerOptions.workerSrc='https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js';
pdfjsLib.getDocument({url:src,disableAutoFetch:true,disableStream:false,rangeChunkSize:262144}).promise.then(function(d){
 doc=d;document.getElementById('msg').remove();document.getElementById('tot').textContent='/ '+d.numPages;
 var box=document.getElementById('pages');
 for(var i=1;i<=d.numPages;i++){var c=document.createElement('div');c.className='ph';c.id='p'+i;c.dataset.n=i;c.style.width=Math.min(900,innerWidth-16)+'px';c.style.height=Math.round(Math.min(900,innerWidth-16)*1.414)+'px';box.appendChild(c)}
 io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){var n=+e.target.dataset.n;render(n);if(n+1<=doc.numPages)render(n+1);if(e.intersectionRatio>0.3){cur=n;mark()}}})},{rootMargin:'600px 0px',threshold:[0,0.3]});
 box.querySelectorAll('.ph').forEach(function(x){io.observe(x)});
 go(start,true);
}).catch(function(){document.getElementById('msg').innerHTML='Kitobni ochib bo‘lmadi. <a href="'+src+'?dl=1">PDF faylni yuklab oling</a>.'});
function render(n){if(rendered[n])return;rendered[n]=1;doc.getPage(n).then(function(pg){var w=Math.min(900,innerWidth-16)*scale,vp=pg.getViewport({scale:1}),s=w/vp.width,v=pg.getViewport({scale:s*(window.devicePixelRatio||1)});var cv=document.createElement('canvas');cv.width=v.width;cv.height=v.height;cv.style.width=w+'px';cv.setAttribute('aria-label',n+'-bet');var ph=document.getElementById('p'+n);ph.replaceWith(cv);cv.id='p'+n;cv.dataset.n=n;io.observe(cv);pg.render({canvasContext:cv.getContext('2d'),viewport:v})})}
function go(n,instant){n=Math.max(1,Math.min(doc.numPages,n));var el=document.getElementById('p'+n);if(el)el.scrollIntoView({behavior:instant?'auto':'smooth'});cur=n;mark()}
function mark(){document.getElementById('pg').value=cur;prog[id]=cur;store.set('prog',prog);var b=window._b;if(b)store.set('last',{href:b.u,title:b.t,cover:b.c,page:cur,pages:doc.numPages,t:Date.now()})}
document.getElementById('prev').onclick=function(){go(cur-1)};document.getElementById('next').onclick=function(){go(cur+1)};
document.getElementById('pg').onchange=function(){go(parseInt(this.value,10)||1)};
function rez(f){scale=Math.max(0.6,Math.min(2.5,scale*f));var keep=cur;rendered={};document.querySelectorAll('#pages canvas,#pages .ph').forEach(function(el){var c=document.createElement('div');c.className='ph';c.id=el.id;c.dataset.n=el.dataset.n;var w=Math.min(900,innerWidth-16)*scale;c.style.width=w+'px';c.style.height=Math.round(w*1.414)+'px';el.replaceWith(c);io.observe(c)});go(keep,true)}
document.getElementById('zi').onclick=function(){rez(1.2)};document.getElementById('zo').onclick=function(){rez(1/1.2)};
})();
</script></body></html>'''
write('oqish/', reader_html)

# ===================== 404, robots, sitemap, llms =====================
write('404.html', page('404/', 'Sahifa topilmadi', 'Sahifa topilmadi.', phead('404', 'Sahifa topilmadi', 'Bu manzilda sahifa yo‘q. Bosh sahifaga qayting yoki qidiruvdan foydalaning.', '', '<div class="acts" style="margin-top:24px"><a class="btn btn-gold" href="/">Bosh sahifa</a><a class="btn btn-ghost" href="/qidiruv/">Qidiruv</a></div>'), robots='noindex'))

# Google Search Console tasdiq fayllari
for _g in ['google6bb291536969b92d.html']:
    with open(os.path.join(OUT,_g),'w') as f: f.write('google-site-verification: '+_g)

with open(os.path.join(OUT, 'robots.txt'), 'w') as f:
    f.write('# Barcha qidiruv tizimlari va sun\'iy intellekt botlari uchun ochiq\n')
    for ua in ['*', 'Googlebot', 'Bingbot', 'YandexBot', 'GPTBot', 'OAI-SearchBot', 'ChatGPT-User', 'ClaudeBot', 'Claude-User', 'Claude-SearchBot',
               'PerplexityBot', 'Perplexity-User', 'Google-Extended', 'Applebot', 'Applebot-Extended', 'CCBot', 'meta-externalagent', 'DuckAssistBot']:
        f.write(f'User-agent: {ua}\nAllow: /\n\n')
    f.write('Disallow: /oqish/\n\n')
    f.write(f'Sitemap: {SITE}/sitemap.xml\n')

with open(os.path.join(OUT, 'sitemap.xml'), 'w') as f:
    f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
    for u, lm, pr in SITEMAP:
        f.write(f'  <url><loc>{esc(u)}</loc><lastmod>{lm}</lastmod><priority>{pr}</priority></url>\n')
    f.write('</urlset>\n')

with open(os.path.join(OUT, 'llms.txt'), 'w') as f:
    f.write(f'# Zaytun nashriyoti — onlayn kutubxona\n\n> O\'zbek tilidagi islomiy kitoblar: {len(PAIRS)} ta kitob, har biri lotin va kirill yozuvida. Barchasi bepul: onlayn o\'qish va PDF yuklab olish mumkin. Kitoblarning aksariyati Abu Yahyo qalamiga mansub.\n\n')
    f.write('Asosiy turkumlar: «Qissalarning go\'zali» (Yusuf surasining tafsiri, Ahsanul qasas), «Asmaul husna» (Allohning go\'zal ismlari sharhi), «Kun hikmati» (salaflar hikmatlari).\n\n')
    for c in CATS:
        f.write(f'## {cat_label(c)}\n\n')
        for p in [q for q in PAIRS if q['cat'] == c]:
            L = p['L']
            d = (L.get('description') or '').strip()
            f.write(f'- [{L["title"]}]({SITE}/{book_url(p, "")}): {L.get("author") or "Abu Yahyo"}' + (f'. {d}' if d else '') + (f'. {L["pages"]} bet' if L.get('pages') else '') + '. Bepul PDF, lotin va kirill.\n')
        f.write('\n')
    f.write(f'## Boshqa\n\n- [Hikmatlar]({SITE}/hikmatlar/): {len(HIK)} ta hikmat\n- [Kutubxonamiz ilovasi]({SITE}/ilova/): Android ilova\n- [Yangiliklar]({SITE}/yangiliklar/)\n')
    for k, n in SOCIAL:
        if LINKS[k]: f.write(f'- [{n}]({LINKS[k]})\n')

with open(os.path.join(OUT, '_headers'), 'w') as f:
    f.write('/static/*\n  Cache-Control: public, max-age=604800\n/covers/*\n  Cache-Control: public, max-age=604800\n/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n')

if not PREVIEW:
    shutil.copytree(os.path.join(os.path.dirname(__file__), 'functions'), os.path.join(OUT, 'functions'), dirs_exist_ok=True)
else:
    os.remove(os.path.join(OUT, '_headers'))
print('sahifalar:', len(SITEMAP), 'kitob juftlari:', len(PAIRS), 'turkumlar:', list(SERIES.keys()))
