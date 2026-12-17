import json, re
import numpy as np
from PIL import Image
lin = lambda c: np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)
L = lambda c: (lin(np.asarray(c, float)/255)*[.2126, .7152, .0722]).sum(-1)
seen, n = {}, 0
for j in json.load(open('kontrast.json', encoding='utf8')):
    I = np.asarray(Image.open(j['f']).convert('RGB'), float)
    for t, x, y, w, h, c, fs, fw in j['T']:
        z = [float(v) for v in re.findall(r'[\d.]+', c)]
        if c.startswith('color('): z = [v*255 for v in z[:3]]+z[3:]
        a = z[3] if len(z) > 3 else 1
        B = I[int(y):int(y+h)+1, int(x):int(x+w)+1].reshape(-1, 3)
        if not len(B): continue
        F = np.array(z[:3])*a+B*(1-a); lf, lb = L(F), L(B); k = np.quantile((np.maximum(lf, lb)+.05)/(np.minimum(lf, lb)+.05), .05)
        soll = 3 if fs >= 24 or (fs >= 18.66 and fw >= 700) else 4.5; n += 1
        if k < soll and (t not in seen or k < seen[t][0]): seen[t] = (round(float(k), 2), soll, j['n'], fs)
print(n, 'Texte gemessen,', len(seen), 'zu schwach')
for t, v in sorted(seen.items(), key=lambda e: e[1]): print(v, t)
