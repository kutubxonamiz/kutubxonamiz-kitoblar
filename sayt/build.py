#!/usr/bin/env python3
"""Zaytun nashriyoti sayti: data.json + news.json dan statik sayt yasaydi.
Ishlatish: python3 build.py data.json news.json covers_dir out_dir [--preview]
"""
import json, os, re, sys, shutil, html, datetime, math
from urllib.parse import quote

DATA, NEWS, COVERS, OUT = sys.argv[1:5]
PREVIEW = '--preview' in sys.argv

SITE = os.environ.get('SITE_URL', 'https://zaytunnashriyoti.pages.dev').rstrip('/')
GH = 'https://github.com/kutubxonamiz/kutubxonamiz-kitoblar/releases/download/kitoblar'
LINKS = {  # foydalanuvchi yuborgach to'ldiriladi
    'telegram': os.environ.get('TG_URL', ''),
    'instagram': os.environ.get('IG_URL', ''),
    'youtube': os.environ.get('YT_URL', ''),
}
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
ICON = {
    'tg': '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m21 4-18 7 6 2 2 6 3-4 5 4z"/></svg>',
    'read': '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M2 5h7a3 3 0 0 1 3 3v12a2 2 0 0 0-2-2H2zM22 5h-7a3 3 0 0 0-3 3v12a2 2 0 0 1 2-2h8z"/></svg>',
    'dl': '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 3v12m-5-5 5 5 5-5M4 20h16"/></svg>',
    'save': '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M6 4h12v17l-6-4-6 4z"/></svg>',
    'share': '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.6 13.5 6.8 4M15.4 6.5l-6.8 4"/></svg>',
    'search': '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>',
    'menu': '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h10"/></svg>',
}
LEAF = '<svg class="leaf" viewBox="0 0 200 200" fill="none" stroke="#3F4C20" stroke-width="2" aria-hidden="true"><path d="M100 190V60"/><path d="M100 120c-30-10-50-30-55-60 30 5 50 25 55 60z"/><path d="M100 95c25-10 45-30 50-60-28 6-46 26-50 60z"/><path d="M100 150c22-6 40-20 48-44-24 2-42 18-48 44z"/><path d="M100 70c-18-8-30-24-32-46 18 6 30 22 32 46z"/></svg>'
BNAV_ICONS = {
    'home': 'M3 11 12 4l9 7v9h-6v-6H9v6H3z', 'books': 'M5 4h10a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3zM5 17a3 3 0 0 1 3-3h10',
    'search': 'M11 4a7 7 0 1 1 0 14 7 7 0 0 1 0-14zM20 20l-3.5-3.5', 'saved': 'M6 4h12v17l-6-4-6 4z', 'hikmat': 'M12 3c3 4 5 7 5 10a5 5 0 0 1-10 0c0-3 2-6 5-10z'}

def social_links(cls='btn btn-line'):
    out = []
    for k, label in (('telegram', 'Telegram'), ('instagram', 'Instagram'), ('youtube', 'YouTube')):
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
    nav_items = [('', 'Kitoblar', 'kitoblar/'), ('turkum', 'Turkumlar', 'turkumlar/'), ('mavzu', "Bo'limlar", 'bolimlar/'),
                 ('hikmat', 'Hikmatlar', 'hikmatlar/'), ('yangilik', 'Yangiliklar', 'yangiliklar/'), ('ilova', 'Ilova', 'ilova/')]
    navh = ''.join(f'<a href="{rel}{h}"{" aria-current=page" if active == k else ""}>{K(t)}</a>' for k, t, h in nav_items[1:])
    navh = f'<a href="{rel}kitoblar/"{" aria-current=page" if active == "kitoblar" else ""}>{K("Kitoblar")}</a>' + navh
    if alt:
        segl = f'<div class="seg" role="group" aria-label="Yozuv"><a href="{rel}{alt[0]}"{" aria-current=true" if lang == "lotin" else ""}>Lotin</a><a href="{rel}{alt[1]}"{" aria-current=true" if lang == "kirill" else ""}>Кирилл</a></div>'
    else:
        segl = f'<div class="seg" role="group" aria-label="Yozuv"><a href="{rel}"{" aria-current=true" if lang == "lotin" else ""}>Lotin</a><a href="{rel}kirill/"{" aria-current=true" if lang == "kirill" else ""}>Кирилл</a></div>'
    tg = f'<a class="btn btn-gold tg" href="{esc(LINKS["telegram"])}" rel="noopener" target="_blank">{ICON["tg"]}Telegram</a>' if LINKS['telegram'] else ''
    bn = [('home', 'Bosh', ''), ('books', 'Kitoblar', 'kitoblar/'), ('search', 'Qidiruv', 'qidiruv/'), ('saved', 'Saqlangan', 'saqlangan/'), ('hikmat', 'Hikmat', 'hikmatlar/')]
    bnav = ''.join(f'<a href="{rel}{h}"{" aria-current=page" if active == k or (k == "books" and active == "kitoblar") else ""}><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="{BNAV_ICONS[k]}"/></svg>{K(t)}</a>' for k, t, h in bn)
    ld = ''
    for j in (jsonld or []):
        ld += '<script type="application/ld+json">' + json.dumps(j, ensure_ascii=False).replace('</', '<\\/') + '</script>'
    img = image or SITE + '/static/og.jpg'
    ttl = title if 'Zaytun' in title else f'{title} — Zaytun nashriyoti'
    return f'''<!doctype html>
<html lang="{hl}">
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
<meta name="theme-color" content="#2F3A17">
<link rel="icon" href="{rel}static/logo-64.png">
<link rel="apple-touch-icon" href="{rel}static/logo-180.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{rel}static/style.css">
{'<style>h1,h2,h3,.sg,.quote,.brand b,.stat .v,.toc li .p,.hk blockquote{font-family:Inter,system-ui,sans-serif!important}</style>' if lang == 'kirill' else ''}
{ld}
</head>
<body>
<a class="skip" href="#main">{K("Asosiy qismga o'tish")}</a>
<header class="top wrap">
  <div class="bar">
    <a class="brand" href="{rel}{'kirill/' if lang == 'kirill' else ''}"><img src="{rel}static/logo-88.png" alt="" width="44" height="44"><span><b>{K("Zaytun nashriyoti")}</b><small>{K("Onlayn kutubxona")}</small></span></a>
    <nav class="nav" aria-label="{K('Asosiy menyu')}">{navh}</nav>
    <div class="tools">{segl}{tg}<button class="menu-btn" aria-label="{K('Menyu')}" aria-expanded="false">{ICON['menu']}</button></div>
  </div>
</header>
<main id="main" class="wrap">
{body}
</main>
<footer class="f wrap"><span>© {TODAY.year} {K("Zaytun nashriyoti. Kitoblar bepul tarqatiladi.")}</span><span><a href="{rel}biz-haqimizda/">{K("Biz haqimizda")}</a> · <a href="{rel}qidiruv/">{K("Qidiruv")}</a> · <a href="{rel}sitemap.xml">Sitemap</a></span></footer>
<nav class="bnav" aria-label="{K('Pastki menyu')}">{bnav}</nav>
<script src="{rel}static/app.js" defer></script>
</body>
</html>'''

