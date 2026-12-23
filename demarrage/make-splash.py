#!/usr/bin/env python3
# Genere splash.bmp (BMP 24 bits, 1024x576) : logo original GEI1089.
# Usage : python3 make-splash.py   (necessite python3-pil)
import math
from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 576
BG, PANEL = (9, 22, 46), (16, 36, 72)
CYAN, AMBER, GREEN, RED, WHITE, GREY = (61, 220, 255), (255, 176, 0), (80, 230, 140), (255, 90, 90), (240, 246, 255), (140, 160, 190)

def font(name, size):
    for base in ("/usr/share/fonts/truetype/dejavu/", "/usr/share/fonts/truetype/liberation/"):
        try:
            return ImageFont.truetype(base + name, size)
        except OSError:
            pass
    return ImageFont.load_default()

img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)

# fond : fine grille de circuit imprime
for x in range(0, W, 32):
    d.line([(x, 0), (x, H)], fill=(12, 28, 58))
for y in range(0, H, 32):
    d.line([(0, y), (W, y)], fill=(12, 28, 58))

# puce centrale (a gauche)
cx, cy, s = 250, 250, 150
d.rounded_rectangle([cx - s, cy - s, cx + s, cy + s], 24, fill=PANEL, outline=CYAN, width=5)
for i in range(-3, 4):                      # broches
    p = i * 36
    d.rectangle([cx + p - 8, cy - s - 30, cx + p + 8, cy - s], fill=AMBER)
    d.rectangle([cx + p - 8, cy + s, cx + p + 8, cy + s + 30], fill=AMBER)
    d.rectangle([cx - s - 30, cy + p - 8, cx - s, cy + p + 8], fill=AMBER)
    d.rectangle([cx + s, cy + p - 8, cx + s + 30, cy + p + 8], fill=AMBER)
d.ellipse([cx - s + 18, cy - s + 18, cx - s + 38, cy - s + 38], outline=CYAN, width=3)  # repere pin 1

# trois axes du gyroscope : sinus decales (X, Y, Z) dans la puce
for k, col in enumerate((RED, GREEN, CYAN)):
    pts = []
    for t in range(-s + 25, s - 24, 3):
        a = (t + s) / (2 * s) * 4 * math.pi
        pts.append((cx + t, cy + (k - 1) * 46 + 26 * math.sin(a + k * 1.1)))
    d.line(pts, fill=col, width=5, joint="curve")

# LED qui "chenille" (rouge puis verte) sous la puce
for i, (col, dim) in enumerate(((RED, (90, 30, 30)), (GREEN, (20, 80, 50)))):
    x = cx - 40 + i * 80
    d.ellipse([x - 20, 455, x + 20, 495], fill=col if i == 0 else dim, outline=WHITE, width=2)

# textes
f_big, f_mid, f_sm, f_name = (font("DejaVuSans-Bold.ttf", 76), font("DejaVuSans-Bold.ttf", 28),
                              font("DejaVuSans.ttf", 24), font("DejaVuSans-Bold.ttf", 38))
tx = 520
d.text((tx, 130), "GEI1089", font=f_big, fill=WHITE)
d.text((tx, 225), "Plateforme Linux embarquée", font=f_mid, fill=CYAN)
d.text((tx, 275), "Raspberry Pi 5  ·  U-Boot  ·  Buildroot", font=f_sm, fill=GREY)
d.text((tx, 310), "TFTP  ·  Device Tree  ·  IIO gyroscope", font=f_sm, fill=GREY)
d.line([(tx, 365), (W - 60, 365)], fill=AMBER, width=4)
d.text((tx, 385), "Équipe 29", font=f_sm, fill=AMBER)
d.text((tx, 418), "Samuel Kpetemey", font=f_name, fill=WHITE)
d.text((tx, 460), "Rayan Laoumer", font=f_name, fill=WHITE)
d.text((tx, 505), "UQTR · Projet 2026", font=f_sm, fill=GREY)

# --- touches perso : visage sur la puce + message d'attente ---
for ex in (cx - 45, cx + 45):
    d.ellipse([ex - 20, 120, ex + 20, 160], fill=WHITE, outline=CYAN, width=3)
    d.ellipse([ex - 4, 136, ex + 12, 152], fill=BG)
d.arc([cx - 55, 318, cx + 55, 378], 20, 160, fill=WHITE, width=6)
d.text((60, 540), "Patience : le Pi télécharge à 200 Ko/s, c'est fait maison !", font=f_sm, fill=AMBER)

img.save("splash.bmp", "BMP")          # PIL ecrit un BMP 24 bits non compresse
img.save("splash-apercu.png")
print("splash.bmp", img.size, img.mode)
