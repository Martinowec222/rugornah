#!/usr/bin/env python3
"""Builds the site: python3 build.py   |   preview: python3 build.py --serve
You normally never edit this file. Edit site.ini, coins/ and text/ instead."""
import configparser, datetime, glob, html, os, re, shutil, sys
ROOT = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(ROOT, 'public')
# code: (html lang, name shown in the menu, Open Graph locale)
LANGS = {'en': ('en', 'English', 'en_US'), 'es': ('es', 'Español', 'es_ES'), 'pt': ('pt-BR', 'Português', 'pt_BR'),
         'tr': ('tr', 'Türkçe', 'tr_TR'), 'de': ('de', 'Deutsch', 'de_DE')}
GAS = {'solana': 'SOL', 'ethereum': 'ETH', 'base': 'ETH', 'bnb chain': 'BNB'}
PAGES = ['', 'new-launches', 'guides', 'rug-pull-checker', 'guide-spot-a-rug-pull', 'guide-buy-memecoins-solana', 'guide-best-wallets',
         'guide-best-exchanges', 'guide-technical-analysis', 'guide-my-mistakes', 'advertise', 'about', 'disclaimer', 'privacy']
GUIDES = [('guide-spot-a-rug-pull', 'guide_rug'), ('guide-buy-memecoins-solana', 'guide_buy'),
          ('guide-best-wallets', 'guide_wallets'), ('guide-best-exchanges', 'guide_exchanges'), ('guide-technical-analysis', 'guide_ta'), ('guide-my-mistakes', 'guide_mistakes')]
NO_ADS = {'advertise', 'about', 'disclaimer', 'privacy'}
notes = []
sys.stdout.reconfigure(errors='replace')   # older Windows terminals
def stop(msg): sys.exit('\nBUILD STOPPED: ' + msg + '\n')
def ini(path):
    c = configparser.ConfigParser(interpolation=None, comment_prefixes=('#',), inline_comment_prefixes=None, delimiters=('=',))
    try: c.read(path, encoding='utf-8')
    except configparser.Error as e: stop(f'{os.path.relpath(path, ROOT)} has a mistake. {e}')
    return c
esc = lambda s: html.escape(s or '', quote=True)
S = ini(os.path.join(ROOT, 'site.ini')); SITE = S['site']
BASE = 'https://' + SITE['domain'].replace('https://', '').strip('/')
_ry = open(os.path.join(ROOT, 'render.yaml'), encoding='utf-8').read()
# affiliate buttons stay hidden until their link in render.yaml is real
LIVE_GO = {k for k, d in re.findall(r'source: /go/(\S+)\s+destination: (\S+)', _ry) if 'REPLACE' not in d}
import hashlib   # changes the ?v= number when the design changes, so visitors get the new one at once
VER = hashlib.md5(b''.join(open(os.path.join(ROOT, 'static', f), 'rb').read() for f in ('styles.css', 'app.js', 'checker.js'))).hexdigest()[:8]
import json
LD = '\n<script type="application/ld+json">' + json.dumps({'@context': 'https://schema.org', '@graph': [{'@type': 'Organization', 'name': SITE['name'], 'url': 'https://' + SITE['domain'].strip('/') + '/', 'logo': 'https://' + SITE['domain'].strip('/') + '/icon-512.png'}, {'@type': 'WebSite', 'name': SITE['name'], 'url': 'https://' + SITE['domain'].strip('/') + '/'}]}) + '</script>'
NAME = SITE['name']; TT = SITE['tiktok']; TG = SITE['telegram']; CT = SITE['contact']

# ---------- text files
def load_text(code):
    path = os.path.join(ROOT, 'text', code + '.txt'); pages = {}; cur = None
    for line in open(path, encoding='utf-8').read().splitlines():
        if line.startswith('=== '): cur = line[4:].strip(); pages[cur] = []
        elif cur and line.strip(): pages[cur].append(line.strip())
    ui = dict(l.split(': ', 1) for l in pages.pop('ui'))
    return ui, pages
TEXT = {c: load_text(c) for c in LANGS}

def pdate(v, where):
    try: return datetime.date.fromisoformat(v.strip())
    except ValueError: stop(f'{where}: "{v}" is not a date. Write it like 2026-12-31.')

COINS = {}; DRAFTS = set()
for f in sorted(glob.glob(os.path.join(ROOT, 'coins', '*.ini'))):
    slug = os.path.basename(f)[:-4]
    if not re.fullmatch(r'[a-z0-9-]+', slug): stop(f'coins/{slug}.ini: use only small letters, numbers and - in the file name.')
    c = ini(f)
    if 'coin' not in c: stop(f'coins/{slug}.ini must start with [coin]')
    if c['coin'].get('draft') == 'yes': notes.append(f'coins/{slug}.ini is a draft, so it is not published'); DRAFTS.add(slug); continue
    COINS[slug] = c['coin']

