# Kleine Bilder für die 3D-Räume: gerahmte Projektfotos, Fluchtwegschild, Bildschirminhalte
# Aufruf: python quellen/beiwerk.py AUSGABEORDNER opitz-entwurf
import sys, os, math
from PIL import Image, ImageDraw
aus, seite = sys.argv[1:3]
for n, f, (b, h) in ((1, 'physium-leipzig1', (470, 650)), (2, 'irlbach2', (470, 650)), (3, 'burg-lauenstein1', (900, 620))):
    d = os.path.join(seite, 'img', f+'.webp')
    if not os.path.exists(d): print('fehlt', d, sorted(x for x in os.listdir(os.path.join(seite, 'img')))[:60]); continue
    i = Image.open(d).convert('RGB'); s = max(b/i.width, h/i.height); i = i.resize((math.ceil(i.width*s), math.ceil(i.height*s)), Image.LANCZOS); x, y = (i.width-b)//2, (i.height-h)//2; i.crop((x, y, x+b, y+h)).save(os.path.join(aus, f'foto{n}.jpg'), quality=94)

# Fluchtweg: laufende Figur, Pfeil, Tür
g = Image.new('RGB', (1520, 720), '#00803a'); d = ImageDraw.Draw(g); w = '#ffffff'
def linie(p, b):
    d.line(p, fill=w, width=b, joint='curve')
    for x, y in p: d.ellipse((x-b/2, y-b/2, x+b/2, y+b/2), fill=w)
d.rectangle((1010, 90, 1400, 630), fill=w); d.rectangle((1050, 130, 1360, 630), fill='#00803a')
d.ellipse((795, 88, 905, 198), fill=w); linie([(800, 250), (740, 420)], 110); linie([(745, 430), (850, 500), (835, 630)], 62); linie([(735, 430), (660, 540), (540, 545)], 62); linie([(815, 245), (905, 330), (990, 300)], 44); linie([(785, 245), (670, 270), (625, 370)], 44)
d.polygon([(90, 360), (270, 190), (270, 295), (470, 295), (470, 425), (270, 425), (270, 530)], fill=w); g.resize((760, 360), Image.LANCZOS).save(os.path.join(aus, 'notausgang.png'))

# Bildschirm 1: Grundriss, Bildschirm 2: Bauablaufplan
for n in (1, 2):
    i = Image.new('RGB', (1340, 750), '#f2f3f5'); d = ImageDraw.Draw(i); d.rectangle((0, 0, 1340, 44), fill='#23303b'); [d.ellipse((20+k*26, 15, 34+k*26, 29), fill=c) for k, c in enumerate(('#e8480a', '#c9ccd0', '#c9ccd0'))]; d.rectangle((0, 44, 190, 750), fill='#e3e6ea'); [d.rounded_rectangle((20, 74+k*44, 120+(k*37) % 50, 88+k*44), 6, fill='#aeb6bf' if k != 2 else '#e8480a') for k in range(9)]
    if n == 1:
        c = '#2a3945'; W = [(270, 110, 1260, 690)]; d.rectangle(W[0], outline=c, width=12)
        for q in ((620, 110, 620, 400), (620, 480, 620, 690), (270, 400, 480, 400), (560, 400, 900, 400), (980, 400, 1260, 400), (930, 400, 930, 690)): d.line(q, fill=c, width=9)
        for x, y, a0, a1 in ((480, 400, 0, 90), (900, 400, 0, 90)): d.arc((x-80, y-80, x+80, y+80), a0, a1, fill='#7d8a95', width=3)
        d.rectangle((640, 130, 1240, 385), fill='#f7d9cc'); d.rectangle((310, 150, 420, 210), outline='#7d8a95', width=3); d.rectangle((310, 560, 560, 650), outline='#7d8a95', width=3); d.line((270, 80, 1260, 80), fill='#e8480a', width=3); [d.line((x, 70, x, 90), fill='#e8480a', width=3) for x in (270, 620, 1260)]
    else:
        [d.line((220, 90+k*58, 1320, 90+k*58), fill='#d5dade', width=2) for k in range(12)]; [d.line((420+k*90, 60, 420+k*90, 730), fill='#e1e5e8', width=2) for k in range(11)]
        for k, (a, b, c) in enumerate(((0, 2.2, '#8a98a5'), (1.6, 4, '#17466d'), (3.2, 5.5, '#17466d'), (5, 6.4, '#e8480a'), (6, 7.6, '#5f8f86'), (7.2, 8.6, '#c7a25a'), (8.4, 9.6, '#8a98a5'))): d.rounded_rectangle((420+a*90, 106+k*58, 420+b*90, 134+k*58), 8, fill=c); d.rounded_rectangle((232, 112+k*58, 340+(k*31) % 50, 126+k*58), 5, fill='#8f9aa4')
    i.save(os.path.join(aus, f'schirm{n}.png'))
print('fertig')
