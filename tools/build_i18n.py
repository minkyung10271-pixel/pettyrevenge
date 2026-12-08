#!/usr/bin/env python3
"""소심한 응징 다국어 페이지 빌드.

한국어 원본(about.html, blog/*.html 등)을 틀로 삼고, tools/i18n_pages/<페이지>.txt 의
번역(제목·설명·본문)을 끼워 넣어 /en /ja /zh 아래에 페이지를 만든다.
한국어 원본에도 언어 선택 메뉴와 hreflang 링크를 넣는다(여러 번 돌려도 같은 결과).

  python3 tools/build_i18n.py

한국어 원본 본문을 고치면 해당 .txt 번역도 같이 고친 뒤 다시 돌리면 된다.
"""
import html, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'tools', 'i18n_pages')
SITE = 'https://pettyrevenge.kr'
LANGS = ['ko', 'en', 'ja', 'zh']
HTML_LANG = {'ko': 'ko', 'en': 'en', 'ja': 'ja', 'zh': 'zh-Hans'}
LABEL = {'ko': '한국어', 'en': 'English', 'ja': '日本語', 'zh': '中文'}
NAV = {
    'ko': ('소심한 응징', '사용법·도구', '스트레스 이야기', 'FAQ', '소개'),
    'en': ('Petty Revenge', 'How to use', 'Stress Stories', 'FAQ', 'About'),
    'ja': ('ささやかな仕返し', '使い方・道具', 'ストレスのはなし', 'FAQ', '紹介'),
    'zh': ('小小报复', '使用方法', '压力小故事', '常见问题', '关于'),
}
FOOT = {
    'en': ('About', 'Terms of Service', 'Privacy Policy', 'Contact', '© 2026 Petty Revenge. Stress relief with no blood.'),
    'ja': ('サービス紹介', '利用規約', 'プライバシーポリシー', 'お問い合わせ', '© 2026 ささやかな仕返し。血の出ないストレス解消。'),
    'zh': ('关于我们', '服务条款', '隐私政策', '联系我们', '© 2026 小小报复。不流血的解压方式。'),
}
MAIL = 'minkyung10271@gmail.com'


def pages():
    return sorted(f[:-4].replace('__', '/') + '.html' for f in os.listdir(SRC) if f.endswith('.txt'))


def url(lang, path):
    p = path[:-len('index.html')] if path.endswith('index.html') else path
    return f'{SITE}/{p}' if lang == 'ko' else f'{SITE}/{lang}/{p}'


def parse(path):
    raw = open(os.path.join(SRC, path[:-5].replace('/', '__') + '.txt'), encoding='utf-8').read()
    out = {}
    for block in re.split(r'^@@', raw, flags=re.M)[1:]:
        lang, rest = block.split('\n', 1)
        title = re.search(r'^TITLE: (.*)$', rest, re.M).group(1).strip()
        desc = re.search(r'^DESC: (.*)$', rest, re.M).group(1).strip()
        body = re.sub(r'^(TITLE|DESC): .*\n', '', rest, flags=re.M).strip('\n')
        out[lang.strip()] = (title, desc, body)
    return out


def switcher(lang, path):
    opts = ''.join(
        f'<option value="{l}|{url(l, path)}"{" selected" if l == lang else ""}>{LABEL[l]}</option>' for l in LANGS)
    return ('<select class="langsel" aria-label="Language" onchange="var v=this.value.split(\'|\');'
            'try{localStorage.setItem(\'lang\',v[0])}catch(e){}location.href=v[1]">' + opts + '</select>')


LANG_CSS = ('<style id="i18n-css">.langsel{font:inherit;font-size:13px;color:var(--ink,#efe4d6);background:transparent;'
            'border:1px solid #4a3a33;border-radius:8px;padding:2px 4px;flex:none}'
            '.langsel option{color:#000}</style>')


def alternates(path):
    tags = [f'<link rel="alternate" hreflang="{HTML_LANG[l] if l != "zh" else "zh-Hans"}" href="{url(l, path)}">' for l in LANGS]
    tags.append(f'<link rel="alternate" hreflang="x-default" href="{url("ko", path)}">')
    return '\n'.join(tags)


def head_common(s, lang, path):
    s = re.sub(r'\n?<link rel="alternate" hreflang[^>]*>', '', s)
    s = re.sub(r'<style id="i18n-css">.*?</style>', '', s, flags=re.S)
    s = re.sub(r'(<link rel="canonical" href=")[^"]*(">)', lambda m: m.group(1) + url(lang, path) + m.group(2), s)
    s = s.replace('</head>', alternates(path) + '\n' + LANG_CSS + '\n</head>', 1)
    return s


def header(lang, path, prefix):
    logo, g, b, f, a = NAV[lang]
    home = prefix + './' if lang == 'ko' else f'/?lang={lang}'
    return (f'<header class="top"><div><a class="logo" href="{home}">{logo}</a>{switcher(lang, path)}'
            f'<a href="{prefix}guide.html">{g}</a><a href="{prefix}blog/">{b}</a><a href="{prefix}faq.html">{f}</a>'
            f'<a href="{prefix}about.html">{a}</a></div></header>')


