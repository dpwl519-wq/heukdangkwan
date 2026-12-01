#!/usr/bin/env python3
"""흑당관 v2 — 리포트 문구·계산 검증 (스크린샷 없이 텍스트만 확인)."""
import functools, os, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(('127.0.0.1', 8827), functools.partial(Handler, directory='/workspace'))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:8827/heukdang-proto/index.html'

CASES = [
    ('예지 · 서울 · 09시', '?name=%EC%98%88%EC%A7%80&y=1991&m=5&d=19&t=9&place=seoul'),
    ('예지 · 서울 · 05시30분대(5시)', '?name=%EC%98%88%EC%A7%80&y=1991&m=5&d=19&t=5&place=seoul'),
    ('예지 · 서울 · 06시', '?name=%EC%98%88%EC%A7%80&y=1991&m=5&d=19&t=6&place=seoul'),
    ('출생지 없음', '?name=%EC%98%88%EC%A7%80&y=1991&m=5&d=19&t=9'),
    ('시간 모름', '?name=%EC%98%88%EC%A7%80&y=1991&m=5&d=19&place=seoul'),
    ('시드니 · 09시', '?name=%EC%98%88%EC%A7%80&y=1991&m=5&d=19&t=9&place=sydney'),
    ('뉴욕 · 09시', '?name=%EC%98%88%EC%A7%80&y=1991&m=5&d=19&t=9&place=newyork'),
    ('제주 · 12월 3일', '?name=%EC%98%88%EC%A7%80&y=2026&m=12&d=3&t=7&place=jeju'),
]

with sync_playwright() as pw:
    for title, q in CASES:
        b = pw.webkit.launch()
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=1, is_mobile=True)
        errs = []
        p = ctx.new_page()
        p.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        p.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
        p.goto(BASE + q, wait_until='load')
        p.wait_for_timeout(1400)
        chips = p.eval_on_selector_all('.daycard .chips span', 'els=>els.map(e=>e.textContent.trim())')
        card = p.eval_on_selector_all('.card', 'els=>els.map(e=>e.innerText).filter(t=>t.includes("출생지의 하늘"))')
        print('=== ' + title)
        print('  chips:', ' | '.join(chips))
        if card:
            print('  ' + card[0].replace('\n', '\n  '))
        else:
            print('  (출생지 카드 없음)')
        print('  errors:', errs)
        b.close()