SVG = {  # simple line icons for the guide cards
 'guide_rug': '<path d="M22 6L4 37h36z"/><path d="M22 18v8M22 31.500v.1"/>',
 'guide_buy': '<path d="M6 15h28l-7-7M38 29H10l7 7"/>',
 'guide_wallets': '<rect x="5" y="11" width="34" height="25" rx="6"/><path d="M39 19H29a4.500 4.500 0 0 0 0 9h10M10 11l18-6v6"/>',
 'guide_exchanges': '<path d="M9 37V22M17.500 37V11M26 37V17M34.500 37V6"/><path d="M5 37h34"/>',
 'guide_ta': '<path d="M12 6v32M32 6v28M22 14v26"/><rect x="8" y="12" width="8" height="15" rx="2"/><rect x="28" y="10" width="8" height="11" rx="2"/><rect x="18" y="21" width="8" height="12" rx="2"/>',
 'guide_mistakes': '<path d="M4 8l11 11 7-6 18 20"/><path d="M40 22v11H29"/>',
 'plane': '<path d="M40 5L4 20l11 5 4 13 7-9 9 6z"/><path d="M40 5L15 25"/>'}
def svg(k): return f'<svg viewBox="0 0 44 44" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{SVG[k]}</svg>'
def icon(c):
    """Coin logo from static/coins/<ticker>.webp (or .png, .svg). No file: a round badge with letters."""
    k = re.sub(r'[^a-z0-9]', '', c['ticker'].lower())
    for e in ('webp', 'png', 'svg'):
        if k and os.path.exists(os.path.join(ROOT, 'static', 'coins', f'{k}.{e}')): return f'<img class="ico" src="/coins/{k}.{e}" width="46" height="46" alt="">'
    return f'<span class="ico k{sum(map(ord, k)) % 4}" aria-hidden="true">{esc(c["ticker"].strip("$")[:2].upper())}</span>'

def filled(prefix): return [x for x in S.sections() if x.startswith(prefix) and S[x].get('name', '').strip()]

