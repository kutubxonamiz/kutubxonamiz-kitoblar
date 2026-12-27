#!/usr/bin/env python3
"""Kitoblar PDF matnidan sayt uchun ma'lumot yig'adi: bet soni, mundarija, kirish parchasi, hikmatlar."""
import json, re, subprocess, sys, os

CAT = sys.argv[1]          # catalog.json
PDF = sys.argv[2]          # PDF va .txt papkasi
OUT = sys.argv[3]          # chiqish: data.json
CACHE = sys.argv[4] if len(sys.argv) > 4 else ''   # oldingi data.json (ixtiyoriy)
EXTRACT_VERSION = 2
GHR = 'https://github.com/kutubxonamiz/kutubxonamiz-kitoblar/releases/download/kitoblar'

def ensure_text(pid):
    """PDF va matnini tayyorlab qo'yadi (kerak bo'lsa yuklab oladi)."""
    os.makedirs(PDF, exist_ok=True)
    pdf = f'{PDF}/{pid}.pdf'
    if not os.path.exists(pdf):
        subprocess.run(['curl', '-sfL', '--retry', '3', '-o', pdf, f'{GHR}/{pid}.pdf'], check=False)
    if os.path.exists(pdf):
        if not os.path.exists(f'{PDF}/{pid}.txt'):
            subprocess.run(['pdftotext', '-layout', pdf, f'{PDF}/{pid}.txt'], capture_output=True)
        if not os.path.exists(f'{PDF}/{pid}.raw.txt'):
            subprocess.run(['pdftotext', pdf, f'{PDF}/{pid}.raw.txt'], capture_output=True)

AR = re.compile(r'[\u0600-\u06FF\uFB50-\uFDFF\uFE70-\uFEFF\u0750-\u077F]')
LEAD = re.compile(r'\s*[.\u2026·_ ]{3,}\s*(\d{1,4})\s*$')
TRAIL_NUM = re.compile(r'^(.*?\S)\s{2,}(\d{1,4})\s*$')

def pages(pid):
    try:
        out = subprocess.run(['pdfinfo', f'{PDF}/{pid}.pdf'], capture_output=True, text=True).stdout
        m = re.search(r'^Pages:\s+(\d+)', out, re.M)
        return int(m.group(1)) if m else None
    except Exception:
        return None

def norm(s):
    s = s.replace('\u00ad', '').replace('‘', "'").replace('’', "'").replace('ʻ', "'").replace('ʼ', "'").replace('`', "'")
    return re.sub(r'\s+', ' ', s).strip()

MUND = re.compile(r'^\s*(MUNDARIJA|Mundarija|МУНДАРИЖА|Мундарижа)\s*$')
STOP = re.compile(r'(chop\s+etilgan|чоп\s+этилган|nashriyoti\s*[»"”]?\s*da|нашриёти)', re.I)

def toc(pid):
    p = f'{PDF}/{pid}.txt'
    if not os.path.exists(p):
        return []
    L = open(p, encoding='utf-8', errors='ignore').read().split('\n')
    idx = [i for i, l in enumerate(L) if MUND.match(l)]
    if not idx:
        return []
    start = idx[0]
    if start < len(L) * 0.5 and len(idx) == 1:
        pass
    items, buf = [], ''
    for raw in L[start + 1:start + 600]:
        if MUND.match(raw):
            continue
        if STOP.search(raw):
            break
        if AR.search(raw):
            raw = AR.sub('', raw)
        s = raw.rstrip()
        if not s.strip():
            continue
        if re.fullmatch(r'\s*\d{1,4}\s*', s):   # sahifa raqami (kolontitul)
            continue
        m = LEAD.search(s) or TRAIL_NUM.match(s)
        if m:
            if LEAD.search(s):
                text = LEAD.sub('', s)
                page = int(LEAD.search(s).group(1))
            else:
                text, page = m.group(1), int(m.group(2))
            text = norm((buf + ' ' + text).replace('–', '').strip(' -–'))
            buf = ''
            text = re.sub(r'^[-–•]\s*', '', text)
            if text and len(text) > 1:
                items.append({'t': text, 'p': page})
        else:
            t = norm(s)
            if t.isupper() and len(t) < 60 and not buf:
                items.append({'t': t.title() if len(t) > 3 else t, 'h': 1})
            else:
                buf = (buf + ' ' + t).strip()
                if len(buf) > 220:
                    buf = ''
    # tozalash: bir xil qatorlarni olib tashlash, chegaralash
    seen, out = set(), []
    for it in items:
        k = (it['t'], it.get('p'))
        if k in seen:
            continue
        seen.add(k)
        out.append(it)
    while out and out[-1].get('h'):
        out.pop()
    return out[:160]

HEAD = re.compile(r"^\s*(Muqaddima|Kirish|So'z boshi|Debocha|Mukaddima|Сўз боши|Муқаддима|Кириш|Дебоча)\s*$", re.I)

