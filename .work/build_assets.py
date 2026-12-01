#!/usr/bin/env python3
"""흑당관 프로토타입 — 이미지 자산(WebP) 생성 + HTML 인라인 주입.

- 메인 일러스트: 하단 '흑당이' 파란 띠와 '점성술사 흑당이' 캡션을 잘라낸 크롭(탁자 앞면에서 절단)
- 얼굴 배지: 머리 클로즈업 사각 크롭 + 밝기 보정 + 원형 비네트
"""
import base64, os
from PIL import Image, ImageEnhance, ImageFilter, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = '/workspace/attachments/2026-12-01/IMG_9948-9c969284feca45e1b29c3db15a28910d.jpg'
ASSETS = os.path.join(ROOT, 'assets')
HTML = os.path.join(ROOT, 'index.html')

os.makedirs(ASSETS, exist_ok=True)
im = Image.open(SRC).convert('RGB')

# 1) 메인 일러스트 — 파란 띠(y≈818~900)와 캡션(y≈918~958) 위, 탁자 앞면 시작선에서 자름
main = im.crop((26, 26, 978, 798)).resize((952, 772), Image.LANCZOS)
main_path = os.path.join(ASSETS, 'heukdang-main.webp')
main.save(main_path, 'WEBP', quality=86, method=6)

# 2) 얼굴 클로즈업 — 원형 배지용
face = im.crop((300, 110, 760, 570)).resize((400, 400), Image.LANCZOS)
face = ImageEnhance.Brightness(face).enhance(1.30)
face = ImageEnhance.Contrast(face).enhance(1.06)
face = ImageEnhance.Color(face).enhance(1.08)
vig = Image.new('L', (400, 400), 0)
ImageDraw.Draw(vig).ellipse((-30, -30, 430, 430), fill=255)
vig = vig.filter(ImageFilter.GaussianBlur(22))
face = Image.composite(face, Image.new('RGB', (400, 400), (24, 26, 42)), vig)
face_path = os.path.join(ASSETS, 'heukdang-face.webp')
face.save(face_path, 'WEBP', quality=90, method=6)


def b64(path, mime='image/webp'):
    return 'data:%s;base64,%s' % (mime, base64.b64encode(open(path, 'rb').read()).decode())


block = ('<!-- ASSETS:START — 흑당이 얼굴·메인 일러스트(WebP base64)는 .work/build_assets.py 가 넣습니다. -->\n'
         '<script>\n'
         'const ART_DATA = "%s";\n'
         'const FACE_DATA = "%s";\n'
         '</script>\n'
         '<!-- ASSETS:END -->') % (b64(main_path), b64(face_path))

html = open(HTML, encoding='utf-8').read()
a = html.index('<!-- ASSETS:START')
b = html.index('<!-- ASSETS:END -->') + len('<!-- ASSETS:END -->')
html = html[:a] + block + html[b:]
open(HTML, 'w', encoding='utf-8').write(html)
print('main', os.path.getsize(main_path), 'face', os.path.getsize(face_path),
      'html', len(html.encode()))