def write(path, content):
    fp = os.path.join(OUT, path.strip('/'), 'index.html') if not path.endswith(('.xml', '.txt', '.json', '.html')) else os.path.join(OUT, path)
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    if PREVIEW and fp.endswith('.html'):
        content = re.sub(r'(href="(?!https?:|#|mailto:)[^"]*?/)(#[^"]*)?"', lambda m: m.group(1) + 'index.html' + (m.group(2) or '') + '"', content)
        content = re.sub(r'href=""', 'href="index.html"', content)
        content = content.replace('<meta name="description"', '<meta name="claude:search" content="Zaytun nashriyoti onlayn kutubxonasi sayti: islomiy kitoblar katalogi, kitob sahifalari, hikmatlar, qidiruv. Zaytun rangidagi bento uslubidagi sayt namunasi."><meta name="description"', 1)
    with open(fp, 'w', encoding='utf-8') as f:
        f.write(content)

SITEMAP = []
def reg(path, lastmod=None, prio='0.6'):
    SITEMAP.append((SITE + '/' + path.strip('/') + ('/' if path.strip('/') else ''), lastmod or TODAY.isoformat(), prio))

ORG = {'@type': 'Organization', '@id': SITE + '/#org', 'name': 'Zaytun nashriyoti', 'url': SITE + '/', 'logo': SITE + '/static/logo-512.png',
       'sameAs': [v for v in LINKS.values() if v]}
AUTHOR = {'@type': 'Person', 'name': 'Abu Yahyo'}

def book_card(p, rel, lang='lotin'):
    b = p['L'] if lang == 'lotin' or not p['K'] else p['K']
    meta = cat_label(p['cat']) if lang == 'lotin' else kir(cat_label(p['cat']))
    return (f'<a class="bk" href="{book_url(p, rel, lang)}" data-c="{CAT_SLUG[p["cat"]]}">'
            f'<img src="{cover_url(b, rel)}" alt="{esc(b["title"])} muqovasi" loading="lazy" width="300" height="426">'
            f'<div class="t">{esc(b["title"])}</div><div class="m">{esc(meta)}</div></a>')

def steps_bar(total, done, on, off):
    return f'<div class="steps" style="grid-template-columns:repeat({total},minmax(0,1fr))" aria-label="{total} tadan {done} tasi chiqdi">' + ''.join(
        f'<span style="background:{on if i < done else off}"></span>' for i in range(total)) + '</div>'

TOPICS = [  # mavzu nomi, bo'lim yoki qidiruv
    ("Yusuf alayhissalom qissasi", 'turkum/qissalarning-gozali/'),
    ("Allohning ismlari va sifatlari", 'turkum/asmaul-husna/'),
    ("Ayollar uchun", 'bolim/ayol-va-qizlar-uchun/'),
    ("Hikmatlar", 'hikmatlar/'),
    ("Shayton va vasvasa", 'turkum/iblisning-nayranglari/'),
    ("Ramazon", 'bolim/ramazon/'),
    ("Suhbat odobi", 'bolim/odob/'),
    ("Siyrat va siyosat", 'bolim/siyosat/'),
    ("Tush tabiri", 'bolim/tushlar/'),
    ("Ilm talabi", 'bolim/tolibi-ilmlar-uchun/'),
    ("Fatvolar", 'kitob/muslima-ayolga-tegishli-fatvolar/'),
    ("Konstitutsiya va islom", 'kitob/konstitutsiya-islom-kozoynagida/'),
]

def faq_block(items, K=lambda s: s):
    return '<div class="cols2 faq">' + ''.join(f'<details><summary>{esc(K(q))}</summary><p>{esc(K(a))}</p></details>' for q, a in items) + '</div>'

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

# --- statik fayllar
shutil.copytree(os.path.join(os.path.dirname(__file__), 'static'), os.path.join(OUT, 'static'), dirs_exist_ok=True)
os.makedirs(os.path.join(OUT, 'covers'), exist_ok=True)
_nd = os.path.join(os.path.dirname(NEWS), 'news')
if os.path.isdir(_nd):
    shutil.copytree(_nd, os.path.join(OUT, 'news'), dirs_exist_ok=True)
for b in BOOKS:
    src = os.path.join(COVERS, b['id'] + '.jpg')
    if os.path.exists(src):
        shutil.copy(src, os.path.join(OUT, 'covers', b['id'] + '.jpg'))

# --- qidiruv va yordamchi json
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

