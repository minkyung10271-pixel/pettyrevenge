#!/usr/bin/env python3
"""블로그 빌드: tools/articles/<글>.txt (4개 언어) → blog/*.html + tools/i18n_pages/blog__*.txt
  python3 tools/build_blog.py && python3 tools/build_i18n.py
문법: '## 제목', '- 목록', '> 팁', '!img 경로 | 설명', **굵게**, [글](링크). SRC: 는 참고 자료(모든 언어 공통)."""
import html, json, os, re, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART, I18N, BLOG = (os.path.join(ROOT, *p) for p in (('tools', 'articles'), ('tools', 'i18n_pages'), ('blog',)))
SITE, DATE, FIRST = 'https://pettyrevenge.kr', '2026-12-23', '2026-12-04'
LANGS = ['ko', 'en', 'ja', 'zh']
ORDER = ['why-i-made', 'making-face', 'making-sound', 'stress-games', 'why-popping-feels-good', 'quick-relief', 'ten-minute-rule',
         'anger-journal', 'work-off', 'office-stress', 'boss-words', 'after-fight', 'group-chat',
         'stress-methods', 'stress-food', 'nature-20min', 'music-stress']
NEW = {'why-i-made', 'making-face', 'making-sound', 'stress-methods', 'stress-food', 'nature-20min', 'music-stress'}
# DATE 와 다른 날 올린 글: 글 → (날짜, 언어별 표시)
D1231 = ('2026-12-31', dict(ko='2026년 12월 31일', en='December 31, 2026', ja='2026年12月31日', zh='2026年12月31日'))
PUB = {k: D1231 for k in ('stress-methods', 'stress-food', 'nature-20min', 'music-stress')}
date = lambda slug: PUB[slug][0] if slug in PUB else DATE
# 합친 글의 옛 주소 → 새 글
MOVED = {'scream-safely': 'stress-games', 'laugh-stress': 'stress-games', 'walk-it-off': 'quick-relief',
         'stretch-release': 'quick-relief', 'small-joys': 'quick-relief', 'write-it-out': 'anger-journal',
         'emotion-words': 'anger-journal', 'talk-it-out': 'after-fight', 'family-stress': 'after-fight',
         'late-friend': 'after-fight', 'anger-wave': 'ten-minute-rule', 'office-secret': 'office-stress',
         'sleep-stress': 'work-off'}
CATS = ['making', 'science', 'practice', 'people']
UI = {
 'ko': dict(site='소심한 응징', back='스트레스 이야기', src='참고한 자료', more='이어서 읽기', cta='소심한 응징 해보기',
   by='글 · 소심한 응징 만든 사람', d='2026년 12월 23일', upd=' 고침', it='스트레스 이야기',
   lead='만든 과정, 찾아본 연구, 바로 써먹는 방법. 근거가 있는 말에는 출처를 달고, 효과가 작거나 엇갈리는 것도 그대로 적습니다.',
   desc='때리는 게임을 만든 사람이 쓰는 제작기와 스트레스 이야기. 연구 출처와 바로 쓸 수 있는 문장 예시를 담았습니다.',
   note='이 글은 일반적인 정보이고 진료나 상담을 대신하지 않습니다.',
   cats=['만든 이야기', '정말 효과가 있을까', '바로 해 보기', '사람 때문에 힘들 때']),
 'en': dict(site='Petty Revenge', back='Stress Stories', src='Sources', more='Read next', cta='Try Petty Revenge',
   by='By the maker of Petty Revenge', d='December 23, 2026', upd=' (updated)', it='Stress Stories',
   lead='How it was made, what the research says, and things you can use today. Claims come with sources, including the weak and conflicting results.',
   desc='Making-of notes and stress articles by the maker of a bopping game, with research sources and lines you can use right away.',
   note='This is general information and does not replace medical care or counselling.',
   cats=['How it was made', 'Does it really work?', 'Try it now', 'When people wear you out']),
 'ja': dict(site='ささやかな仕返し', back='ストレスのはなし', src='参考資料', more='続けて読む', cta='「ささやかな仕返し」で遊ぶ',
   by='文・「ささやかな仕返し」の作者', d='2026年12月23日', upd=' 更新', it='ストレスのはなし',
   lead='作った過程、調べた研究、すぐ使える方法。根拠のある話には出典をつけ、効果が小さいものや結果が分かれるものもそのまま書きます。',
   desc='叩くゲームの作者が書く制作記とストレスの話。研究の出典と、すぐ使える例文つき。',
   note='この記事は一般的な情報で、診療や相談の代わりにはなりません。',
   cats=['作った話', '本当に効くの？', 'すぐ試す', '人に疲れたとき']),
 'zh': dict(site='小小报复', back='压力小故事', src='参考资料', more='接着读', cta='去玩小小报复',
   by='文 · 小小报复的作者', d='2026年12月23日', upd=' 更新', it='压力小故事',
   lead='制作过程、查到的研究、马上能用的方法。有依据的说法附上出处，效果很小或结论不一的也照实写。',
   desc='打人小游戏的作者写的制作记和压力小故事，附研究出处和可以直接用的例句。',
   note='本文为一般信息，不能代替诊疗或心理咨询。',
   cats=['制作故事', '真的有用吗？', '马上试试', '因为人而心累时']),
}
esc = lambda t: html.escape(t, quote=True)

