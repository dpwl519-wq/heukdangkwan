#!/usr/bin/env python3
"""흑당관 프로토타입 — 고운돋움(Gowun Dodum) 서브셋 내장.

- 문서 전체(HTML+CSS+JS 문자열)에 등장하는 모든 글자를 빠짐없이 수집
- 이름 입력 대비 KS X 1001 상용 한글 2,350자도 함께 포함
- 고운돋움에 없는 한자(黑堂館·羅睺·太陽 등)만 Noto Sans KR 서브셋으로 보충
- 결과를 base64 data URI @font-face 로 FONTS:START~END 사이에 주입
"""
import base64, os, re, subprocess, sys, tempfile
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
HTML = os.path.join(ROOT, 'index.html')
GOWUN = '/workspace/work/fontfix/GowunDodum-Regular.ttf'
NOTO = '/workspace/.fonts/NotoSansKR[wght].ttf'


def ks1001_hangul():
    out = []
    for b1 in range(0xB0, 0xC9):
        for b2 in range(0xA1, 0xFF):
            try:
                out.append(bytes([b1, b2]).decode('euc-kr'))
            except Exception:
                pass
    assert len(out) == 2350, len(out)
    return ''.join(out)


def chars_of(path):
    s = open(path, encoding='utf-8').read()
    s = re.sub(r'base64,[A-Za-z0-9+/=]+', '', s)
    return {ord(c) for c in s if ord(c) >= 0x20}


def cmap_of(font_path):
    return {int(k) for k in TTFont(font_path).getBestCmap().keys()}


def subset(src, chars, out):
    with tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False, encoding='utf-8') as t:
        t.write(''.join(chr(c) for c in sorted(chars)))
        txt = t.name
    subprocess.run([sys.executable, '-m', 'fontTools.subset', src,
                    '--text-file=' + txt, '--flavor=woff2', '--output-file=' + out,
                    '--layout-features=*', '--no-hinting', '--desubroutinize',
                    '--name-IDs=*'], check=True)
    os.unlink(txt)
    return cmap_of(out)


def unicode_range(cps):
    cps = sorted(cps)
    out, start, prev = [], None, None
    for c in cps:
        if start is None:
            start = prev = c
            continue
        if c == prev + 1:
            prev = c
            continue
        out.append((start, prev)); start = prev = c
    if start is not None:
        out.append((start, prev))
    return ','.join('U+%04X' % a if a == b else 'U+%04X-%04X' % (a, b) for a, b in out)


def face(family, weight, path, cps):
    b64 = base64.b64encode(open(path, 'rb').read()).decode()
    return ("  @font-face{font-family:'%s';font-style:normal;font-weight:%d;font-display:block;"
            "unicode-range:%s;src:url(data:font/woff2;base64,%s)}\n") % (family, weight, unicode_range(cps), b64)


def main():
    chars = chars_of(HTML)
    print('문서 글자 수:', len(chars))

    ks = {ord(c) for c in ks1001_hangul()}
    chars |= ks
    print('KS X 1001 추가 후:', len(chars))

    wcm, ncm = cmap_of(GOWUN), cmap_of(NOTO)
    gowun_chars = chars & wcm
    rest = chars - wcm
    print('고운돋움', len(gowun_chars), '/ 보충', len(rest), ''.join(chr(c) for c in sorted(rest)))

    dyn = os.path.join(HERE, 'dyn')
    os.makedirs(dyn, exist_ok=True)
    w400 = subset(GOWUN, gowun_chars, os.path.join(dyn, 'gowun-400.woff2'))

    for w in (400, 700):
        inst = os.path.join(dyn, 'noto-%d.ttf' % w)
        subprocess.run([sys.executable, '-m', 'fontTools.varLib.instancer', NOTO,
                        'wght=%d' % w, '-o', inst], check=True, capture_output=True)
    n400 = subset(os.path.join(dyn, 'noto-400.ttf'), rest & ncm, os.path.join(dyn, 'hanja-400.woff2'))
    n700 = subset(os.path.join(dyn, 'noto-700.ttf'), rest & ncm, os.path.join(dyn, 'hanja-700.woff2'))

    missing = chars - w400 - n400
    if missing:
        raise SystemExit('커버리지 100% 실패: ' + ''.join(chr(c) for c in sorted(missing)))

    css = (
        "  /* 고운돋움(Gowun Dodum) 한 서체로 제목·본문 통일 — 문서 전체 글자 + KS X 1001 상용 한글 2,350자를 담은\n"
        "     서브셋을 내장(오프라인·이름 입력 대비). 고운돋움에 없는 한자(黑堂館·太陽 등)만 'Heukdang Hanja'로 보충합니다. */\n"
        + face('Gowun Dodum', 400, os.path.join(dyn, 'gowun-400.woff2'), w400)
        + face('Heukdang Hanja', 700, os.path.join(dyn, 'hanja-700.woff2'), n700)
        + face('Heukdang Hanja', 400, os.path.join(dyn, 'hanja-400.woff2'), n400)
    )

    html = open(HTML, encoding='utf-8').read()
    a = html.index('  /* FONTS:START')
    b = html.index('  /* FONTS:END */') + len('  /* FONTS:END */')
    head = '  /* FONTS:START — 아래 @font-face 는 .work/build_fonts.py 가 문서 전체 글자를 모아 채웁니다. */\n'
    html = html[:a] + head + css + '  /* FONTS:END */' + html[b:]

    # 폰트 패밀리 변수에 보충 서체 연결
    html = html.replace('--hand:"Gowun Dodum",sans-serif;', '--hand:"Gowun Dodum","Heukdang Hanja",sans-serif;')
    html = html.replace('--sans:"Gowun Dodum",sans-serif;', '--sans:"Gowun Dodum","Heukdang Hanja",sans-serif;')
    open(HTML, 'w', encoding='utf-8').write(html)
    print('커버 글자', len(w400 | n400), '/', len(chars), '| html', len(html.encode()), 'bytes')


if __name__ == '__main__':
    main()