# ===================== BOSH SAHIFA =====================
def home(lang='lotin'):
    rel = '' if lang == 'lotin' else '../'
    K = (lambda s: kir(s)) if lang == 'kirill' else (lambda s: s)
    newest = PAIRS[0]
    nb = newest['L'] if lang == 'lotin' else (newest['K'] or newest['L'])
    h = hikmat_today()
    n_books = len(PAIRS)
    # turkum kartalari
    def series_card(name, cls, kickcls, link_color, slug):
        items = SERIES.get(name, [])
        if not items:
            return ''
        first, last = items[0][1], items[-1][1]
        plan = SERIES_PLAN.get(name, len(items))
        fb = first['L'] if lang == 'lotin' else (first['K'] or first['L'])
        lb = last['L'] if lang == 'lotin' else (last['K'] or last['L'])
        on, off = ('#5F7029', '#C9CFA6') if 'olive' in cls else ('#B88E22', '#E8D59A')
        word = 'kitob' if 'Qissa' in name else 'jild'
        return f'''<section class="c {cls} s6 series">
  <div class="covs"><img src="{cover_url(fb, rel)}" alt="{esc(fb['title'])}" loading="lazy"><img src="{cover_url(lb, rel)}" alt="{esc(lb['title'])}" loading="lazy"></div>
  <div style="flex:1;min-width:0">
    <div class="kick" style="color:{kickcls}">{K('Turkum')}</div>
    <h2 class="h2" style="margin:6px 0">{esc(K(name))}</h2>
    <p class="muted" style="margin:0">{esc(K(SERIES_DESC.get(name, '')))}. {K(f"{plan} {word}dan {len(items)} tasi chiqdi.")}</p>
    {steps_bar(plan, len(items), on, off)}
    <a href="{rel}{'kirill/' if lang == 'kirill' else ''}turkum/{slugify(name)}/" style="font-weight:700;color:{link_color}">{K(f"{len(items)} ta {word}ni ko'rish")} →</a>
  </div>
</section>'''
    topics = ''.join(f'<a class="chip" href="{rel}{t[1]}">{esc(K(t[0]))}</a>' for t in TOPICS)
    tabs = f'<a class="chip" href="#" data-cat="*" aria-current="true">{K("Hammasi")}</a>' + ''.join(
        f'<a class="chip" href="{rel}bolim/{CAT_SLUG[c]}/" data-cat="{CAT_SLUG[c]}">{esc(K(cat_label(c)))}</a>' for c in CATS)
    cards = ''.join(book_card(p, rel, lang) for p in PAIRS)
    news = ''.join(f'<a href="{rel}yangiliklar/{n["id"]}/"><img src="{rel}{esc(n["cover"])}" alt="" loading="lazy"><div class="d">{uzdate(n["date"])}</div><div class="t">{esc(n["title"])}</div></a>' for n in NEWS_ITEMS[:3])
    hk_html = ''
    if h:
        hk_html = f'''<section class="c goldsoft s7" id="hikmat" data-src="{rel}hikmat.json" style="display:flex;flex-direction:column;gap:12px">
  <div style="display:flex;justify-content:space-between;align-items:center"><span class="kick" style="color:var(--gold-txt)">{K('Bugungi hikmat')}</span><a href="{rel}hikmatlar/" style="font-size:14px;font-weight:600;color:var(--gold-link)">{K('Barcha hikmatlar')} →</a></div>
  <blockquote class="quote">“{esc(h['q'])}”</blockquote>
  <div style="font-size:14px;color:#5E4E1E"><span class="hw">{esc(h['who'])}</span> · <a class="hb" href="{h['href'][1:] if not rel else rel + h['href'][1:]}" style="color:var(--gold-link);font-weight:600">{esc(h['bt'])}, {h['n']}-hikmat</a></div>
</section>'''
    tg = LINKS['telegram']
    body = f'''
<div class="bento">
  <section class="c dark s8 hero">
    {LEAF}
    <div style="position:relative">
      <span class="pill">{K("Ro'yxatdan o'tish shart emas · hammasi bepul")}</span>
      <h1 class="h-big">{K("Har bir savolingizga — bir kitob")}</h1>
      <p class="lead">{K(f"Zaytun nashriyotining {n_books} ta kitobi lotin va kirill yozuvida. Brauzerda o'qing yoki PDF yuklab oling.")}</p>
    </div>
    <form class="hsearch" action="{rel}qidiruv/" method="get" role="search" style="position:relative">
      <label for="qh" style="display:block;font-size:13px;color:#CFD2B4;margin-bottom:8px">{K("Nimani o'qimoqchisiz?")}</label>
      <div class="search"><input id="qh" name="q" placeholder="{K('Masalan: sabr haqida, Yusuf qissasi, ayollar fiqhi')}" autocomplete="off"><button class="btn btn-gold" type="submit">{K('Topish')}</button></div>
      <div class="hint">{K("Ko'p qidirilgan:")} <a href="{rel}turkum/asmaul-husna/">{K('Allohning ismlari')}</a> · <a href="{rel}turkum/qissalarning-gozali/">{K('Yusuf qissasi')}</a> · <a href="{rel}bolim/ramazon/">Ramazon</a></div>
    </form>
  </section>
  <section class="c gold s4 newbook">
    <img class="cov" src="{cover_url(nb, rel)}" alt="{esc(nb['title'])} muqovasi" width="190" height="270">
    <div>
      <div class="kick" style="color:#3A3110">{K('Yangi')} · {uzdate(newest['added'])}</div>
      <h2>{esc(nb['title'])}</h2>
      <p style="margin:0;font-size:15px;color:#3A3110">{esc(nb.get('description') or '')}{(' · ' + str(nb['pages']) + ' ' + K('bet')) if nb.get('pages') else ''}</p>
      <a class="btn btn-ink" href="{book_url(newest, rel, lang)}">{K("Kitobni ochish")}</a>
    </div>
  </section>

  <section class="c s5" id="continue" hidden>
    <div class="cont"><img src="" alt=""><div style="flex:1;min-width:0">
      <div style="font-size:13px;font-weight:700;color:#66703F">{K("O'qishni davom ettiring")}</div>
      <div class="ct sg" style="font-size:21px;font-weight:700;margin:4px 0 0"></div>
      <div class="prog"><i style="width:0"></i></div><div class="cp muted" style="font-size:13px"></div>
      <a class="btn btn-dark" href="#" style="margin-top:10px;min-height:40px;padding:9px 16px">{K("Davom ettirish")}</a>
    </div></div>
  </section>
  <section class="c olivesoft s5" id="continue-alt">
    <div class="kick" style="color:var(--olive-txt)">{K("Qaysi kitobdan boshlay?")}</div>
    <h2 class="h2" style="margin:8px 0 6px">{K("3 ta savolga javob bering — sizga mos kitobni topamiz")}</h2>
    <a class="btn btn-dark" href="{rel}tanlash/" style="margin-top:8px">{K("Boshlash")}</a>
  </section>
  {hk_html}

  <section class="c s12">
    <div class="sec-head" style="margin-bottom:14px"><h2 class="h2">{K("Mavzular bo'yicha")}</h2><span class="muted" style="font-size:14px">{K("Savolingiz qaysi mavzuda bo'lsa, o'sha yerdan boshlang")}</span></div>
    <div class="chips">{topics}</div>
  </section>

  {series_card("Qissalarning go'zali", 'olivesoft', 'var(--olive-txt)', 'var(--olive)', 'qissalarning-gozali')}
  {series_card('Asmaul husna', 'goldsoft', 'var(--gold-txt)', 'var(--gold-link)', 'asmaul-husna')}

  <section class="c s12">
    <div class="sec-head"><h2 class="h2" style="font-size:32px">{K("Barcha kitoblar")} <span style="color:#66703F">{n_books}</span></h2>
      <div class="chips" data-filter>{tabs}</div></div>
    <div class="grid">{cards}</div>
  </section>

  {'<section class="c s8"><div class="sec-head" style="margin-bottom:18px"><h2 class="h2">' + K("Yangiliklar") + '</h2><a href="' + rel + 'yangiliklar/" style="font-weight:600;font-size:14px">' + K("Hammasi") + ' →</a></div><div class="news">' + news + '</div></section>' if news else ''}
  <section class="c dark {'s4' if news else 's12'}" style="display:flex;flex-direction:column;justify-content:space-between;gap:18px">
    <div><div class="kick" style="color:#F0DB8C">{K("Kutubxonamiz ilovasi")}</div>
    <h2 class="h2" style="margin:10px 0 8px">{K("Barcha kitoblar telefoningizda")}</h2>
    <p style="margin:0">{K("Internetsiz ham o'qing. Hozircha Android uchun.")}</p></div>
    <a class="btn btn-gold" href="{rel}ilova/" style="align-self:flex-start">{K("Ilovani yuklab olish")}</a>
  </section>

  <section class="c s12">
    <h2 class="h2" style="margin-bottom:12px">{K("Ko'p beriladigan savollar")}</h2>
    {faq_block(FAQ, K)}
  </section>
  {('<section class="c ink s12" style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:20px"><div><h2 class="h2">' + K("Yangi kitoblardan xabardor bo'ling") + '</h2><p style="margin:6px 0 0">' + K("Har bir yangi nashr haqida birinchi bo'lib biling.") + '</p></div><div style="display:flex;flex-wrap:wrap;gap:10px">' + social_links() + '</div></section>') if social_links() else ''}
</div>'''
    ld = [ORG,
          {'@context': 'https://schema.org', '@type': 'WebSite', 'name': 'Zaytun nashriyoti', 'url': SITE + '/', 'inLanguage': ['uz', 'uz-Cyrl'],
           'publisher': {'@id': SITE + '/#org'},
           'potentialAction': {'@type': 'SearchAction', 'target': SITE + '/qidiruv/?q={q}', 'query-input': 'required name=q'}},
          {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
              {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in FAQ]}]
    ld[0] = dict(ORG, **{'@context': 'https://schema.org'})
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
    path = book_url(p, '', lang)
    rel = '../' * path.strip('/').count('/') + '../'
    lat_path, cyr_path = book_url(p, '', 'lotin'), book_url(p, '', 'kirill')
    cat = cat_label(p['cat'])
    fname = nice_name(p['L']['title']) + ('-kirill' if lang == 'kirill' else '-lotin') + '.pdf'
    open_data = esc(json.dumps({'href': '/' + path, 'title': b['title'], 'cover': '/covers/' + b['id'] + '.jpg', 'pages': b.get('pages')}, ensure_ascii=False))
    reader = f'{rel}oqish/?id={b["id"]}&s={p["slug"]}{"&k=1" if lang == "kirill" else ""}'
    ser = p.get('series')
    tags = f'<span class="tag">{esc(K(cat))}</span>'
    if ser:
        tags += f'<span class="tag">{esc(K(f"Turkumning {ser[1]}-kitobi" if "Qissa" in ser[0] else f"Turkumning {ser[1]}-jildi"))}</span>'
    if p is PAIRS[0] or (TODAY - datetime.date.fromisoformat(p['added'][:10])).days < 21:
        tags += f'<span class="tag g">{K("Yangi")}</span>'
    author = b.get('author') or 'Abu Yahyo'
    desc = b.get('description') or ''
    pages = b.get('pages')
    stats = [('Hajmi', f'{pages} bet' if pages else '—'), ('Nashriyot', 'Zaytun'), ('Yozuv', 'Lotin' if lang == 'lotin' else 'Кирилл'), ('PDF', fmt_mb(b.get('size')))]
    stats_html = ''.join(f'<section class="c s3 stat"><div class="l">{K(l)}</div><div class="v">{esc(v if l in ("Yozuv",) else K(v))}</div></section>' for l, v in stats)
    # turkum
    ser_html = ''
    if ser:
        items = SERIES[ser[0]]
        cells = ''
        for n, sp in items:
            sb = sp['L'] if lang == 'lotin' else (sp['K'] or sp['L'])
            cur = ' style="background:var(--gold-soft)"' if sp is p else ''
            cells += f'<a class="bk" href="{book_url(sp, rel, lang)}"{cur}><img src="{cover_url(sb, rel)}" alt="{esc(sb["title"])}" loading="lazy"><div class="t">{n}-{K("kitob" if "Qissa" in ser[0] else "jild")}</div><div class="m">{esc(sb.get("description") or "")}</div></a>'
        plan = SERIES_PLAN.get(ser[0])
        ser_html = f'''<section class="c s12"><div class="sec-head"><h2 class="h2">{esc(K(ser[0]))} {K("turkumi")}</h2><span class="muted" style="font-size:14px">{K(f"{plan} tadan {len(items)} tasi chiqdi" if plan else f"{len(items)} ta kitob")}</span></div><div class="grid">{cells}</div></section>'''
    # o'xshash kitoblar
    sim = [q for q in PAIRS if q['cat'] == p['cat'] and q is not p and (not ser or q.get('series', (None,))[0] != ser[0])][:6]
    if len(sim) < 3:
        sim += [q for q in PAIRS if q is not p and q not in sim and q.get('series', (None,))[0] != (ser[0] if ser else '')][:6 - len(sim)]
    sim_html = f'<section class="c s12"><h2 class="h2" style="margin-bottom:18px">{K("Sizga yoqishi mumkin")}</h2><div class="grid">{"".join(book_card(q, rel, lang) for q in sim)}</div></section>'
    exc = b.get('excerpt') or ''
    toc = b.get('toc') or []
    about = K(f"«{p['L']['title']}» — {author} qalamiga mansub kitob. Zaytun nashriyoti tomonidan chop etilgan.") if lang == 'lotin' else f"«{b['title']}» — {author} қаламига мансуб китоб. Зайтун нашриёти томонидан чоп этилган."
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
        faq.append((K('Turkumning boshqa kitoblari bormi?'), K(f"Ha, {ser[0]} turkumining {len(SERIES[ser[0]])} ta kitobi kutubxonada bor. Ular sahifaning pastrog'ida.")))
    body = f'''
<nav class="crumbs" aria-label="Yo'l"><a href="{rel}{'kirill/' if lang == 'kirill' else ''}">{K("Bosh sahifa")}</a> / <a href="{rel}bolim/{CAT_SLUG[p['cat']]}/">{esc(K(cat))}</a>{(' / <a href="' + rel + 'turkum/' + slugify(ser[0]) + '/">' + esc(K(ser[0])) + '</a>') if ser else ''} / <span style="color:var(--ink);font-weight:600">{esc(b['title'])}</span></nav>
<div class="bento">
  <section class="c dark s12 bhero">
    <img class="cov" src="{cover_url(b, rel)}" alt="{esc(b['title'])} muqovasi" width="270" height="383">
    <div style="flex:1 1 460px;min-width:0">
      <div class="tags">{tags}</div>
      <h1>{esc(b['title'])}</h1>
      <p style="font-size:18px;margin:0 0 22px">{esc(desc)}{' · ' if desc else ''}{K('Muallif')}: <span style="color:#F0DB8C;font-weight:600">{esc(author)}</span></p>
      {('<div class="seg2" role="group" aria-label="Yozuv"><a href="' + rel + lat_path + '"' + (' aria-current="true"' if lang == 'lotin' else '') + '>Lotin yozuvi</a><a href="' + rel + cyr_path + '"' + (' aria-current="true"' if lang == 'kirill' else '') + '>Кирилл ёзуви</a></div>') if other else ''}
      <div class="acts">
        <a class="btn btn-gold" href="{reader}" data-open="{open_data}">{ICON['read']}{K("Onlayn o'qish")}</a>
        <a class="btn btn-line" href="{pdf_url(b, rel, True, fname)}" data-open="{open_data}" download="{esc(fname)}">{ICON['dl']}{K('PDF yuklab olish')} · {fmt_mb(b.get('size'))}</a>
        <button class="icon-btn" type="button" data-save="{b['id']}" aria-label="{K('Saqlash')}" aria-pressed="false">{ICON['save']}</button>
        <button class="icon-btn" type="button" data-share="{SITE}/{path}" data-done="{K('Havola nusxalandi')}" aria-label="{K('Ulashish')}">{ICON['share']}</button>
      </div>
    </div>
  </section>
  {stats_html}
  <section class="c {'s7' if toc else 's12'}">
    <h2 class="h2" style="margin-bottom:6px">{K("Kitob haqida")}</h2>
    <p class="muted" style="margin:0 0 {14 if toc else 0}px;font-size:16px">{esc(about)}</p>
    {('<h3 class="sg" style="font-size:19px;margin:18px 0 6px">' + K("Mundarija") + '</h3>' + toc_html(toc, K)) if toc else ''}
  </section>
  {('<section class="c goldsoft s5" style="align-self:start"><div class="kick" style="color:var(--gold-txt);margin-bottom:12px">' + K("Kitobdan parcha") + '</div><p class="excerpt">' + esc(exc) + '</p><a href="' + reader + '" data-open="' + open_data + '" style="display:inline-block;margin-top:16px;font-weight:700;color:var(--gold-link)">' + K("Davomini o‘qish") + ' →</a></section>') if exc and toc else ''}
  {('<section class="c goldsoft s12"><div class="kick" style="color:var(--gold-txt);margin-bottom:12px">' + K("Kitobdan parcha") + '</div><p class="excerpt">' + esc(exc) + '</p></section>') if exc and not toc else ''}
  {ser_html}
  <section class="c s12"><h2 class="h2" style="margin-bottom:8px">{K("Savol-javob")}</h2><div class="faq">{''.join(f'<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in faq)}</div></section>
  {sim_html}
</div>'''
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
    title = f"{b['title']} — {author}" + (' | PDF' if lang == 'lotin' else ' | PDF')
    d = (desc + '. ' if desc else '') + about
    d = d[:300]
    write(path, page(path, title, d, body, lang=lang, active='kitoblar', alt=(lat_path, cyr_path) if other else None,
                     jsonld=[ld_book, ld_bc, ld_faq], image=SITE + '/covers/' + b['id'] + '.jpg'))
    reg(path, p['added'][:10], '0.9')