_HDR = {}
def headers(pid):
    if pid in _HDR:
        return _HDR[pid]
    p = f'{PDF}/{pid}.raw.txt'
    cnt = {}
    if os.path.exists(p):
        for l in open(p, encoding='utf-8', errors='ignore').read().replace('\f', '\n').split('\n'):
            l = norm(l)
            if 2 < len(l) < 70:
                cnt[l] = cnt.get(l, 0) + 1
    _HDR[pid] = {k for k, v in cnt.items() if v >= 5}
    return _HDR[pid]

def excerpt(pid):
    p = f'{PDF}/{pid}.raw.txt'
    if not os.path.exists(p):
        return ''
    txt = open(p, encoding='utf-8', errors='ignore').read()
    pages_ = txt.split('\f')
    body = pages_[2:40]
    lines = '\n'.join(body).split('\n')
    lines = [norm(l) for l in lines]
    start = None
    for i, l in enumerate(lines):
        if HEAD.match(l) and i + 3 < len(lines):
            # mundarija ichidagi emas: keyingi qatorlar uzun matn bo'lishi kerak
            nxt = ' '.join(lines[i + 1:i + 6])
            if len(nxt) > 150 and not re.search(r'\.{4,}', nxt):
                start = i + 1
                break
    if start is None:
        # birinchi uzun prozali joyni topish
        for i in range(len(lines)):
            chunk = ' '.join(lines[i:i + 6])
            if len(chunk) > 400 and not re.search(r'\.{4,}|ISBN|УДК|UO‘K|KBK', chunk):
                start = i
                break
    if start is None:
        return ''
    out = []
    hd = headers(pid)
    for l in lines[start:start + 80]:
        if not l or AR.search(l) or re.fullmatch(r'\d{1,4}', l) or l in hd or re.fullmatch(r'\d{1,4}\s+.{0,60}', l) and l.split(' ', 1)[1] in hd:
            continue
        out.append(l)
        if sum(len(x) for x in out) > 1500:
            break
    s = ' '.join(out)
    s = re.sub(r'(\w)- (\w)', r'\1\2', s)
    s = re.sub(r'\s+', ' ', s).strip()
    if len(s) > 620:
        cut = s[:620]
        k = max(cut.rfind('. '), cut.rfind('! '), cut.rfind('? '), cut.rfind('». '), cut.rfind('.» '))
        s = cut[:k + 1] if k > 300 else cut + '…'
    return s

HIK = re.compile(r'^\s*(\d{1,4})-hikmat\s*$')

def hikmatlar(pid, offset=0):
    p = f'{PDF}/{pid}.raw.txt'
    if not os.path.exists(p):
        return []
    L = [l.strip() for l in open(p, encoding='utf-8', errors='ignore').read().replace('\f', '\n').split('\n')]
    res, cur = [], None
    for l in L:
        m = HIK.match(l)
        if m:
            if cur:
                res.append(cur)
            cur = {'n': int(m.group(1)), 'lines': []}
            continue
        if cur is not None:
            if not l or re.fullmatch(r'\d{1,4}', l):
                continue
            cur['lines'].append(l)
    if cur:
        res.append(cur)
    out = []
    for h in res:
        ls = h['lines'][:14]
        txt = ' '.join(ls)
        txt = norm(re.sub(r'(\w)- (\w)', r'\1\2', txt))
        src = ''
        m = re.search(r'\(([^()]{2,60})\)\s*$', txt)
        if m:
            src = m.group(1).strip()
            txt = txt[:m.start()].strip()
        who = ''
        m = re.match(r'^(.{3,80}?(?:aytadilar|aytganlar|dedilar|deydilar|aytdilar|aytgan|degan|aytadi|dedi|deydi)\s*:)\s*(.*)$', txt)
        if m:
            who = m.group(1).rstrip(':').strip()
            txt = m.group(2).strip()
        txt = txt.strip(' "“”«»')
        if 15 < len(txt) < 700 and not AR.search(txt):
            out.append({'n': h['n'], 'who': who, 'q': txt, 'src': src})
    return out

def para_fallback(pid):
    p = f'{PDF}/{pid}.raw.txt'
    if not os.path.exists(p):
        return ''
    pg = open(p, encoding='utf-8', errors='ignore').read().split('\f')[1:80]
    for page in pg:
        hd = headers(pid)
        for par in re.split(r'\n\s*\n', page):
            par = '\n'.join(x for x in par.split('\n') if norm(x) not in hd and not re.fullmatch(r'\s*\d{1,4}\s*', x))
            t = norm(re.sub(r'(\w)-\n(\w)', r'\1\2', par))
            if len(t) > 260 and not AR.search(t) and not re.search(r'\.{4,}|ISBN|УДК|UO.K|KBK|ББК|©', t):
                if len(t) > 620:
                    cut = t[:620]; k = max(cut.rfind('. '), cut.rfind('! '), cut.rfind('? '), cut.rfind('». '), cut.rfind('.» '))
                    t = cut[:k + 1] if k > 300 else cut + '…'
                return t
    return ''