def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t)
    return re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', t)

def body(md):
    out, ul = [], False
    for l in md.strip().split('\n'):
        l = l.strip()
        if not l: continue
        if ul and not l.startswith('- '): out.append('</ul>'); ul = False
        if l.startswith('## '): out.append(f'<h2>{inline(l[3:])}</h2>')
        elif l.startswith('- '):
            if not ul: out.append('<ul>'); ul = True
            out.append(f'<li>{inline(l[2:])}</li>')
        elif l.startswith('> '): out.append(f'<div class="tip">{inline(l[2:])}</div>')
        elif l.startswith('!img '):
            u, c = [x.strip() for x in l[5:].split('|')]
            out.append(f'<figure><img src="{u}" alt="{esc(c)}" width="960" height="640" loading="lazy"><figcaption>{inline(c)}</figcaption></figure>')
        else: out.append(f'<p>{inline(l)}</p>')
    if ul: out.append('</ul>')
    return '\n'.join(out)

def load(slug):
    raw = open(os.path.join(ART, slug + '.txt'), encoding='utf-8').read()
    top, *blocks = re.split(r'^@@', raw, flags=re.M)
    a = {'slug': slug, 'cat': re.search(r'^CAT: (\w+)', top, re.M).group(1),
         'src': [tuple(x.strip() for x in s.rsplit('|', 1)) for s in re.findall(r'^SRC: (.*)$', top, re.M)]}
    for b in blocks:
        lang, rest = b.split('\n', 1)
        t = re.search(r'^TITLE: (.*)$', rest, re.M).group(1); d = re.search(r'^DESC: (.*)$', rest, re.M).group(1)
        a[lang.strip()] = (t, d, re.sub(r'^(TITLE|DESC): .*\n', '', rest, flags=re.M))
    return a

def main_html(a, lang, arts):
    u = UI[lang]; t, d, md = a[lang]; i = ORDER.index(a['slug'])
    same = [x for x in arts if x['cat'] == a['cat'] and x is not a]
    rel = (same + [x for x in arts[i+1:] + arts[:i] if x['cat'] != a['cat']])[:3]
    h = (f'<p><a href="./">← {u["back"]}</a></p>\n<h1>{html.escape(t, quote=False)}</h1>\n'
         f'<p class="soft"><a href="../about.html" style="color:inherit">{u["by"]}</a> · <time datetime="{date(a["slug"])}">{PUB[a["slug"]][1][lang] if a["slug"] in PUB else u["d"]}</time>{"" if a["slug"] in NEW else u["upd"]}</p>\n{body(md)}\n')
    h += f'<h2>{u["src"]}</h2>\n<ul class="soft">' + ''.join(f'<li><a href="{esc(l)}" rel="noopener">{html.escape(n, quote=False)}</a></li>' for n, l in a['src']) + '</ul>\n'
    if a['cat'] != 'making': h += f'<p class="soft">{u["note"]}</p>\n'
    h += f'<h2>{u["more"]}</h2>\n<div class="list">' + ''.join(f'<a href="{x["slug"]}.html"><b>{html.escape(x[lang][0], quote=False)}</b><span>{html.escape(x[lang][1], quote=False)}</span></a>' for x in rel) + '</div>\n'
    return h + f'<a class="cta" href="../">{u["cta"]}</a>'

def index_html(lang, arts):
    u = UI[lang]; h = f'<h1>{u["it"]}</h1>\n<p class="soft">{u["lead"]}</p>\n'
    for c, n in zip(CATS, u['cats']):
        h += f'<h2>{n}</h2>\n<div class="list">' + ''.join(f'<a href="{a["slug"]}.html"><b>{html.escape(a[lang][0], quote=False)}</b><span>{html.escape(a[lang][1], quote=False)}</span></a>' for a in arts if a['cat'] == c) + '</div>\n'
    return h.strip()