for p in PAIRS:
    book_page(p, 'lotin')
    book_page(p, 'kirill')

# ===================== KITOBLAR RO'YXATI =====================
def list_page(path, title, h1, intro, pairs, *, lang='lotin', active='kitoblar', filt=True, extra='', ld=None, alt=None):
    rel = '../' * (path.strip('/').count('/') + 1)
    K = (lambda s: kir(s)) if lang == 'kirill' else (lambda s: s)
    tabs = ''
    if filt:
        tabs = f'<div class="chips" data-filter><a class="chip" href="#" data-cat="*" aria-current="true">{K("Hammasi")}</a>' + ''.join(
            f'<a class="chip" href="{rel}bolim/{CAT_SLUG[c]}/" data-cat="{CAT_SLUG[c]}">{esc(K(cat_label(c)))}</a>' for c in CATS) + '</div>'
    cards = ''.join(book_card(p, rel, lang) for p in pairs)
    body = f'''<div class="bento">
  <section class="c dark s12" style="padding:40px"><h1 class="h-big" style="margin:0 0 10px;font-size:clamp(32px,4vw,52px)">{esc(h1)}</h1><p class="lead">{esc(intro)}</p></section>
  {extra}
  <section class="c s12">{('<div class="sec-head">' + tabs + '</div>') if tabs else ''}<div class="grid">{cards}</div></section>
</div>'''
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