def clean_toc(items, desc):
    out = []
    for it in items:
        t = it['t'].replace('\u202b', '').replace('\u202c', '').replace('\u200f', '').replace('\u200e', '')
        t = re.sub(r'\b((?:[A-ZА-ЯЎҚҒҲЁ] ){2,}[A-ZА-ЯЎҚҒҲЁ])\b', lambda m: m.group(1).replace(' ', ''), t)
        t = re.sub(r'\s+', ' ', t).strip()
        it = dict(it, t=t)
        out.append(it)
    m = re.search(r'(\d+)\s*[–-]\s*(\d+)\s*-(?:oyat|оят)', desc or '')
    if m:
        lo, hi = int(m.group(1)), int(m.group(2))
        res = []
        for i, it in enumerate(out):
            mo = re.match(r'^(\d+)-(?:oyat|оят)$', it['t'])
            md = re.match(r'^(\d+)-(?:dars|дарс)$', it['t'])
            if mo:
                if lo <= int(mo.group(1)) <= hi:
                    res.append(it)
            elif md:
                nxt = next((x for x in out[i + 1:] if re.match(r'^\d+-(?:oyat|оят)$', x['t'])), None)
                if nxt and lo <= int(re.match(r'^(\d+)', nxt['t']).group(1)) <= hi:
                    res.append(it)
            else:
                res.append(it)
        out = res
    return out

def lessons(pid):
    p = f'{PDF}/{pid}.raw.txt'
    if not os.path.exists(p):
        return []
    pg = open(p, encoding='utf-8', errors='ignore').read().split('\f')
    res, seen = [], set()
    for i, page in enumerate(pg):
        m = re.search(r'^\s*(\d{1,3})-(?:dars|дарс)\s*$', page, re.M)
        if not m or m.group(1) in seen:
            continue
        flat = norm(re.sub(r'(\w)-\n(\w)', r'\1\2', page[m.end():]))
        ms = re.search(r"(Ushbu darsda|Ушбу дарсда)\s+(.{20,400}?)\s+(haqida so'z boradi|ҳақида сўз боради)", flat)
        if not ms:
            continue
        seen.add(m.group(1))
        summ = ms.group(2).strip().rstrip(',')
        summ = summ[0].upper() + summ[1:]
        res.append({'t': f"{m.group(1)}-{'dars' if 'darsda' in ms.group(1) else 'дарс'}: {summ}", 'p': i + 1})
    return res

def main():
    cat = json.load(open(CAT))
    books = cat['books']
    old = {}
    old_hik = []
    if CACHE and os.path.exists(CACHE):
        try:
            oj = json.load(open(CACHE))
            if oj.get('v') == EXTRACT_VERSION:
                old = {x['id']: x for x in oj.get('books', [])}
                old_hik = oj.get('hikmatlar', [])
        except Exception:
            old = {}
    data = []
    new_ids = set()
    for b in books:
        pid = b['id']
        if pid in old and old[pid].get('md5') == b.get('md5'):
            d = dict(old[pid])
            for k in ('title', 'author', 'category', 'catOrder', 'url', 'cover', 'size', 'added', 'description', 'lang', 'group'):
                d[k] = b.get(k)
            data.append(d)
            continue
        new_ids.add(pid)
        ensure_text(pid)
        d = {k: b.get(k) for k in ('id', 'title', 'author', 'category', 'catOrder', 'url', 'cover', 'size', 'added', 'description', 'lang', 'group', 'md5')}
        d['pages'] = pages(pid)
        ls_ = lessons(pid) if re.match(r"(Qissalarning|Қиссаларнинг)", b['title']) else []
        d['toc'] = ls_ if len(ls_) >= 4 else clean_toc(toc(pid), b.get('description'))
        d['excerpt'] = excerpt(pid) or para_fallback(pid)
        d['excerpt'] = re.sub(r'\b(\w{4,})( \1\b)+', r'\1', d['excerpt'])
        data.append(d)
        print(pid, b['lang'], d['pages'], len(d['toc']), len(d['excerpt']), b['title'][:40], file=sys.stderr)
    hik = []
    kh = [b for b in books if b['lang'] == 'lotin' and b['title'].startswith('Kun hikmati')]
    if old_hik and not any(b['id'] in new_ids for b in kh):
        kh = []
        hik = old_hik
    for b in kh:
        ensure_text(b['id'])
        if True:
            hk = hikmatlar(b['id'])
            for h in hk:
                h['book'] = b['id']
                h['bt'] = b['title']
            hik += hk
    print('hikmatlar:', len(hik), file=sys.stderr)
    json.dump({'v': EXTRACT_VERSION, 'books': data, 'hikmatlar': hik, 'app': cat.get('app', {})}, open(OUT, 'w'), ensure_ascii=False)

main()
