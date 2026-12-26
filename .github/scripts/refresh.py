#!/usr/bin/env python3
"""홈페이지 글이 바뀔 때마다 함께 바뀌어야 하는 것을 다시 만든다.
1) 글 아래 '이어서 읽기' 링크  2) sitemap.xml  3) rss.xml
쓰는 법: python3 .github/scripts/refresh.py <저장소 폴더> [오늘 날짜 YYYY-MM-DD] [바뀐 파일 목록 파일]
글 본문(<article>)은 건드리지 않는다. 몇 번을 돌려도 결과가 같다."""
import sys, re, os, glob, json, html, datetime as d
from email.utils import format_datetime
from urllib.parse import urljoin
repo = sys.argv[1]
KST = d.timezone(d.timedelta(hours=9))
today = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] else d.datetime.now(KST).date().isoformat()
changed = set(open(sys.argv[3], encoding="utf-8").read().split()) if len(sys.argv) > 3 else set()
B = "https://rubricacademy.kr"
START, END = "<!-- 이어서 읽기 시작 (자동) -->", "<!-- 이어서 읽기 끝 -->"
read = lambda p: open(p, encoding="utf-8").read()
def write(p, s):
    if not os.path.exists(p) or read(p) != s:
        open(p, "w", encoding="utf-8").write(s)

# 주제 묶음: 위에서부터 먼저 맞는 것. 새 글도 제목으로 저절로 묶인다.
RULES = [
 ("guide",    r"모집|시간표|상담 예약|자주 묻는|들려주신|합격 축하|자랑 좀|커리큘럼|홈페이지$|Upgrade"),
 ("inquiry",  r"자유주제탐구|탐구 보고서|탐구보고서"),
 ("philosophy", r"철학"), ("relation", r"관계"), ("politics", r"정치"),
 ("economy",  r"경제|내 돈은"), ("chem", r"화학|물리"), ("ict", r"ICT"), ("law", r"<법>"),
 ("ai",       r"AI|인공지능"),
 ("school",   r"서·논술형|시험|수행평가|점수|새학기|여름방학|독서교육|어쩌려는가|입시"),
 ("writing",  r""),
]
NEAR = {"guide": "writing", "ai": "school", "school": "ai", "writing": "school", "law": "politics", "politics": "law",
        "economy": "politics", "chem": "inquiry", "ict": "ai", "relation": "philosophy", "philosophy": "relation", "inquiry": "ai"}

posts = {}
for f in sorted(glob.glob(repo + "/posts/*.html")):
    n = os.path.basename(f)
    if n == "index.html": continue
    s = read(f)
    t = re.search(r"<h1[^>]*>(.*?)</h1>", s, re.S); can = re.search(r'<link rel="canonical" href="([^"]*)"', s)
    if not t: print("제목이 없어 건너뜀:", n); continue
    ld = {}
    for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
        try: j = json.loads(m)
        except Exception: continue
        for x in (j.get("@graph", [j]) if isinstance(j, dict) else j):
            if isinstance(x, dict) and x.get("datePublished"): ld = x
    title = html.unescape(re.sub("<[^>]+>", "", t[1])).strip()
    date = (ld.get("datePublished") or "")[:10]
    if not date:
        m = re.search(r'class="meta">\s*(\d{4})\. ?(\d{1,2})\.(?: ?(\d{1,2})\.)?', s)
        date = "-".join(x.zfill(2) for x in m.groups() if x) if m else ""
    url = f"{B}/posts/{n}"
    posts[n] = dict(f=f, n=n, s=s, title=title, date=date, url=url,
                    main=(not can or can[1] == url), group=next(g for g, r in RULES if re.search(r, title)))

# 1) 이어서 읽기
order = sorted((p for p in posts.values() if p["main"]), key=lambda p: (p["date"], p["n"]), reverse=True)
CARE = [("parent-faq.html", "부모님들이 자주 묻는 질문"), ("writing-growth-2026.html", "학생 글은 이렇게 달라집니다"),
        ("parent-reviews.html", "학부모님들이 들려주신 이야기"), ("timetable.html", "반별 시간표")]