def build_ko(path):
    fp = os.path.join(ROOT, path)
    s = open(fp, encoding='utf-8').read()
    s = head_common(s, 'ko', path)
    prefix = '../' if path.startswith('blog/') else ''
    if '<header class="top">' in s:
        s = re.sub(r'<header class="top">.*?</header>', lambda m: header('ko', path, prefix), s, count=1, flags=re.S)
    else:  # 헤더가 없는 페이지(개인정보처리방침): 본문 위에 선택 메뉴만
        s = re.sub(r'<p class="langbar">.*?</p>\n', '', s, flags=re.S)
        s = s.replace('<main>\n', '<main>\n<p class="langbar">🌐 ' + switcher('ko', path) + '</p>\n', 1)
    open(fp, 'w', encoding='utf-8').write(s)


def build_lang(path, lang, title, desc, body):
    s = open(os.path.join(ROOT, path), encoding='utf-8').read()
    prefix = '../' if path.startswith('blog/') else ''
    esc = lambda t: html.escape(t, quote=True)
    s = s.replace('<html lang="ko">', f'<html lang="{HTML_LANG[lang]}">', 1)
    s = re.sub(r'<title>.*?</title>', lambda m: f'<title>{html.escape(title, quote=False)}</title>', s, count=1)
    s = re.sub(r'(<meta name="description" content=")[^"]*(">)', lambda m: m.group(1) + esc(desc) + m.group(2), s)
    s = re.sub(r'(<meta property="og:title" content=")[^"]*(">)', lambda m: m.group(1) + esc(title) + m.group(2), s)
    s = re.sub(r'(<meta property="og:description" content=")[^"]*(">)', lambda m: m.group(1) + esc(desc) + m.group(2), s)
    s = head_common(s, lang, path)
    # 본문 링크: 홈은 /?lang=xx, 이미지는 절대 경로
    home = f'/?lang={lang}'
    if prefix:
        body = re.sub(r'href="(\.\./|\.\./\./|\.\./\.\/)"', f'href="{home}"', body)
    else:
        body = body.replace('href="./"', f'href="{home}"')
    body = re.sub(r'src="(?!https?:|/)([^"]+)"', lambda m: f'src="/{m.group(1)}"', body)
    if '<header class="top">' in s:
        s = re.sub(r'<header class="top">.*?</header>', lambda m: header(lang, path, prefix), s, count=1, flags=re.S)
        body_html = '<main>\n' + body + '\n</main>'
    else:
        body_html = '<main>\n<p class="langbar">🌐 ' + switcher(lang, path) + '</p>\n' + body + '\n</main>'
    s = re.sub(r'<main>.*</main>', lambda m: body_html, s, count=1, flags=re.S)
    ab, te, pr, co, cp = FOOT[lang]
    s = re.sub(r'<footer>.*?</footer>', lambda m: (
        f'<footer><a href="{prefix}about.html">{ab}</a> · <a href="{prefix}terms.html">{te}</a> · '
        f'<a href="{prefix}privacy.html">{pr}</a> · <a href="mailto:{MAIL}">{co} {MAIL}</a><br>{cp}</footer>'), s, count=1, flags=re.S)
    leftover = [l for l in re.findall(r'[^<>\n]*[가-힣][^<>\n]*', re.sub(r'<select.*?</select>', '', s, flags=re.S))]
    if leftover:
        print(f'  ! {lang}/{path}: 한국어 남음 → {leftover[:3]}', file=sys.stderr)
    out = os.path.join(ROOT, lang, path)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf-8').write(s)


def sitemap(paths):
    sm = os.path.join(ROOT, 'sitemap.xml')
    s = open(sm, encoding='utf-8').read()
    s = re.sub(r'\n<url><loc>https://pettyrevenge\.kr/(en|ja|zh)/[^\n]*</url>', '', s)
    s = re.sub(r'\n<url><loc>https://pettyrevenge\.kr/\?lang=[^\n]*</url>', '', s)
    m = re.search(r'<lastmod>([^<]+)</lastmod>', s)
    lm = m.group(1) if m else '2026-12-08'
    add = ''.join(f'\n<url><loc>{SITE}/?lang={l}</loc><lastmod>{lm}</lastmod></url>' for l in LANGS[1:])
    for l in LANGS[1:]:
        for p in paths:
            add += f'\n<url><loc>{url(l, p)}</loc><lastmod>{lm}</lastmod></url>'
    s = s.replace('\n</urlset>', add + '\n</urlset>')
    open(sm, 'w', encoding='utf-8').write(s)


if __name__ == '__main__':
    ps = pages()
    for p in ps:
        tr = parse(p)
        for lang in LANGS[1:]:
            build_lang(p, lang, *tr[lang])
        build_ko(p)
        print('ok', p)
    sitemap(ps)