FIG = '<style id="fig-css">figure{margin:22px 0}figure img{display:block;width:100%;height:auto;border-radius:16px;border:1px solid var(--line)}figcaption{font-size:13px;color:var(--soft);margin-top:6px}</style>'

def page(tpl, path, title, desc, main, ld=''):
    s = tpl; full = f'{title} — {UI["ko"]["site"]}'
    s = re.sub(r'\n?<link rel="alternate" hreflang[^>]*>', '', s); s = re.sub(r'<style id="(i18n|fig)-css">.*?</style>\n?', '', s, flags=re.S)
    s = re.sub(r'<script type="application/ld\+json">.*?</script>\n?', '', s, flags=re.S)
    s = re.sub(r'<title>.*?</title>', lambda m: f'<title>{esc(full)}</title>', s, count=1)
    for p, v in (('name="description"', desc), ('property="og:title"', full), ('property="og:description"', desc)):
        s = re.sub(rf'(<meta {p} content=")[^"]*(">)', lambda m: m.group(1) + esc(v) + m.group(2), s)
    s = re.sub(r'(<link rel="canonical" href=")[^"]*(">)', lambda m: m.group(1) + f'{SITE}/{path}' + m.group(2), s)
    s = s.replace('</head>', FIG + '\n' + ld + '</head>', 1)
    return re.sub(r'<main>.*</main>', lambda m: f'<main>\n{main}\n</main>', s, count=1, flags=re.S)

def write(p, t):
    with open(p, 'w', encoding='utf-8') as f: f.write(t)

if __name__ == '__main__':
    arts = [load(s) for s in ORDER]
    tpl = open(os.path.join(BLOG, 'index.html'), encoding='utf-8').read()
    for f in glob.glob(os.path.join(I18N, 'blog__*.txt')): os.remove(f)
    for l in LANGS[1:]:
        for f in glob.glob(os.path.join(ROOT, l, 'blog', '*.html')): os.remove(f)
    for a in arts:
        t, d, _ = a['ko']
        ld = '<script type="application/ld+json">' + json.dumps({'@context': 'https://schema.org', '@type': 'Article',
              'datePublished': date(a['slug']) if a['slug'] in NEW else FIRST, 'dateModified': date(a['slug']),
              'author': {'@type': 'Organization', 'name': 'Petty Revenge', 'url': SITE + '/about.html'},
              'publisher': {'@type': 'Organization', 'name': 'Petty Revenge'}, 'image': SITE + '/og.png'}) + '</script>\n'
        write(os.path.join(BLOG, a['slug'] + '.html'), page(tpl, f'blog/{a["slug"]}.html', t, d, main_html(a, 'ko', arts), ld))
        write(os.path.join(I18N, f'blog__{a["slug"]}.txt'), ''.join(f'@@{l}\nTITLE: {a[l][0]} — {UI[l]["site"]}\nDESC: {a[l][1]}\n{main_html(a, l, arts)}\n' for l in LANGS[1:]))
    write(os.path.join(BLOG, 'index.html'), page(tpl, 'blog/', UI['ko']['it'], UI['ko']['desc'], index_html('ko', arts)))
    write(os.path.join(I18N, 'blog__index.txt'), ''.join(f'@@{l}\nTITLE: {UI[l]["it"]} — {UI[l]["site"]}\nDESC: {UI[l]["desc"]}\n{index_html(l, arts)}\n' for l in LANGS[1:]))
    for old, new in MOVED.items():
        write(os.path.join(BLOG, old + '.html'), f'<!DOCTYPE html>\n<html lang="ko"><head><meta charset="utf-8"><title>글을 옮겼습니다</title><link rel="canonical" href="{SITE}/blog/{new}.html"><meta http-equiv="refresh" content="0;url={new}.html"></head><body><p>글을 옮겼습니다. <a href="{new}.html">새 글로 이동</a></p></body></html>\n')
    base = ['', 'about.html', 'guide.html', 'faq.html', 'terms.html', 'privacy.html', 'blog/'] + [f'blog/{s}.html' for s in ORDER]
    write(os.path.join(ROOT, 'sitemap.xml'), '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + '\n'.join(f'<url><loc>{SITE}/{p}</loc><lastmod>{DATE}</lastmod></url>' for p in base) + '\n</urlset>\n')
    print(len(arts), 'articles,', len(MOVED), 'redirects')
