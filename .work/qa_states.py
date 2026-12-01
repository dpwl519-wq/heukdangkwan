#!/usr/bin/env python3
"""흑당관 프로토타입 — 참고용 상태 스크린샷 (WebKit 390×844).
상태마다 브라우저를 새로 띄웁니다(이 환경의 WebKit은 여러 장을 한 세션에서 연속 캡처하면
메모리가 부족해질 때가 있어, 한 장 = 한 세션으로 처리).
"""
import functools, os, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright

OUT = '/workspace/screenshots/heukdang'
os.makedirs(OUT, exist_ok=True)


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(('127.0.0.1', 8831), functools.partial(Handler, directory='/workspace'))
threading.Thread(target=srv.serve_forever, daemon=True).start()

BASE = 'http://127.0.0.1:8831/heukdang-proto/index.html'
Q = '?name=%EC%98%88%EC%A7%80&y=1991&m=5&d=19&t=9'
NOT = "*{transition:none!important;animation:none!important}"


def snap(pw, url, path, scroll=None, steps=None, wait=3200):
    b = pw.webkit.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                        is_mobile=True, has_touch=True, accept_downloads=True)
    p = ctx.new_page()
    try:
        p.goto(url, wait_until='load')
        p.add_style_tag(content=NOT)
        p.evaluate("async()=>{await document.fonts.ready}")
        p.wait_for_timeout(wait)
        if steps:
            steps(p)
        if scroll is not None:
            p.evaluate("(y)=>window.scrollTo(0,y)", scroll)
            p.wait_for_timeout(350)
        p.screenshot(path=path)
        print('OK  ', os.path.basename(path))
        return True
    except Exception as e:
        print('FAIL', os.path.basename(path), str(e)[:70])
        return False
    finally:
        b.close()


def open_sheet_a(p):
    p.evaluate("()=>document.querySelector('[data-buy=\"a\"]').scrollIntoView({block:'center'})")
    p.wait_for_timeout(300)
    p.click('[data-buy="a"]')
    p.wait_for_timeout(1500)


def unlock_both(p):
    p.evaluate("()=>document.getElementById('openBundle').click()")
    p.wait_for_timeout(500)
    p.evaluate("()=>document.getElementById('demoUnlock').click()")
    p.wait_for_timeout(3200)


def main():
    with sync_playwright() as pw:
        snap(pw, BASE, os.path.join(OUT, 'proto-step0-form.png'), scroll=1150)
        snap(pw, BASE + Q, os.path.join(OUT, 'proto-unlocked.png'),
             steps=lambda p: (unlock_both(p),
                              p.evaluate("()=>document.querySelector('#lockA').scrollIntoView({block:'start'})"),
                              p.wait_for_timeout(400)))


if __name__ == '__main__':
    main()
