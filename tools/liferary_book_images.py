#!/usr/bin/env python3
"""라이프러리 주문 페이지용 책 그림 만들기 — 인쇄 파일에서 바로 (GPT 없이).

쓰는 법 (조판 끝에 한 줄):
  python3 tools/liferary_book_images.py 표지.pdf 띠지.pdf liferary/order/books/<책번호>

표지 PDF 가로 = 도련3 + 뒷날개90 + 뒤표지148 + 책등S + 앞표지148 + 앞날개90 + 도련3 (mm)
띠지 PDF 가로는 같고, 세로 = 도련3 + 띠지70 + 도련3. 책등 S 는 PDF 너비에서 계산한다.

만드는 것 (주문 페이지가 그대로 읽는다):
  front.jpg back.jpg spine.jpg fflap.jpg  — 띠지를 두른 입체 책의 낯
  stack.jpg                               — 열두 권을 쌓은 책 탑 (출판기념회 장면)
끝에 liferary_books 에 넣을 spine_mm 값을 알려 준다.
"""
import sys, os, random
import fitz  # pip install pymupdf
from PIL import Image, ImageDraw, ImageFilter

PX = 6.2          # mm 당 픽셀 (앞표지 148mm → 약 918px)
B, FL, W, H, BH = 3, 90, 148, 210, 70

def render(pdf):
    pg = fitz.open(pdf)[0]
    wmm = pg.rect.width / 72 * 25.4
    pix = pg.get_pixmap(matrix=fitz.Matrix(PX * 25.4 / 72, PX * 25.4 / 72), colorspace=fitz.csRGB, alpha=False)
    return Image.frombytes('RGB', (pix.width, pix.height), pix.samples), wmm

def crop(im, x, y, w, h):
    return im.crop((round(x * PX), round(y * PX), round((x + w) * PX), round((y + h) * PX)))

def main(cover_pdf, band_pdf, out):
    os.makedirs(out, exist_ok=True)
    cov, wmm = render(cover_pdf)
    band, _ = render(band_pdf)
    S = round(wmm - 2 * B - 2 * FL - 2 * W, 1)
    X = {'bflap': B, 'back': B + FL, 'spine': B + FL + W, 'front': B + FL + W + S, 'fflap': B + FL + W + S + W}
    Wd = {'bflap': FL, 'back': W, 'spine': S, 'front': W, 'fflap': FL}
    faces = {}
    for k in ('front', 'back', 'spine', 'fflap'):
        f = crop(cov, X[k], B, Wd[k], H)
        f.paste(crop(band, X[k], B, Wd[k], BH), (0, round((H - BH) * PX)))   # 띠지는 아래 70mm 를 감싼다
        faces[k] = f
        f.save(os.path.join(out, k + '.jpg'), quality=86, optimize=True)

    # 책 탑: 책등이 보이게 눕힌 열두 권
    sp = faces['spine'].rotate(90, expand=True)              # 앞표지가 위로 오게 눕힘 (실제 책 탑처럼 책머리가 왼쪽)
    sp = sp.resize((int(sp.width * 0.55), int(sp.height * 0.55)))
    n, gap = 12, 2
    rnd = random.Random(7)
    pad = 60
    Wc, Hc = sp.width + pad * 2 + 30, sp.height * n + gap * n + pad * 2
    can = Image.new('RGB', (Wc, Hc), (242, 238, 231))
    sh = Image.new('L', (Wc, Hc), 0)
    ImageDraw.Draw(sh).ellipse((pad - 20, Hc - pad - 18, Wc - pad + 20, Hc - pad + 26), fill=120)
    can.paste((60, 52, 44), (0, 0), sh.filter(ImageFilter.GaussianBlur(18)))
    y = Hc - pad - sp.height
    for i in range(n):
        x = pad + rnd.randint(0, 30)
        can.paste(sp, (x, y))
        ImageDraw.Draw(can).line((x, y + sp.height - 1, x + sp.width, y + sp.height - 1), fill=(200, 194, 182))
        y -= sp.height + gap
    can.save(os.path.join(out, 'stack.jpg'), quality=86, optimize=True)
    print(f'완료: {out}  (책등 {S}mm)')
    print(f"liferary_books: update public.liferary_books set spine_mm={S} where code='{os.path.basename(out.rstrip('/'))}';")

if __name__ == '__main__':
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