# bo'limlar
bl = ''
for c in CATS:
    ps = [p for p in PAIRS if p['cat'] == c]
    lab = cat_label(c)
    list_page(f'bolim/{CAT_SLUG[c]}/', f'{lab} — kitoblar', lab, f"{lab} bo'limidagi {len(ps)} ta kitob. Bepul o'qing va PDF yuklab oling.", ps, active='mavzu', filt=False)
    bl += f'<a class="chip" href="../bolim/{CAT_SLUG[c]}/">{esc(lab)} <b>{len(ps)}</b></a>'
topics_html = ''.join(f'<a class="chip" href="../{t[1]}">{esc(t[0])}</a>' for t in TOPICS)
write('bolimlar/', page('bolimlar/', "Bo'limlar va mavzular", "Zaytun nashriyoti kitoblari bo'limlar va mavzular bo'yicha.", f'''<div class="bento">
<section class="c dark s12" style="padding:40px"><h1 class="h-big" style="margin:0 0 10px;font-size:clamp(32px,4vw,52px)">Bo'limlar va mavzular</h1><p class="lead">Kitoblarni mavzu bo'yicha toping.</p></section>
<section class="c s12"><h2 class="h2" style="margin-bottom:14px">Bo'limlar</h2><div class="chips">{bl}</div></section>
<section class="c s12"><h2 class="h2" style="margin-bottom:14px">Mavzular</h2><div class="chips">{topics_html}</div></section></div>''', active='mavzu'))
reg('bolimlar/', prio='0.7')

