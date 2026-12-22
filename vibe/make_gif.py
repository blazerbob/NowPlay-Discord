# -*- coding: utf-8 -*-
"""Генератор анимированной GIF «своего статуса» для Nowcast.

Тёмный вайб-код: мятный дождь из символов, неоновая надпись CODE / SLEEP / REPEAT,
медленная пульсация фона. Квадрат 480x480, 36 кадров, 45 мс -> ~1.6 c цикл.
Лимиты Nowcast (GifImage.cs): <=2 МиБ, <=512x512, <=200 кадров, <=40 млн пикселей.
"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import random, os, math
import numpy as np

W = H = 480
N_FRAMES = 36
FRAME_MS = 45
SIZE = 512

FONT_DIR = r"C:\Windows\Fonts"
COLS = "01{}<>/\\[]=+-*#$%&@;:return;sleep(1);def main():"
CHARS = "01{}[]<>/\\=+-*#$%&@;:"

random.seed(42)

# Колонки «кода»: x, скорость (px/кадр), высота и яркость
COLS_X = [random.randint(0, W) for _ in range(46)]


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


f_title = font("consolab.ttf", 58)
f_small = font("consola.ttf", 15)
f_drop = font("consola.ttf", 15)


def make_bg(phase, frame):
    """Тёмный градиент + пульсирующее фиолетово-синее свечение по центру."""
    import numpy as np
    import numpy as np
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # базовый вертикальный градиент: почти чёрный сверху -> чуть светлее снизу
    base = 6.0 + 10.0 * (yy / H)
    img = np.zeros((H, W, 3), dtype=np.float32)
    img[..., 0] = base * 0.9
    img[..., 1] = base * 0.95
    img[..., 2] = base * 1.25

    # два мягких «неоновых» пятна, пульсирующих в противофазе
    pulse = 0.5 + 0.5 * np.sin(phase)
    cx1, cy1 = W * 0.28, H * 0.30
    cx2, cy2 = W * 0.74, H * 0.70
    d1 = ((xx - cx1) ** 2 + (yy - cy1) ** 2) / (W * 0.42) ** 2
    d2 = ((xx - cx2) ** 2 + (yy - cy2) ** 2) / (W * 0.40) ** 2
    g1 = np.exp(-d1 * 2.2) * (0.55 + 0.35 * pulse)
    g2 = np.exp(-d2 * 2.0) * (0.55 + 0.35 * (1.0 - pulse))
    img[..., 0] += g1 * 46 + g2 * 18
    img[..., 1] += g1 * 18 + g2 * 38
    img[..., 2] += g1 * 72 + g2 * 64

    # лёгкая виньетка по краям
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    vig = np.clip(1.0 - 0.35 * r ** 2, 0.55, 1.0)
    img *= vig[..., None]
    return np.clip(img, 0, 255).astype(np.uint8)


def draw_rain(draw, frame):
    """Столбцы символов, ползущие вниз; хвост затухает."""
    for i, x in enumerate(COLS_X):
        speed = 2 + (i % 5)          # 2..6 px/кадр
        length = 10 + (i % 7)        # символов в хвосте
        y0 = (frame * speed + i * 37) % (H + length * 18) - length * 18
        for k in range(length):
            y = y0 - k * 18
            if y < -20 or y > H + 20:
                continue
            ch = random.choice(CHARS) if (k == 0 or random.random() < 0.25) else CHARS[(i * 7 + k * 3 + frame) % len(CHARS)]
            alpha = 255 if k == 0 else max(18, 150 - k * 14)
            color = (150, 255, 235) if k == 0 else (60, 190, 170)
            draw.text((x, y), ch, font=f_drop, fill=color + (alpha,))


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    frames = []

    for f in range(N_FRAMES):
        phase = 2.0 * 3.14159265 * f / N_FRAMES
        bg = make_bg(phase, f)

        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)

        # дождь кода
        draw_rain(d, f)

        # неоновая надпись
        lines = [("CODE", 120), ("SLEEP", 196), ("REPEAT", 272)]
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        for text, y in lines:
            w = d.textlength(text, font=f_title)
            x = (W - w) / 2
            # мягкий неон: белый текст + светящийся слой под ним
            gd.text((x, y), text, font=f_title, fill=(90, 235, 255, 255))
        glow = glow.filter(ImageFilter.GaussianBlur(10))

        # пульс яркости текста 0.85..1.0
        k = 0.85 + 0.15 * (0.5 + 0.5 * (1 + __import__("math").sin(phase * 2)))
        base = np.asarray(Image.fromarray(bg).convert("RGB")).astype(np.float32)
        gl = np.asarray(glow).astype(np.float32)
        base = np.clip(base + gl[..., :3] * 0.9 * k, 0, 255)

        frame_img = Image.fromarray(base.astype(np.uint8)).convert("RGBA")
        # полупрозрачный слой дождя
        frame_img = Image.alpha_composite(frame_img, layer)

        # сама надпись (чёткая)
        d2 = ImageDraw.Draw(frame_img)
        for text, y in lines:
            w = d2.textlength(text, font=f_title)
            x = (W - w) / 2
            d2.text((x, y), text, font=f_title, fill=(255, 255, 255, 255))

        # подпись снизу
        cap = "vibe coding"
        cw = d2.textlength(cap, font=f_small)
        d2.text(((W - cw) / 2, 388), cap, font=f_small, fill=(150, 235, 235, 200))

        frames.append(frame_img.convert("RGB").resize((SIZE, SIZE), Image.LANCZOS))

    # палитра по суммарной выборке кадров, чтобы не «плыли» цвета
    sample = Image.new("RGB", (SIZE * 4, SIZE))
    for i in range(4):
        sample.paste(frames[i * (N_FRAMES // 4)], (i * SIZE, 0))
    pal = sample.quantize(colors=200, method=Image.MEDIANCUT, dither=Image.NONE)

    out = [fr.quantize(palette=pal, dither=Image.NONE) for fr in frames]
    gif_path = os.path.join(out_dir, "vibe-code-sleep-repeat.gif")
    out[0].save(gif_path, save_all=True, append_images=out[1:],
                duration=FRAME_MS, loop=0, optimize=True, disposal=1)
    print("saved", gif_path, os.path.getsize(gif_path), "bytes")

    # постер (первый кадр как PNG 512) — пригодится посмотреть
    frames[0].save(os.path.join(out_dir, "poster.png"))


if __name__ == "__main__":
    main()
