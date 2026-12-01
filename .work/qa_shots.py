#!/usr/bin/env python3
"""흑당관 v2 - 보조 스크린샷 1장씩 (한 프로세스 = 한 세션, 메모리 부족 회피).

사용: python3 .work/qa_shots.py report-top|sky|legend
"""
import functools, os, sys, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright

OUT = '/workspace/screenshots/heukdang'


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(('127.0.0.1', 8841), functools.partial(Handler, directory='/workspace'))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:8841/heukdang-proto/index.html'
Q = '?name=%EC%98%88%EC%A7%80&y=1991&m=5&d=19&t=9&place=seoul'

SHOTS = {
    'report-top': (Q, 'proto-v2-report-top.png',
                   "()=>window.scrollTo(0,0)"),
    'sky': (Q, 'proto-v2-sky.png',
            "()=>{const c=[...document.querySelectorAll('.card')].find(e=>e.innerText.includes('출생지의 하늘'));c.scrollIntoView({block:'start'});window.scrollBy(0,-8)}"),
    'legend': (Q, 'proto-v2-thaksa-legend.png',
               "()=>{document.getElementById('tkMore').click();"
               "const c=document.querySelector('.tk-card');"
               "let n=c.nextElementSibling; while(n){const nx=n.nextElementSibling; n.remove(); n=nx;}"
               "c.scrollIntoView({block:'start'});window.scrollBy(0,-8)}"),
    'ambig': ('?name=%EC%98%88%EC%A7%80&y=1991&m=5&d=19&t=5&place=seoul', 'proto-v2-sky-ambig.png',
              "()=>{const c=[...document.querySelectorAll('.card')].find(e=>e.innerText.includes('출생지의 하늘'));c.scrollIntoView({block:'start'});window.scrollBy(0,-8)}"),
}

name = sys.argv[1]
url, out, js = SHOTS[name]
with sync_playwright() as pw:
    for attempt in range(3):
        try:
            b = pw.webkit.launch()
            ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                is_mobile=True, has_touch=True)
            p = ctx.new_page()
            p.goto(BASE + url, wait_until='load')
            p.add_style_tag(content="*{transition:none!important;animation:none!important}")
            p.evaluate("async()=>{await document.fonts.ready}")
            p.wait_for_timeout(3300)
            p.evaluate(js)
            p.wait_for_timeout(450)
            p.screenshot(path=os.path.join(OUT, out))
            print('OK', out)
            b.close()
            break
        except Exception as e:
            print('retry', attempt + 1, str(e)[:60])
            try:
                b.close()
            except Exception:
                pass
    else:
        raise SystemExit('FAIL ' + out)