class L:
    """Everything needed to write pages in one language."""
    def __init__(s, code):
        s.c = code; s.ui, s.pages = TEXT[code]; s.pre = '' if code == 'en' else '/' + code
        s.vars = {'name': NAME, 'updated': s.date(pdate(S['lists']['updated'], 'site.ini, [lists] updated')),
                  'legal_date': s.date(pdate(SITE['legal_date'], 'site.ini, legal_date')), 'owner': SITE['owner'],
                  'keep_months': SITE['keep_months'], 'tiktok_views': format(int(S['advertise']['tiktok_views']), ',').replace(',', ',' if code == 'en' else '.')}
    def t(s, k):
        if k not in s.ui: stop(f'text/{s.c}.txt is missing the line "{k}:"')
        return s.ui[k]
    def url(s, slug): return s.pre + '/' + slug if slug else (s.pre + '/')
    def date(s, d, short=False):
        m = s.t('months').split('|')[d.month - 1]
        return s.t('date_short' if short else 'date').format(d=d.day, m=m, y=d.year)
    def field(s, sec, k, where):
        """A translated field such as take.es; falls back to English."""
        if s.c != 'en':
            v = sec.get(f'{k}.{s.c}', '')
            if v: return esc(v)
            if sec.get(k): notes.append(f'{where}: no {k}.{s.c}, so the English text is shown'); return f'<span lang="en">{esc(sec[k])}</span>'
        return esc(sec.get(k, ''))
    def move(s, v, where, cls=True):
        v = v.strip().replace(',', '.').replace('%', '').replace('−', '-')
        if not re.fullmatch(r'[+-]?\d+(\.\d+)?', v): stop(f'{where}: move "{v}" must be a number like +12.5 or -8')
        down = v.startswith('-'); n = ('−' if down else '+') + s.t('percent').format(n=v.lstrip('+-').replace('.', s.t('decimal')))
        return n, down
    # inline text: **bold** and [links](/page)
    def inl(s, x, extra=None):
        x = esc(x)
        for k, v in {**s.vars, **(extra or {})}.items(): x = x.replace('{{' + k + '}}', esc(v))
        x = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', x)
        def a(m):
            h = m[2]
            return f'<a href="{s.pre + h if h.startswith("/") else h}">{m[1]}</a>'
        x = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', a, x)
        if '{{' in x: stop(f'text/{s.c}.txt: unknown name in "{x[:80]}"')
        return x
    def meta_text(s, page, key):
        for l in s.pages[page]:
            if l.startswith(key + ': '):
                x = l.split(': ', 1)[1]
                for k, v in s.vars.items(): x = x.replace('{{' + k + '}}', v)
                return esc(x)
        stop(f'text/{s.c}.txt: page {page} has no {key}')

    # ---------- blocks
    def ad(s, kind):
        a = S['ad ' + kind]; cls, size = ('ad-top', '728x90') if kind == 'top' else ('ad-rect', '300x250')
        if a.get('hide.' + s.c, a.get('hide', 'no')) == 'yes': return ''
        tag = f'<span class="tag">{s.t("ad")}</span>'; img = a.get('image.' + s.c) or a.get('image')
        if not img:
            y = s.t('your_ad')
            txt = f'<span class="wide">{y} – 728x90</span><span class="slim">{y} – 320x100</span>' if kind == 'top' else f'{y} – {size}'
            return f'<!-- AD SLOT {size} -->\n<a class="ad {cls}" href="{s.url("advertise")}">{tag}{txt}</a>'
        link = a.get('link.' + s.c) or a.get('link'); alt = s.field(a, 'alt', f'ad {kind}'); alt = re.sub('<[^>]+>', '', alt)
        if not link: stop(f'site.ini: [ad {kind}] has an image but no link')
        files = [img] + ([a.get('image_phone.' + s.c) or a.get('image_phone') or stop('site.ini: [ad top] needs image_phone as well')] if kind == 'top' else [])
        for f in files:
            if not os.path.exists(os.path.join(ROOT, 'static', 'assets', f)): stop(f'site.ini: [ad {kind}] image static/assets/{f} does not exist')
        im = (f'<img class="wide" src="/assets/{files[0]}" alt="{alt}"><img class="slim" src="/assets/{files[1]}" alt="{alt}">' if kind == 'top'
              else f'<img src="/assets/{files[0]}" width="300" height="250" alt="{alt}">')
        return f'<!-- AD SLOT {size} -->\n<a class="ad {cls}" href="{esc(link)}" rel="sponsored nofollow noopener" target="_blank">{tag}{im}</a>'
    def featured(s, key):
        f = S['featured ' + key]
        if not f.get('name') or f.get('hide.' + s.c) == 'yes': return ''
        link = f.get('link', ''); ext = link.startswith('http')
        if link.startswith('coin:'): link = s.coinurl(link[5:], f'[featured {key}]')
        elif not ext: link = s.url('advertise')
        return (f'<a class="paid" href="{esc(link)}" rel="sponsored nofollow noopener"{" target=_blank" if ext else ""}><span class="tag">{s.t("sponsored")}</span><b>{esc(f["name"])}</b>'
                f'<span class="meta">{s.on(f)}</span><p>{s.field(f, "text", "featured " + key)}</p><span class="go">{s.t("see_coin")}</span></a>')
    def on(s, c): return esc(s.t('on_chain').format(t=c['ticker'], c=c['chain']))
    def coinurl(s, slug, where):
        if slug not in COINS: stop(f'{where}: there is no file coins/{slug}.ini')
        return s.url('coin/' + slug)
    def rowlink(s, c, cls, inner, where):
        p = c.get('page', '').strip(); p = '' if p in DRAFTS else p; cl = f' class="{cls}"' if cls else ''
        return f'<li><a href="{s.coinurl(p, where)}"{cl}>{inner}</a></li>' if p else f'<li><div{cl}>{inner}</div></li>'
    def soon(s): return f'<div class="note"><p>{s.t("soon")}</p></div>'
    def top(s, c): return f'<span class="coin-top">{icon(c)}<span><b>{esc(c["name"])}</b><span class="meta">{s.on(c)}</span></span>'
    def moves(s):
        """The hot list as (section name, data, text, falling?, size of the move)."""
        out = []
        for w in filled('hot '):
            n, down = s.move(S[w]['move'], f'site.ini [{w}]'); out.append((w, S[w], n, down, abs(float(S[w]['move'].replace(',', '.').replace('−', '-')))))
        return out
    def hot(s):
        ms = s.moves(); big = max([m[4] for m in ms] + [0.1]); rows = []
        if not ms: return s.soon()
        for i, (w, c, n, down, v) in enumerate(ms, 1):
            row = s.rowlink(c, f'coin {"down" if down else "up"}', f'{s.top(c)}<span class="rank">{i}</span></span><span class="move">{n}<small>{s.t("days7")}</small></span>'
                f'<svg class="bar" aria-hidden="true"><rect width="{max(1.5, 100 * v / big):.1f}%" height="100%" rx="3"/></svg><span class="take">{s.field(c, "take", w)}</span>', w)
            rows.append(row.replace('<li>', '<li class="big">', 1) if i == 1 else row)
        box = s.ad('box')
        if box: rows.insert(6, f'<li>{box}</li>')
        else: a, b = s.t('guide_rug').split(' | '); rows.append(f'<li><a class="coin tile" href="{s.url("guide-spot-a-rug-pull")}">{svg("guide_rug")}<span><b>{a}</b>{b}</span></a></li>')
        return '<ol class="coins" id="list">\n' + '\n'.join(rows) + '\n</ol>'
    def ticker(s):
        ms = s.moves()
        if not ms: return ''
        li = ''.join(f'<li class="{"down" if d else "up"}">{icon(c)}{esc(c["ticker"])} <em>{n}</em></li>' for _, c, n, d, _v in ms)
        return f'<div class="ticker" aria-hidden="true"><ul>{li}{li}</ul></div>'
    def game(s):
        li = ''
        for l in s.pages['game']:
            a, q, why = l.split(' | ')
            if a not in ('rug', 'nah'): stop(f'text/{s.c}.txt, game: each line starts with rug or nah')
            li += f'<li data-a="{a}"><p class="say">{s.inl(q)}</p><p class="why">{s.inl(why)}</p></li>\n'
        t = s.t
        return (f'<section class="game" data-right="{t("g_right")}" data-wrong="{t("g_wrong")}" aria-labelledby="gt"><div class="game-top"><h2 id="gt">{t("g_title")}</h2><span class="count"></span></div>\n<ol class="deck">\n{li}'
                f'<li class="end" data-score="{t("g_score")}"><p class="say"></p><p class="why">{t("g_end")} <a class="btn" href="{s.url("guide-spot-a-rug-pull")}">{t("g_learn")}</a></p></li></ol>\n'
                f'<div class="game-btns"><button class="b-rug" type="button">{t("g_rug")}</button><button class="b-nah" type="button">{t("g_nah")}</button><button class="b-next" type="button" data-again="{t("g_again")}" hidden>{t("g_next")}</button></div>'
                f'<p class="sr" aria-live="polite"></p></section>')
    def hero(s, head):
        fl = ''.join(f'<span class="float f{i}" aria-hidden="true">{icon(m[1])}</span>' for i, m in enumerate([m for m in s.moves() if icon(m[1]).startswith('<img')][1:5], 1))
        go = f'<a class="btn" href="#list">{s.t("see_list")}</a><a class="btn line" href="{s.url("guides")}">{s.t("nav_guides")}</a>' if s.moves() else ''
        return f'<div class="hero">{fl}<div class="wrap"><div class="hero-text">\n{head}\n{go}</div>\n{s.game()}</div></div>'
    def doc(s, b):
        """Text page: heading, then the contents box and ad beside the text on a computer."""
        box = re.search(r'<!-- AD SLOT 300x250 -->\n<a class="ad ad-rect".*?</a>', b, re.S); ad = box[0] if box else ''
        if ad: b = b.replace(ad, '')
        i = b.find('</h1>') + 5
        m = re.match(r'(\s*<p>\s*<span class="tag">.*?</p>)?(\s*<p class="lead">.*?</p>)?(\s*<p class="soft">.*?</p>)?(\s*<a class="btn.*?</a>)?', b[i:], re.S); i += m.end()
        heads = []
        def num(m): heads.append(re.sub('<[^>]+>', '', m[1])); return f'<h2 id="s{len(heads)}">{m[1]}</h2>'
        main = re.sub(r'<h2>(.*?)</h2>(?!<p>)', num, b[i:])
        toc = f'<details class="toc" open><summary>{s.t("on_page")}</summary><ol>' + ''.join(f'<li><a href="#s{n}">{h}</a></li>' for n, h in enumerate(heads, 1)) + '</ol></details>' if len(heads) > 2 else ''
        side = f'<aside class="side">{toc}{ad}</aside>' if toc or ad else ''
        return f'<div class="{"doc" if side else "plain"}"><div class="doc-head">{b[:i]}</div>\n{side}\n<div class="doc-main">{main}</div></div>'
    def new(s):
        rows = []
        for w in filled('new '):
            c = S[w]; d = s.date(pdate(c['launched'], f'site.ini [{w}] launched'), True)
            rows.append(s.rowlink(c, 'coin', f'{s.top(c)}<span class="when">{d}</span></span><span class="take">{s.field(c, "take", w)}</span>', w))
        if not rows: return s.soon()
        return '<ol class="coins">\n' + '\n'.join(rows) + '\n</ol>'
    def guides(s, skip=None, only=None):
        r = ''
        for slug, k in GUIDES:
            if slug == skip or (only and slug not in only): continue
            a, b = s.t(k).split(' | '); r += f'<li><a href="{s.url(slug)}">{svg(k)}<b>{a}</b>{b}</a></li>\n'
        return f'<ul class="links{"" if skip else " wide4"}">\n{r}</ul>'
    def btn(s, href, label, line=False): return f'<a class="btn{" line" if line else ""}" href="{esc(href)}" rel="noopener" target="_blank">{label}</a>'
    def aff(s, slug, label, line=False):
        if slug not in LIVE_GO: return ''
        return f'<p class="affp"><a class="btn{" line" if line else ""}" href="/go/{slug}" rel="sponsored nofollow noopener" target="_blank">{esc(label)}</a><span class="aff">{s.t("affiliate")}</span></p>'
    def telegram(s):
        return f'<section class="cta"><h2>{s.t("tg_title")}</h2><p>{s.t("tg_text")}</p>{s.btn(TG, s.t("tg_button"))}<p class="soft">{s.t("tg_note")}</p>{svg("plane")}</section>'
    def checker(s):
        """The rug pull checker form. static/checker.js fills in the results."""
        t = s.t; words = {k: v for k, v in s.ui.items() if k.startswith('ck_')}
        return (f'<section class="chk" data-t="{esc(json.dumps(words, ensure_ascii=False))}">\n'
                f'<form class="chk-form" autocomplete="off"><label for="ca">{t("ck_label")}</label>'
                f'<div class="chk-row"><input id="ca" name="ca" type="text" inputmode="text" spellcheck="false" autocapitalize="off" maxlength="200" placeholder="{t("ck_ph")}" required>'
                f'<button class="btn" type="submit">{t("ck_go")}</button></div>'
                f'<p class="soft">{t("ck_hint")}</p></form>\n'
                f'<p class="chk-msg" role="status" aria-live="polite" hidden></p>\n<div class="chk-out" hidden></div>\n'
                f'<noscript><div class="note"><p>{t("ck_nojs")}</p></div></noscript></section>')
    def prices(s):
        r = ''
        for k, size in (('top', '728x90, 320x100'), ('box', '300x250'), ('featured', ''), ('launch', ''), ('review', '')):
            a, b = s.t('price_' + k).split(' | ')
            r += f'<tr><td><strong>{a}</strong>{"<br><span class=soft>" + size + "</span>" if size else ""}</td><td>{b}</td><td class="num">{esc(S["advertise"].get("price_" + k, "")) or s.t("price_ask")}</td></tr>\n'
        return (f'<div class="scroll" tabindex="0" role="region" aria-label="{s.t("price_spot")}"><table><thead><tr><th scope="col">{s.t("price_spot")}</th><th scope="col">{s.t("price_where")}</th>'
                f'<th scope="col">{s.t("price_week")}</th></tr></thead><tbody>\n{r}</tbody></table></div>')

    # ---------- text file -> HTML
    def render(s, page, lines=None, extra=None, skip_head=False):
        out = []; open_ = [None]
        def close():
            if open_[0]: out.append(f'</{open_[0].split()[0]}>'); open_[0] = None
        def want(tag):
            if open_[0] != tag:
                close(); out.append({'ul': '<ul>', 'ul checks': '<ul class="checks">', 'ol': '<ol class="steps">', 'dl': '<dl class="facts">'}[tag]); open_[0] = tag
        I = lambda x: s.inl(x, extra)
        def two(x):
            if ' | ' not in x: stop(f'text/{s.c}.txt, page {page}: this line needs a " | " in it: {x[:70]}')
            return [I(y) for y in x.split(' | ', 1)]
        for l in (lines if lines is not None else s.pages[page]):
            if re.match(r'(title|desc): ', l): continue
            if l.startswith('~ ') and (page == 'home' and not filled('hot ') or page == 'new-launches' and not filled('new ')): continue
            if l.startswith('@affnote '):
                if not any(x.split()[1] in LIVE_GO for x in s.pages[page] if x.startswith('@button ')): continue
                l = '> ' + l[9:]
            if l.startswith('- '): want('ul'); out.append(f'<li>{I(l[2:])}</li>'); continue
            if l.startswith('[] '): want('ul checks'); out.append(f'<li><label><input type="checkbox"><span>{I(l[3:])}</span></label></li>'); continue
            if l.startswith('1. '): want('ol'); a, b = two(l[3:]); out.append(f'<li><h3>{a}</h3><p>{b}</p></li>'); continue
            if l.startswith('= '): want('dl'); a, b = two(l[2:]); out.append(f'<div><dt>{a}</dt><dd>{b}</dd></div>'); continue
            close()
            if l.startswith('# '):
                crumb = f'<a class="crumb" href="{s.url("guides")}">{s.t("nav_guides")}</a>\n' if page.startswith('guide-') else ''
                out.append(f'{crumb}<h1>{I(l[2:])}</h1>')
            elif l.startswith('## '): out.append(f'<h2>{I(l[3:])}</h2>')
            elif l.startswith('### '): out.append(f'<h3>{I(l[4:])}</h3>')
            elif l.startswith('> '): out.append(f'<div class="note"><p>{I(l[2:])}</p></div>')
            elif l.startswith('~ '): out.append(f'<p class="soft">{I(l[2:])}</p>')
            elif l.startswith('@'):
                cmd, _, arg = l[1:].partition(' ')
                if cmd == 'lead': out.append(f'<p class="lead">{I(arg)}</p>')
                elif cmd == 'ad': out.append(s.ad('box'))
                elif cmd == 'telegram': out.append(s.telegram())
                elif cmd == 'guides': out.append(s.guides())
                elif cmd == 'guides-short': out.append(s.guides(only=('guide-spot-a-rug-pull', 'guide-buy-memecoins-solana')))
                elif cmd == 'more': out.append(f'<h2>{s.t("more_guides")}</h2>\n' + s.guides(skip=page))
                elif cmd == 'button': a, b = arg.split(' | '); out.append(s.aff(a, b, True))
                elif cmd == 'contact': out.append(s.btn(CT, s.t('contact_button')))
                elif cmd == 'tiktok': out.append(s.btn(TT, s.t('tiktok_button')))
                elif cmd == 'channel': out.append(s.btn(TG, s.t('tg_button'), True))
                elif cmd == 'prices': out.append(s.prices())
                elif cmd == 'checker': out.append(s.checker())
                elif cmd == 'hotlist': out.append(s.hot())
                elif cmd == 'newlist': out.append(s.new())
                elif cmd == 'featured-home': out.append(s.featured('home'))
                elif cmd == 'featured-new':
                    f = s.featured('new 1') + s.featured('new 2')
                    if f: a, b = two(arg); out.append(f'<h2>{a}</h2><p class="soft">{b}</p>\n<div class="pair">{f}</div>')
                elif cmd == 'home-button': out.append(f'<a class="btn" href="{s.url("")}">{I(arg)}</a>')
                else: stop(f'text/{s.c}.txt, page {page}: unknown @{cmd}')
            else: out.append(f'<p>{I(l)}</p>')
        close(); return '\n'.join(x for x in out if x)

    def coin(s, slug):
        c = COINS[slug]; w = f'coins/{slug}.ini'; F = lambda k: s.field(c, k, w); fact = lambda k, v: f'<div><dt>{s.t(k)}</dt><dd>{v}</dd></div>'
        for k in ('name', 'ticker', 'chain', 'move', 'launched', 'checked', 'address'):
            if not c.get(k): stop(f'{w} is missing "{k}"')
        gas = c.get('gas') or GAS.get(c['chain'].lower()) or stop(f'{w}: add a line like "gas = ETH" for the chain {c["chain"]}')
        yn = lambda k: s.t('yes' if c.get(k, 'no') == 'yes' else 'no')
        flags = ''
        for k in ('mint', 'freeze', 'liquidity', 'holders', 'sell', 'community'):
            v = c.get('check_' + k, 'unknown')
            if v not in ('good', 'warning', 'unknown'): stop(f'{w}: check_{k} must be good, warning or unknown')
            flags += fact('c_' + k, s.t(v)) + '\n'
        vid = c.get('tiktok', '').strip()
        video = (f'<iframe class="video" src="https://www.tiktok.com/player/v1/{esc(vid)}" title="TikTok: {esc(c["name"])}" loading="lazy" allow="fullscreen; encrypted-media" allowfullscreen></iframe>'
                 if vid else f'<div class="video">{s.t("no_video")}</div>')
        rel = [x.strip() for x in c.get('related', '').split(',') if x.strip() and x.strip() not in DRAFTS]
        related = ''.join(f'<li><a href="{s.coinurl(r, w)}"><b>{esc(COINS[r]["name"])}</b>{s.on(COINS[r])}</a></li>' for r in rel)
        paid = f'<p><span class="tag">{s.t("sponsored")}</span> {s.t("paid_note")}</p>' if c.get('paid') == 'yes' else ''
        wal = c.get('wallet', '').strip()
        return f'''<a class="crumb" href="{s.url("")}">{s.t("back_home")}</a>
<h1>{esc(c["name"])} ({esc(c["ticker"])})</h1>
{paid}<p class="lead">{F("summary")}</p>
{s.ad("box")}
<dl class="facts">
{fact("f_chain", esc(c["chain"]))}
{fact("f_price", esc(c.get("price", "")))}
{fact("f_move", s.move(c["move"], w)[0])}
{fact("f_cap", esc(c.get("market_cap", "")))}
{fact("f_liquidity", esc(c.get("liquidity", "")))}
{fact("f_launched", s.date(pdate(c["launched"], w)))}
<div><dt>{s.t("f_address")}</dt><dd class="addr">{esc(c["address"])}</dd></div>
{fact("f_checked", s.date(pdate(c["checked"], w)))}
</dl>
<h2>{s.t("h_what")}</h2>
<p>{F("what")}</p>
<h2>{s.t("h_buy")}</h2>
{s.render("coin-steps", extra={"chain": c["chain"], "gas": gas})}
{s.aff(wal, s.t("wallet_button")) if wal else ""}
<h2>{s.t("h_flags")}</h2>
<dl class="facts">
{flags}</dl>
<p><a href="{s.url("guide-spot-a-rug-pull")}">{s.t("flags_link")}</a></p>
<h2>{s.t("h_take")}</h2>
<p>{F("take")}</p>
<div class="note"><p><strong>{s.t("hold")}</strong> {yn("hold")}</p><p><strong>{s.t("paid")}</strong> {yn("paid")}</p></div>
<h2>{s.t("h_video")}</h2>
{video}
<p><a href="{esc(TT)}" rel="noopener" target="_blank">{s.t("more_tiktok")}</a></p>
{f'<h2>{s.t("h_related")}</h2><ul class="links">{related}</ul>' if related else ""}
{s.telegram()}'''

    # ---------- page shell
    def ld(s, slug, title):
        """Structured data for the guides: who wrote it, and where it sits on the site."""
        if not slug.startswith('guide-'): return ''
        home = BASE + s.url(''); h = re.sub(r' \| .*', '', html.unescape(title))
        d = {'@context': 'https://schema.org', '@graph': [
            {'@type': 'Article', 'headline': h, 'inLanguage': LANGS[s.c][0], 'url': BASE + s.url(slug), 'image': BASE + '/assets/og-rugornah-3.png',
             'author': {'@type': 'Person', 'name': 'o0o0i0o0o', 'url': BASE + s.url('about')}, 'publisher': {'@type': 'Organization', 'name': NAME, 'logo': BASE + '/icon-512.png'}},
            {'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': n, 'name': a, 'item': u} for n, (a, u) in enumerate(
                [(NAME, home), (s.t('nav_guides'), BASE + s.url('guides')), (h, BASE + s.url(slug))], 1)]}]}
        return '\n<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + '</script>'
    def shell(s, slug, title, desc, body, index=True, ads=True, og='website', alts=True):
        t = s.t; hl, _, loc = LANGS[s.c]; url = BASE + s.url(slug)
        links = [('', 'nav_home'), ('new-launches', 'nav_new'), ('guides', 'nav_guides'), ('rug-pull-checker', 'nav_checker'), ('advertise', 'nav_advertise'), ('about', 'nav_about')]
        nav = ''.join(f'<a href="{s.url(h)}"{" aria-current=page" if h == slug else ""}>{t(k)}</a>' for h, k in links)
        to = lambda c: ('/' if c == 'en' else f'/{c}/') + (slug if alts else '')
        lang = ''.join(f'<a href="{to(c)}" lang="{LANGS[c][0]}" hreflang="{LANGS[c][0]}"{" aria-current=page" if c == s.c else ""}>{LANGS[c][1]}</a>' for c in LANGS)
        alt = ''.join(f'<link rel="alternate" hreflang="{LANGS[c][0].split("-")[0]}" href="{BASE}{to(c)}">\n' for c in LANGS) + f'<link rel="alternate" hreflang="x-default" href="{BASE}{to("en")}">\n' if alts and index else ''
        head = f'<link rel="canonical" href="{url}">\n<meta property="og:url" content="{url}">\n{alt}' if alts else ''
        foot = links + [('disclaimer', 'nav_disclaimer'), ('privacy', 'nav_privacy')]
        return f'''<!DOCTYPE html>
<html lang="{hl}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | {esc(NAME)}</title>
<meta name="description" content="{desc}">
{"" if index else '<meta name="robots" content="noindex">' + chr(10)}{head}<meta property="og:type" content="{og}">
<meta property="og:locale" content="{loc}">
<meta property="og:site_name" content="{esc(NAME)}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{BASE}/assets/og-rugornah-3.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(NAME)} logo">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0b0912">{LD if slug == "" else s.ld(slug, title)}
<meta name="google-site-verification" content="rxxn27r5LNbdiCiz6tU83HRvaNuuXHoDpL6iGIIUjXU">
<link rel="icon" href="/favicon.ico?v=3" sizes="48x48">
<link rel="icon" href="/favicon-96.png?v=3" type="image/png" sizes="96x96">
<link rel="icon" href="/favicon.svg?v=3" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png?v=3">
<link rel="manifest" href="/site.webmanifest">
<link rel="preload" href="/assets/anton.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/styles.css?v={VER}">{f"{chr(10)}<script src=/app.js?v={VER} defer></script>" if slug == "" else ""}{f"{chr(10)}<script src=/checker.js?v={VER} defer></script>" if slug == "rug-pull-checker" else ""}
</head>
<body>
<a class="skip" href="#main">{t("skip")}</a>
<header class="top"><div class="wrap">
<a class="logo" href="{s.url("")}"><img src="/favicon.svg?v=3" width="38" height="38" alt="">{esc(NAME)}</a>
<nav class="nav-wide" aria-label="{t("menu")}">{nav}</nav>
<div class="drops"><details class="menu lang" name="top"><summary aria-label="{t("language")}: {LANGS[s.c][1]}">{s.c.upper()}</summary><nav aria-label="{t("language")}">{lang}</nav></details>
<details class="menu main" name="top"><summary>{t("menu")}</summary><nav aria-label="{t("menu")}">{nav}</nav></details></div>
</div></header>
{s.ticker() if slug == "" else ""}
{s.ad("top") if ads else ""}
<main id="main">
{body}
</main>
<footer class="foot"><div class="wrap">
<p class="risk">{s.inl(t("footer_risk"))}</p>
<p class="risk soft">{t("footer_ads")}</p>
<ul>{"".join(f'<li><a href="{s.url(h)}">{t(k)}</a></li>' for h, k in foot)}<li><a href="{esc(TT)}" rel="noopener" target="_blank">TikTok</a></li><li><a href="{esc(TG)}" rel="noopener" target="_blank">Telegram</a></li></ul>
<p class="soft">© {esc(SITE["year"])} {esc(NAME)}</p>
</div></footer>
</body>
</html>
'''
    def save(s, slug, h):
        d = os.path.join(OUT, s.pre.strip('/'), slug); os.makedirs(d, exist_ok=True)
        if len(h.encode()) > 50000: notes.append(f'{s.url(slug)} is over 50 KB')
        open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(h)
    def build(s):
        for p in PAGES:
            key = p or 'home'; T, D = s.meta_text(key, 'title'), s.meta_text(key, 'desc')
            if not p:
                ls = [l for l in s.pages['home'] if not re.match(r'(title|desc): ', l)]
                body = f'{s.hero(s.render("home", ls[:2]))}\n<div class="wrap">\n{s.render("home", ls[2:])}\n</div>'
            elif p in ('guides', 'new-launches'): body = f'<div class="wrap page">\n{s.render(p)}\n</div>'
            else: body = f'<div class="wrap page">\n{s.doc(s.render(p))}\n</div>'
            s.save(p, s.shell(p, T, D, body, ads=p not in NO_ADS, og='article' if p.startswith('guide-') else 'website'))
        for slug, c in COINS.items():
            f = dict(n=c['name'], t=c['ticker'])
            s.save('coin/' + slug, s.shell('coin/' + slug, esc(s.t('coin_title').format(**f)), esc(s.t('coin_desc').format(**f)),
                   f'<div class="wrap page">\n{s.doc(s.coin(slug))}\n</div>', index=c.get('draft') != 'yes', og='article'))