# turkumlar
tl = ''
for name, items in SERIES.items():
    ps = [p for _, p in items]
    plan = SERIES_PLAN.get(name)
    intro = (SERIES_DESC.get(name, '') + '. ' if SERIES_DESC.get(name) else '') + (f"Rejadagi {plan} kitobdan {len(ps)} tasi chiqdi." if plan else f"Turkumda {len(ps)} ta kitob.")
    ld = [{'@context': 'https://schema.org', '@type': 'BookSeries', 'name': name, 'url': SITE + f'/turkum/{slugify(name)}/', 'author': AUTHOR,
           'publisher': {'@type': 'Organization', 'name': 'Zaytun nashriyoti'}, 'hasPart': [{'@type': 'Book', 'name': p['L']['title'], 'url': SITE + '/' + book_url(p, '')} for p in ps]}]
    list_page(f'turkum/{slugify(name)}/', f'{name} — barcha kitoblari', name, intro, ps, active='turkum', filt=False, ld=ld, alt=(f'turkum/{slugify(name)}/', f'kirill/turkum/{slugify(name)}/'))
    list_page(f'kirill/turkum/{slugify(name)}/', kir(f'{name} — barcha kitoblari'), (ps[0]['K'] or ps[0]['L'])['title'].split(' (')[0], kir(intro), ps, lang='kirill', active='turkum', filt=False, alt=(f'turkum/{slugify(name)}/', f'kirill/turkum/{slugify(name)}/'))
    first = ps[0]['L']
    tl += f'<a class="c s4" href="../turkum/{slugify(name)}/" style="display:flex;gap:16px;align-items:center;color:var(--ink)"><img src="../covers/{first["id"]}.jpg" alt="" style="width:70px;border-radius:6px" loading="lazy"><span><b class="sg" style="font-size:19px;display:block">{esc(name)}</b><span class="muted" style="font-size:14px">{len(ps)} ta kitob{f" · {plan} tadan" if plan else ""}</span></span></a>'
write('turkumlar/', page('turkumlar/', 'Kitob turkumlari', "Zaytun nashriyotining kitob turkumlari: Qissalarning go'zali, Asmaul husna va boshqalar.", f'''<div class="bento">
<section class="c dark s12" style="padding:40px"><h1 class="h-big" style="margin:0 0 10px;font-size:clamp(32px,4vw,52px)">Kitob turkumlari</h1><p class="lead">Ko'p jildli kitoblar bir joyda.</p></section>{tl}</div>''', active='turkum'))
reg('turkumlar/', prio='0.7')

# ===================== HIKMATLAR =====================
n_pg = max(1, math.ceil(len(hik_json) / hk_pages))
def pager(cur):
    return '<nav class="pager" aria-label="Sahifalar">' + ''.join(f'<a href="../{i}/"{" aria-current=page" if i == cur else ""}>{i}</a>' for i in range(1, n_pg + 1)) + '</nav>'
for pg in range(1, n_pg + 1):
    chunk = HIK[(pg - 1) * hk_pages: pg * hk_pages]
    items = ''.join(f'<article class="hk" id="h{h["n"]}"><div class="n">{h["n"]}-hikmat</div><blockquote>“{esc(h["q"])}”</blockquote><div class="w">{esc(h["who"])}{(" · " + esc(h["src"])) if h["src"] else ""}</div></article>' for h in chunk)
    lo, hi = chunk[0]['n'], chunk[-1]['n']
    bid = chunk[0]['book']
    bp = next((p for p in PAIRS if p['L']['id'] == bid), None)
    body = f'''<div class="bento">
<section class="c dark s12" style="padding:40px"><h1 class="h-big" style="margin:0 0 10px;font-size:clamp(30px,4vw,48px)">Hikmatlar: {lo}–{hi}</h1>
<p class="lead">Salaf ulamolarining hikmatli so'zlari. «{esc(chunk[0]['bt'])}» kitobidan.{(' <a href="../../' + book_url(bp, '') + '" style="color:#F0DB8C">Kitobni o‘qish →</a>') if bp else ''}</p></section>
<section class="s12" style="grid-column:span 12">{pager(pg)}</section>
<section class="s12 hlist" style="grid-column:span 12">{items}</section>
<section class="s12" style="grid-column:span 12">{pager(pg)}</section></div>'''
    ld = [{'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': f'Hikmatlar {lo}–{hi}', 'isPartOf': SITE + '/hikmatlar/',
           'about': 'Salaf ulamolarining hikmatli so‘zlari'}]
    write(f'hikmatlar/{pg}/', page(f'hikmatlar/{pg}/', f'Hikmatlar {lo}–{hi} — salaflar so‘zlari', f"Salaf ulamolarining hikmatli so'zlari, {lo}–{hi}-hikmatlar. Kun hikmati kitobidan.", body, active='hikmat', jsonld=ld))
    reg(f'hikmatlar/{pg}/', prio='0.6')
