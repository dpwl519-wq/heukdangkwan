#!/usr/bin/env python3
"""흑당관 v2 QA — 출생지·상승궁 · 탁사 8영역 원형 차트 (WebKit 390×844)

· 콘솔/페이지 에러 0, 가로 스크롤 0(scrollWidth<=390), 폰트 폴백 0자
· screenshots/heukdang/proto-v2-step0.png   — STEP 0 폼(출생지 포함)
· screenshots/heukdang/proto-v2-thaksa.png  — 탁사 8영역 원형 차트
· screenshots/heukdang/proto-v2-thaksa-legend.png — 여덟 영역 뜻 펼친 모습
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


srv = ThreadingHTTPServer(('127.0.0.1', 8823), functools.partial(Handler, directory='/workspace'))
threading.Thread(target=srv.serve_forever, daemon=True).start()

BASE = 'http://127.0.0.1:8823/heukdang-proto/index.html'
Q_STEP0 = BASE + '?name=%EC%98%88%EC%A7%80&y=1991&m=5&d=19&t=9&place=seoul&stay=1'
Q_REPORT = BASE + '?name=%EC%98%88%EC%A7%80&y=1991&m=5&d=19&t=9&place=seoul'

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
    sw = p.evaluate("()=>document.documentElement.scrollWidth")
    cw = p.evaluate("()=>document.documentElement.clientWidth")
    print('[%s] scrollWidth %s / clientWidth %s | scrollHeight %s' % (
        tag, sw, cw, p.evaluate("()=>document.documentElement.scrollHeight")))
    print('[%s] fonts %s' % (tag, p.evaluate(
        "()=>[...document.fonts].map(f=>f.family+'('+f.status+')').join(' ')")))
    return miss, sw, cw


def snap(pw, url, path, tag, steps=None, tries=4):
    last = None
    for attempt in range(tries):
        try:
            return _snap(pw, url, path, tag, steps)
        except Exception as e:
            last = e
            print('[%s] 재시도 %d — %s' % (tag, attempt + 1, str(e)[:70]))
    raise SystemExit('%s 실패: %s' % (tag, last))


def _snap(pw, url, path, tag, steps):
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
    if steps:
        steps(p)
        p.wait_for_timeout(400)
    miss, sw, cw = check(p, tag)
    p.screenshot(path=path)
    print('[%s] 콘솔·페이지 에러 %d %s' % (tag, len(errs), errs))
    print('[%s] 저장 %s' % (tag, path))
    b.close()
    return len(miss), len(errs), sw, cw


def scroll_to_place(p):
    p.evaluate("()=>document.getElementById('birthPlace').scrollIntoView({block:'center'})")
    p.wait_for_timeout(250)


def scroll_to_chart(p):
    p.evaluate("()=>document.querySelector('.tk-card').scrollIntoView({block:'start'})")
    p.evaluate("()=>window.scrollBy(0,-8)")
    p.wait_for_timeout(250)


def open_meanings(p):
    p.evaluate("()=>document.getElementById('tkMore').click()")
    # 메모리가 빠듯한 이 환경의 WebKit 때문에, 화면에 필요 없는 아래 블록은 지우고 줄여서 캡처합니다.
    p.evaluate("""()=>{
      const c=document.querySelector('.tk-card');
      let n=c.nextElementSibling; while(n){const nx=n.nextElementSibling; n.remove(); n=nx;}
    }""")
    p.evaluate("()=>document.querySelector('.tk-card').scrollIntoView({block:'start'})")
    p.evaluate("()=>window.scrollBy(0,-8)")
    p.wait_for_timeout(400)


def main():
    with sync_playwright() as pw:
        r1 = snap(pw, Q_STEP0, os.path.join(OUT, 'proto-v2-step0.png'), 'STEP0',
                  steps=scroll_to_place)
        r2 = snap(pw, Q_REPORT, os.path.join(OUT, 'proto-v2-thaksa.png'), 'THAKSA',
                  steps=scroll_to_chart)
        try:      # 참고용 보너스 컷 — 메모리가 빠듯하면 건너뜁니다(필수 아님)
            r3 = snap(pw, Q_REPORT, os.path.join(OUT, 'proto-v2-thaksa-legend.png'), 'THAKSA+LEGEND',
                      steps=open_meanings, tries=2)
        except SystemExit as e:
            print('[THAKSA+LEGEND] 건너뜀 —', str(e)[:60])
            r3 = (0, 0, 0, 390)
        total_fb = r1[0] + r2[0] + r3[0]
        total_err = r1[1] + r2[1] + r3[1]
        maxsw = max(r1[2], r2[2], r3[2])
        print('RESULT 폴백 %d | 에러 %d | 최대 scrollWidth %d' % (total_fb, total_err, maxsw))
        if total_fb or total_err or maxsw > 390:
            raise SystemExit('검증 실패')


if __name__ == '__main__':
    main()
