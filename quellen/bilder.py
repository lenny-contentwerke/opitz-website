# Macht aus den Renderings (raum.py) die Dateien der Seite. Aufruf: python quellen/bilder.py RENDERORDNER opitz-entwurf
import sys, os, json
from PIL import Image, ImageFilter
import numpy as np
R, O = sys.argv[1], sys.argv[2]+'/raum'; os.makedirs(O, exist_ok=True)
W, H = 1920, 1200
def lade(n, g=(W, H)):
    for q in (n, ) : p = f'{R}/{q}.png'
    if not os.path.exists(p): return None
    im = Image.open(p).convert('RGB'); return im if g is None or im.size == g else im.resize(g, Image.LANCZOS)
G = json.load(open(f'{R}/geo.json')); G['lage'] = {}; da = []
for f, g in (('quer', (W, H)), ('hoch', (1000, 1780))):
    for i in range(8):
        im = lade(f'A_{f}_{i}', g)
        if im: im.save(f'{O}/{f}{i}.webp', quality=80, method=6); da.append(f'{f}{i}')
M, EB = {}, {}
for i, ks in enumerate(('tmb', 'fap', 's')):
    im = lade(f'B_maske{i}')
    if im: M.update({k: np.asarray(im)[..., j].astype(np.float32)/255 for j, k in enumerate(ks)})
def ausschnitt(a):
    y, x = np.where(a > .02); return int(x.min()), int(y.min()), int(x.max())+1, int(y.max())+1
def rgba(rgb, a, box, n, q=80):
    x0, y0, x1, y1 = box; A = np.dstack([rgb, np.round(a*255)])[y0:y1, x0:x1].clip(0, 255).astype(np.uint8)
    Image.fromarray(A, 'RGBA').save(f'{O}/{n}.webp', quality=q, alpha_quality=92, method=6)
for z in ('tag', 'abend'):
    roh, fertig = lade(f'B_roh_{z}'), lade(f'B_fertig_{z}')
    if roh: roh.save(f'{O}/roh_{z}.webp', quality=80, method=6)
    if not fertig: continue
    fertig.save(f'{O}/fertig_{z}.webp', quality=80, method=6); F = np.asarray(fertig).astype(np.float32)
    for k, a in M.items():
        b = ausschnitt(a); G['lage'][k] = b
        # Kante 1 px ausweiten, damit zwischen den Ebenen keine Haarlinie bleibt
        a2 = np.asarray(Image.fromarray((a*255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))).astype(np.float32)/255
        X = F
        if k == 'm' and 's' in M: # unter dem Fluchtwegschild weiterstreichen, falls Brandschutz nicht gewählt ist
            y, x = np.where(M['s'][:440] > .02); u, v, l, r = y.min()-3, y.max()+4, x.min()-5, x.max()+6; t = np.linspace(0, 1, r-l)[None, :, None]; X = F.copy(); a2 = a2.copy()
            X[u:v, l:r] = F[u:v, l-3:l].mean(1)[:, None]*(1-t)+F[u:v, r:r+3].mean(1)[:, None]*t; a2[u:v, l:r] = 1
        rgba(X, a2, b, f'{k}_{z}')
    for i in range(7):
        m, mm = lade(f'B_m{i}_{z}'), lade(f'B_mm{i}')
        if not m or not mm: continue
        X = np.asarray(m).astype(np.float32); a = np.asarray(mm)[..., 0].astype(np.float32)/255
        g = np.zeros_like(a); x0, x1, y0, y1 = int(.3*W)+3, int(.95*W)-3, int(.32*H)+3, int(.88*H)-3; g[y0:y1, x0:x1] = 1
        yy, xx = np.mgrid[0:H, 0:W]; weich = np.clip(np.minimum.reduce([xx-x0, x1-xx, yy-y0, y1-yy])/60, 0, 1)  # Schatten laufen zum Rand des Ausschnitts weich aus
        v = np.asarray(Image.fromarray((X.mean(2)).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))).astype(np.float32)+4; n = np.asarray(Image.fromarray((F.mean(2)).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))).astype(np.float32)+4
        s = (np.clip(1-v/n-.06, 0, 1)*1.06)*g*weich*(1-M['f'])*(1-M['p'])*(1-M['s']); ges = np.maximum(a*g, s*(1-a)); farbe = X*(a/np.maximum(ges, 1e-3)).clip(0, 1)[..., None]
        if z == 'abend': # Schein der Lampen auf Wand und Boden mitnehmen
            U = np.dstack([np.asarray(Image.fromarray(q.astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))).astype(np.float32) for q in (X*(1-a[..., None])+F*a[..., None]).transpose(2, 0, 1)]); V = np.dstack([np.asarray(Image.fromarray(q.astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))).astype(np.float32) for q in F.transpose(2, 0, 1)])
            h = ((U-V)/(256-V)).max(2); h = np.clip(h-.025, 0, .9)*g*weich*(1-a)*(1-M['p'])*(ges < .04); C = V+(U-V)/np.maximum(h+.025, 1e-3)[..., None]; farbe = np.where((h > 0)[..., None], C, farbe); ges = np.maximum(ges, h)
        EB.setdefault(i, {})[z] = (farbe, ges*g)
for i, E in EB.items(): # Tag und Abend teilen sich einen Ausschnitt, damit kein Lichtschein abgeschnitten wird
    b = G['lage'][f'm{i}'] = ausschnitt(np.maximum.reduce([a for _, a in E.values()]))
    for z, (farbe, a) in E.items(): rgba(farbe, np.where(a < .008, 0, a), b, f'm{i}_{z}', 82)
for n in ('rolle', 'kelle'):
    p = f'{R}/S_{n}.png'
    if os.path.exists(p): im = Image.open(p); b = im.getbbox(); im = im.crop(b); im.save(f'{O}/{n}.webp', quality=88, method=6); G['lage'][n] = im.size
open(f'{O}/geo.js', 'w').write('window.GEO='+json.dumps(G, separators=(',', ':')))
t = sum(os.path.getsize(f'{O}/{x}') for x in os.listdir(O)); print(len(os.listdir(O)), 'Dateien', t//1024, 'KB', {k: v for k, v in G['lage'].items()})