def main():
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    shutil.copytree(os.path.join(ROOT, 'static'), OUT)
    langs = {c: L(c) for c in LANGS}
    for l in langs.values(): l.build()
    en = langs['en']   # one shared 404 page with a way home in every language
    homes = ''.join(f'<li lang="{LANGS[c][0]}"><a href="{l.url("")}"><b>{LANGS[c][1]}</b>{l.meta_text("404", "desc")}</a></li>' for c, l in langs.items())
    open(os.path.join(OUT, '404.html'), 'w', encoding='utf-8').write(en.shell('404', en.meta_text('404', 'title'), en.meta_text('404', 'desc'),
        f'<div class="wrap page">\n{en.render("404")}\n<ul class="links">{homes}</ul></div>', index=False, ads=False, alts=False))
    slugs = PAGES + ['coin/' + k for k, c in COINS.items() if c.get('draft') != 'yes']
    upd = S['lists']['updated'].strip()
    sm = ''.join(f'<url><loc>{BASE}{l.url(p)}</loc>{"<lastmod>" + upd + "</lastmod>" if p == "" else ""}</url>\n' for p in slugs for l in langs.values())
    open(os.path.join(OUT, 'sitemap.xml'), 'w').write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sm}</urlset>\n')
    open(os.path.join(OUT, 'robots.txt'), 'w').write(f'User-agent: *\nDisallow: /go/\n\nSitemap: {BASE}/sitemap.xml\n')
    left = [k for k, bad in (('name', 'MEMESITE'), ('domain', 'YOURDOMAIN'), ('tiktok', 'YOURHANDLE'), ('telegram', 'YOURCHANNEL'), ('contact', 'YOURCONTACT'), ('owner', 'Name or company')) if bad in SITE[k]]
    if left:
        msg = 'site.ini, [site]: still a placeholder: ' + ', '.join(left)
        if os.environ.get('RENDER'): stop(msg + '. Fill these in before the site goes online.')
        notes.append(msg + '. Render will refuse to publish until these are filled in.')
    if not filled('hot '): notes.append('the hot list is empty, so visitors see a "coming soon" note')
    off = sorted(set(re.findall(r'source: /go/(\S+)', _ry)) - LIVE_GO)
    if off: notes.append('affiliate buttons hidden until their link is added in render.yaml: ' + ', '.join(off))
    for n in dict.fromkeys(notes): print('note:', n)
    import glob as _g
    for _f in _g.glob('public/**/guide-spot-a-rug-pull/index.html', recursive=True):
        _t = open(_f, encoding='utf-8').read().lower()
        for _w in ('100x', 'airdrop', 'giveaway', 'presale'):
            if _w in _t: print(f'WARNING: "{_w}" in {_f} (keeps the rug pull guide out of some searches)')
    print(f'Done: {len(slugs) * len(LANGS)} pages in {len(LANGS)} languages.')

if __name__ == '__main__':
    main()
    if '--serve' in sys.argv:
        import functools, http.server
        print('Open http://localhost:8000 (stop with Ctrl+C). The /go/ links only work on Render.')
        http.server.ThreadingHTTPServer(('127.0.0.1', 8000), functools.partial(http.server.SimpleHTTPRequestHandler, directory=OUT)).serve_forever()