h = hikmat_today()
idx = ''.join(f'<a class="chip" href="{i}/">{(i - 1) * hk_pages + 1}–{min(i * hk_pages, len(HIK))}</a>' for i in range(1, n_pg + 1))
write('hikmatlar/', page('hikmatlar/', 'Hikmatlar — salaf ulamolarining so‘zlari', f"{len(HIK)} ta hikmat: sahobalar va salaf ulamolarining so'zlari. Kun hikmati 1 va 2 kitoblaridan.", f'''<div class="bento">
<section class="c dark s12" style="padding:40px"><h1 class="h-big" style="margin:0 0 10px;font-size:clamp(32px,4vw,52px)">Hikmatlar</h1><p class="lead">{len(HIK)} ta hikmat: sahobalar va salaf ulamolarining so'zlari. «Kun hikmati» kitoblaridan.</p></section>
<section class="c goldsoft s12" id="hikmat" data-src="../hikmat.json"><div class="kick" style="color:var(--gold-txt)">Bugungi hikmat</div><blockquote class="quote" style="margin:10px 0">“{esc(h['q'])}”</blockquote><div style="font-size:14px;color:#5E4E1E"><span class="hw">{esc(h['who'])}</span> · <a class="hb" href="{h['href'][1:].replace('hikmatlar/', '')}" style="color:var(--gold-link);font-weight:600">{esc(h['bt'])}, {h['n']}-hikmat</a></div></section>
<section class="c s12"><h2 class="h2" style="margin-bottom:14px">Barcha hikmatlar</h2><div class="chips">{idx}</div></section></div>''', active='hikmat'))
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
    body = f'<nav class="crumbs"><a href="../../">Bosh sahifa</a> / <a href="../">Yangiliklar</a></nav><div class="bento"><article class="c s12 prose" style="max-width:none"><div class="muted" style="font-size:14px">{uzdate(n["date"])}</div><h1 class="h2" style="font-size:clamp(28px,3.5vw,42px);margin:6px 0 10px">{esc(n["title"])}</h1><div style="max-width:760px">{blocks}</div></article></div>'
    ld = [{'@context': 'https://schema.org', '@type': 'NewsArticle', 'headline': n['title'], 'datePublished': n['date'], 'dateModified': n.get('modified', n['date']),
           'image': [SITE + '/' + n['cover']], 'publisher': {'@type': 'Organization', 'name': 'Zaytun nashriyoti', 'logo': {'@type': 'ImageObject', 'url': SITE + '/static/logo-512.png'}}}]
    write(path, page(path, n['title'], n.get('excerpt', '')[:200], body, active='yangilik', jsonld=ld, image=SITE + '/' + n['cover']))
    reg(path, n['date'][:10], '0.5')
    cards += f'<a href="{n["id"]}/"><img src="../{esc(n["cover"])}" alt="" loading="lazy"><div class="d">{uzdate(n["date"])}</div><div class="t">{esc(n["title"])}</div></a>'
write('yangiliklar/', page('yangiliklar/', 'Yangiliklar', 'Zaytun nashriyotining yangi kitoblari va yangiliklari.', f'<div class="bento"><section class="c dark s12" style="padding:40px"><h1 class="h-big" style="margin:0 0 10px;font-size:clamp(32px,4vw,52px)">Yangiliklar</h1><p class="lead">Yangi kitoblar va nashriyot yangiliklari.</p></section><section class="c s12"><div class="news">{cards}</div></section></div>', active='yangilik'))
reg('yangiliklar/', prio='0.6')

