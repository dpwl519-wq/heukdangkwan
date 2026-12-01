#!/usr/bin/env python3
"""흑당관 프로토타입 QA — WebKit 390×844
· 콘솔/페이지 에러 0, 가로 스크롤 0(scrollWidth<=390), 폰트 폴백 0자
· screenshots/heukdang/proto-step0.png · proto-report.png
"""
import functools, os, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

ROOT = '/workspace/heukdang-proto'
OUT = '/workspace/screenshots/heukdang'
os.makedirs(OUT, exist_ok=True)


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(('127.0.0.1', 8821), functools.partial(Handler, directory='/workspace'))
threading.Thread(target=srv.serve_forever, daemon=True).start()

URL = 'http://127.0.0.1:8821/heukdang-proto/index.html'
URL_Q = URL + '?name=%EC%98%88%EC%A7%80&y=1991&m=5&d=19&t=9'

DYN = os.path.join(ROOT, '.work', 'dyn')
covered = set()
for f in ('gowun-400.woff2', 'hanja-400.woff2', 'hanja-700.woff2'):
    covered |= {int(k) for k in TTFont(os.path.join(DYN, f)).getBestCmap().keys()}

NOTRANS = "*{transition:none!important;animation:none!important}"

WALK = """() => {
  const out=[]; const walk=(el)=>{
    for(const n of el.childNodes){
      if(n.nodeType===3) out.push(n.nodeValue);
      else if(n.nodeType===1){
        const cs=getComputedStyle(n);
        if(cs.display==='none'||cs.visibility==='hidden') continue;
        walk(n);
      }
    }
  };
  walk(document.body); return out;
}"""


def check(p, tag):
    texts = p.evaluate(WALK)
    chars = set()
    for t in texts:
        chars |= {ord(c) for c in t if ord(c) > 0x20}
    miss = sorted(chars - covered)
    print('[%s] 렌더 글자 %d | 폰트 폴백 %d%s' % (tag, len(chars), len(miss),
          (' ' + ''.join(chr(c) for c in miss)) if miss else ''))
    print('[%s] scrollWidth %s / clientWidth %s | scrollHeight %s' % (
        tag, p.evaluate("()=>document.documentElement.scrollWidth"),
        p.evaluate("()=>document.documentElement.clientWidth"),
        p.evaluate("()=>document.documentElement.scrollHeight")))
    print('[%s] fonts %s' % (tag, p.evaluate(
        "()=>[...document.fonts].map(f=>f.family+'('+f.status+')').join(' ')")))
    return miss


def shot(pw, url, path, tag, tries=4):
    for attempt in range(tries):
        try:
            return _shot(pw, url, path, tag)
        except Exception as e:
            print('[%s] 재시도 %d — %s' % (tag, attempt + 1, str(e)[:60]))
    raise SystemExit('%s 실패' % tag)


def _shot(pw, url, path, tag):
    b = pw.webkit.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                        is_mobile=True, has_touch=True)
    errs = []
    p = ctx.new_page()
    p.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    p.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
    p.goto(url, wait_until='load')
    p.add_style_tag(content=NOTRANS)
    p.evaluate("async()=>{await document.fonts.ready}")
    p.wait_for_timeout(3400)          # 링크 자동 안내(toast)가 사라질 때까지
    miss = check(p, tag)
    p.screenshot(path=path)
    print('[%s] 콘솔·페이지 에러 %d %s' % (tag, len(errs), errs))
    b.close()
    return len(miss), len(errs)


def main():
    with sync_playwright() as pw:
        m1, e1 = shot(pw, URL, os.path.join(OUT, 'proto-step0.png'), 'STEP 0')
        m2, e2 = shot(pw, URL_Q, os.path.join(OUT, 'proto-report.png'), 'REPORT')
        print('RESULT 폴백', m1 + m2, '| 에러', e1 + e2)


if __name__ == '__main__':
    main()