care_names = {c[0] for c in CARE}
esc = lambda x: html.escape(x, quote=False)
for p in posts.values():
    cand = [q for q in order if q["n"] != p["n"] and q["n"] not in care_names and q["group"] != "guide"]
    # 같은 묶음에서는 날짜가 가까운 글부터 고른다
    key = lambda q: abs(int((q["date"] + "-15")[:10].replace("-", "")[:8] or 0) - int((p["date"] + "-15")[:10].replace("-", "")[:8] or 0))
    same = sorted((q for q in cand if q["group"] == p["group"]), key=key)
    near = sorted((q for q in cand if q["group"] == NEAR.get(p["group"], "writing")), key=key)
    rest = [q for q in cand]
    pick = []
    for q in same[:3] + near + rest:
        if q not in pick: pick.append(q)
        if len(pick) == 4: break
    li = "".join(f'<li><a href="/posts/{q["n"]}">{esc(q["title"])}</a></li>' for q in pick)
    care = " · ".join(f'<a href="/posts/{a}">{b}</a>' for a, b in CARE if a != p["n"] and a in posts)
    block = (f'{START}\n<aside style="margin-top:2.5em;padding-top:1.2em;border-top:1px solid #d9d4ca"><h2>이어서 읽기</h2><ul>{li}</ul>'
             f'<p class="meta">루브릭아카데미가 처음이시라면: {care}</p></aside>\n{END}')
    s = p["s"]
    if START in s: s = re.sub(re.escape(START) + ".*?" + re.escape(END), lambda m: block, s, flags=re.S)
    elif s.count("</article>") == 1: s = s.replace("</article>", "</article>\n" + block)
    else: print("넣을 곳을 찾지 못함:", p["n"]); continue
    p["s"] = s; write(p["f"], s)

# 2) sitemap: 있던 줄은 그대로 두고, 새 글을 더하고, 바뀐 파일만 날짜를 바꾼다
sm = repo + "/sitemap.xml"
rows = re.findall(r"<url><loc>(.*?)</loc><lastmod>(.*?)</lastmod></url>", read(sm))
have = dict(rows); locs = [r[0] for r in rows]
for p in order:
    if p["url"] not in have: locs.insert(2, p["url"]); have[p["url"]] = today
drop = {p["url"] for p in posts.values() if not p["main"]}
name = lambda u: "index.html" if u == B + "/" else "posts/index.html" if u == B + "/posts/" else u[len(B) + 1:]
locs = [u for u in locs if u not in drop and os.path.exists(os.path.join(repo, name(u)))]
for u in locs:
    if name(u) in changed: have[u] = today
write(sm, '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
      "\n".join(f"  <url><loc>{u}</loc><lastmod>{have[u]}</lastmod></url>" for u in locs) + "\n</urlset>\n")

# 3) rss (만드는 규칙은 rss-2026-12-26/make_rss.py와 같다)
items = []
for p in order:
    s = p["s"]; art = re.search(r"<article[^>]*>(.*?)</article>", s, re.S); desc = re.search(r'<meta name="description" content="([^"]*)"', s)
    if not (art and desc and "datePublished" in s): continue
    body = re.sub(r"<h1[^>]*>.*?</h1>", "", art[1], count=1, flags=re.S)
    body = re.sub(r"<(script|style)\b.*?</\1>", "", body, flags=re.S)
    body = re.sub(r'(href|src)="/(?!/)', r'\1="' + B + "/", body)
    body = re.sub(r'(href|src)="(?!https?:|mailto:|tel:|#|data:|//)([^"]+)"', lambda m: f'{m[1]}="{urljoin(p["url"], m[2])}"', body)
    full = len(p["date"]) == 10   # 달까지만 적힌 글은 날짜를 지어내지 않는다
    dt = d.datetime.fromisoformat(p["date"] if full else p["date"][:7] + "-01").replace(hour=9, tzinfo=KST)
    items.append((dt, full, p["n"], p["title"], p["url"], html.unescape(desc[1]), body.strip()))
items.sort(key=lambda x: (x[0], x[2]), reverse=True)
o = ['<?xml version="1.0" encoding="UTF-8"?>', '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:content="http://purl.org/rss/1.0/modules/content/">', '<channel>', '<title>루브릭아카데미</title>', f'<link>{B}/</link>', '<description>서울 목동의 초등·중등·고등 글쓰기 교습소 루브릭아카데미의 칼럼과 수업 소식</description>', '<language>ko</language>', f'<lastBuildDate>{format_datetime(items[0][0])}</lastBuildDate>', f'<atom:link href="{B}/rss.xml" rel="self" type="application/rss+xml"/>']
for dt, full, n, t, u, ds, b in items:
    pd = f"<pubDate>{format_datetime(dt)}</pubDate>\n" if full else ""
    o.append(f'<item>\n<title>{esc(t)}</title>\n<link>{esc(u)}</link>\n<guid isPermaLink="true">{esc(u)}</guid>\n{pd}<description>{esc(ds)}</description>\n<content:encoded><![CDATA[{b.replace("]]>", "]]]]><![CDATA[>")}]]></content:encoded>\n</item>')
o.append("</channel>\n</rss>\n")
write(repo + "/rss.xml", "\n".join(o))
print(f"글 {len(posts)}편, sitemap {len(locs)}개, rss {len(items)}편")