# ===================== ILOVA =====================
app = D.get('app', {})
apk = 'https://github.com/kutubxonamiz/kutubxonamiz-kitoblar/releases/latest/download/Kutubxonamiz.apk' if PREVIEW else '../yuklab/ilova'
write('ilova/', page('ilova/', 'Kutubxonamiz ilovasi — Android', "Kutubxonamiz: Zaytun nashriyotining barcha kitoblari bitta ilovada. Internetsiz o'qish, lotin va kirill yozuvi. Android uchun bepul.", f'''<div class="bento">
<section class="c dark s8" style="padding:44px"><span class="pill">Android · bepul</span><h1 class="h-big">Kutubxonamiz ilovasi</h1><p class="lead">Barcha kitoblar bitta ilovada. Internetsiz o'qing, xatcho'p qo'ying, yangi kitoblar ilovaga o'zi qo'shiladi.</p>
<div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:26px"><a class="btn btn-gold" href="{apk}" download>{ICON['dl']}Ilovani yuklab olish</a></div>
<p style="margin:14px 0 0;font-size:14px">Versiya {esc(app.get('versionName', ''))}</p></section>
<section class="c goldsoft s4"><h2 class="h2" style="margin-bottom:10px">Qanday o'rnatiladi</h2><ol style="margin:0;padding-left:20px;line-height:1.7"><li>«Ilovani yuklab olish» tugmasini bosing.</li><li>Yuklangan faylni oching.</li><li>Telefon ruxsat so'rasa, «Ruxsat berish»ni tanlang.</li><li>O'rnatish tugagach, ilovani oching.</li></ol><p class="muted" style="font-size:14px;margin:12px 0 0">Ilova Google Play'da bo'lmagani uchun telefon ogohlantirishi mumkin. Ilova xavfsiz, so'rovlarni tasdiqlab o'rnatavering.</p></section>
</div>''', active='ilova', jsonld=[{'@context': 'https://schema.org', '@type': 'MobileApplication', 'name': 'Kutubxonamiz', 'operatingSystem': 'Android',
                                     'applicationCategory': 'BookApplication', 'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'USD'}, 'publisher': {'@id': SITE + '/#org'}}]))
reg('ilova/', prio='0.7')

# ===================== BIZ HAQIMIZDA =====================
write('biz-haqimizda/', page('biz-haqimizda/', 'Biz haqimizda', "Zaytun nashriyoti — islomiy kitoblarni bepul tarqatadigan nashriyot.", f'''<div class="bento">
<section class="c dark s12" style="padding:44px"><h1 class="h-big" style="margin:0 0 10px">Zaytun nashriyoti</h1><p class="lead">Islomiy kitoblarni o'zbek tilida, lotin va kirill yozuvida chop etamiz va bepul tarqatamiz.</p></section>
<section class="c s7 prose"><h2 class="h2">Biz kimmiz</h2><p>Zaytun nashriyoti kitoblarining aksariyati Abu Yahyo qalamiga mansub: «Qissalarning go'zali» (Yusuf surasi tafsiri), «Asmaul husna», «Kun hikmati», «Iblisning nayranglari» va boshqalar. Hozirgacha {len(PAIRS)} ta kitob chop etildi.</p><p>Kitoblarimiz sotilmaydi. Barchasi shu saytda, Kutubxonamiz ilovasida va Telegram kanalimizda bepul.</p></section>
<section class="c goldsoft s5"><h2 class="h2" style="margin-bottom:12px">Biz bilan bog'lanish</h2><div style="display:flex;flex-wrap:wrap;gap:10px">{social_links('btn btn-soft') or '<p class="muted" style="margin:0">Ijtimoiy tarmoq havolalari tez orada qo‘shiladi.</p>'}</div></section>
<section class="c s12"><h2 class="h2" style="margin-bottom:12px">Ko'p beriladigan savollar</h2>{faq_block(FAQ)}</section>
</div>''', jsonld=[dict(ORG, **{'@context': 'https://schema.org'})]))
reg('biz-haqimizda/', prio='0.5')

# ===================== QIDIRUV, SAQLANGAN, TANLASH =====================
write('qidiruv/', page('qidiruv/', 'Qidiruv', 'Zaytun nashriyoti kitoblari bo‘yicha qidiruv.', f'''<div class="bento"><section class="c dark s12" style="padding:40px">
<h1 class="h2" style="font-size:36px;margin-bottom:14px">Kitob yoki mavzu qidiring</h1>
<form id="sform" class="search" role="search" data-src="../search.json" data-found="Topildi" data-none="Hech narsa topilmadi. Boshqa so‘z bilan urinib ko‘ring."><label for="qs" class="vh">Qidirish</label><input id="qs" name="q" placeholder="Masalan: Asmaul husna, Yusuf, ramazon" autocomplete="off"><button class="btn btn-gold" type="submit">{ICON['search']}<span>Topish</span></button></form></section>
<section class="c s12" id="sres" aria-live="polite"></section></div>''', active='search', robots='noindex, follow'))
write('saqlangan/', page('saqlangan/', 'Saqlangan kitoblar', 'Saqlagan kitoblaringiz.', '''<div class="bento"><section class="c dark s12" style="padding:40px"><h1 class="h2" style="font-size:36px">Saqlangan kitoblar</h1><p class="lead" style="margin-top:8px">Kitob sahifasidagi saqlash belgisini bossangiz, kitob shu yerda chiqadi. Ro'yxatdan o'tish shart emas: ro'yxat shu qurilmada saqlanadi.</p></section>
<section class="c s12"><p id="saved-empty" class="muted" style="margin:0">Hozircha saqlangan kitob yo'q.</p><div class="grid" id="saved" data-src="../search.json"></div></section></div>''', active='saved', robots='noindex, follow'))

TOPIC_OF = {'Tafsir': 'tafsir', 'Asma ul husna': 'aqida', 'Ayol va qizlar uchun': 'ayol', 'Hikmatlar': 'hikmat', 'Odob': 'odob', 'Iblis': 'aqida',
            'Ramazon': 'ibodat', 'Tushlar': 'umumiy', 'Tolibi ilmlar uchun': 'ilm', 'Siyosat': 'siyrat', 'Umumiy': 'umumiy'}
qd = [{'u': '/' + book_url(p, ''), 'c': '/covers/' + p['L']['id'] + '.jpg', 't': p['L']['title'], 'pages': p['L'].get('pages'),
       'topic': TOPIC_OF.get(p['cat'], 'umumiy')} for p in sorted(PAIRS, key=lambda p: (p.get('series', ('', 0))[1] or 0))]
def opts(name, items):
    return ''.join(f'<label class="opt"><input type="radio" name="{name}" value="{v}"{" checked" if i == 0 else ""}><span>{t}</span></label>' for i, (v, t) in enumerate(items))
write('tanlash/', page('tanlash/', 'Qaysi kitobdan boshlay?', '3 ta savolga javob bering — sizga mos kitobni tavsiya qilamiz.', f'''<div class="bento">
<section class="c dark s12" style="padding:40px"><h1 class="h-big" style="margin:0 0 10px;font-size:clamp(30px,4vw,48px)">Qaysi kitobdan boshlay?</h1><p class="lead">3 ta savolga javob bering, sizga mos kitoblarni tavsiya qilamiz.</p></section>
<section class="c s12"><form id="quiz" class="quiz">
<fieldset><legend>1. Kim o'qiydi?</legend>{opts('who', [('any', 'Men o‘zim'), ('ayol', 'Ayol yoki qiz'), ('yosh', 'Yoshlar')])}</fieldset>
<fieldset><legend>2. Qaysi mavzu qiziq?</legend>{opts('topic', [('any', 'Farqi yo‘q'), ('tafsir', 'Qur’on tafsiri'), ('aqida', 'Alloh va aqida'), ('hikmat', 'Hikmatlar'), ('odob', 'Odob-axloq'), ('ayol', 'Ayollar uchun'), ('ibodat', 'Ibodat, Ramazon'), ('siyrat', 'Siyrat'), ('ilm', 'Ilm talabi')])}</fieldset>
<fieldset><legend>3. Qancha vaqtingiz bor?</legend>{opts('len', [('any', 'Katta kitob ham bo‘laveradi'), ('short', 'Qisqaroq kitob (250 betgacha)')])}</fieldset>
<button class="btn btn-dark" type="submit">Tavsiyani ko'rish</button></form>
<script type="application/json" id="quiz-data">{json.dumps(qd, ensure_ascii=False).replace('</', '<\\/')}</script></section>
<section class="c s12" id="quiz-res" aria-live="polite"><p class="muted" style="margin:0">Javoblarni tanlab, «Tavsiyani ko'rish»ni bosing.</p></section></div>'''))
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
write('404.html', page('404/', 'Sahifa topilmadi', 'Sahifa topilmadi.', '<div class="bento"><section class="c dark s12" style="padding:44px"><h1 class="h-big">Sahifa topilmadi</h1><p class="lead">Bu manzilda sahifa yo‘q. Bosh sahifaga qayting yoki qidiruvdan foydalaning.</p><div style="display:flex;gap:10px;margin-top:20px;flex-wrap:wrap"><a class="btn btn-gold" href="/">Bosh sahifa</a><a class="btn btn-line" href="/qidiruv/">Qidiruv</a></div></section></div>', robots='noindex'))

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

with open(os.path.join(OUT, '_headers'), 'w') as f:
    f.write('/static/*\n  Cache-Control: public, max-age=604800\n/covers/*\n  Cache-Control: public, max-age=604800\n/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n')

if not PREVIEW:
    shutil.copytree(os.path.join(os.path.dirname(__file__), 'functions'), os.path.join(OUT, 'functions'), dirs_exist_ok=True)
else:
    os.remove(os.path.join(OUT, '_headers'))
print('sahifalar:', len(SITEMAP), 'kitob juftlari:', len(PAIRS), 'turkumlar:', list(SERIES.keys()))
