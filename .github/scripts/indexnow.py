#!/usr/bin/env python3
"""바뀐 글 주소를 IndexNow로 알린다. 실패해도 홈페이지에는 영향이 없다.
쓰는 법: python3 indexnow.py <바뀐 파일 목록 파일>   (목록이 비어 있으면 sitemap 전체를 알린다)"""
import sys, re, json, urllib.request
HOST, KEY = "rubricacademy.kr", "1611e746b462ee4595a2cda250c85f6f"
B = f"https://{HOST}/"
names = [x for x in open(sys.argv[1], encoding="utf-8").read().split("\n") if x.strip()]
urls = [B if n == "index.html" else B + "posts/" if n == "posts/index.html" else B + n for n in names]
if not urls: urls = re.findall(r"<loc>(.*?)</loc>", open("sitemap.xml", encoding="utf-8").read())
body = json.dumps({"host": HOST, "key": KEY, "keyLocation": f"{B}{KEY}.txt", "urlList": urls}).encode()
for ep in ("https://api.indexnow.org/indexnow", "https://searchadvisor.naver.com/indexnow"):
    try:
        r = urllib.request.urlopen(urllib.request.Request(ep, body, {"Content-Type": "application/json; charset=utf-8", "User-Agent": "Mozilla/5.0"}), timeout=30)
        print(ep, r.status, len(urls), "개")
    except Exception as e: print(ep, "실패:", e)
