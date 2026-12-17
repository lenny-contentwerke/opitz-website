# Rendert die beiden Räume der Opitz-Seite mit Blender Cycles (pip-Modul bpy).
# Raum A = Empfang im Scroll-Teil, acht Bauzustände. Raum B = Rohbau im Formular, Schichten je Gewerk und Branche.
# Aufruf: python raum.py AUSGABEORDNER JOB [JOB ...]   Jobs: A:quer:0 ... A:hoch:7 | B:roh:tag | B:fertig:abend | B:m3:tag | B:maske | B:mm3 | geo
# Einheiten: Meter. x nach rechts, y in die Tiefe, z nach oben. Kameras schauen genau in +y (Einpunktperspektive).
import bpy, bmesh, sys, math, random, json, os
from mathutils import Vector, noise
from bpy_extras.object_utils import world_to_camera_view
OUT = os.path.abspath(sys.argv[1]); JOBS = sys.argv[2:]
SPP = int(os.environ.get('SPP', 72)); SK = float(os.environ.get('SK', 1))
HIER = os.path.dirname(os.path.abspath(__file__))
D, C = bpy.data, bpy.context
H = 3.0
# Fotomaterialien und Modelle von polyhaven.com (CC0). Ordner mit tex/, mod/, hdri/ über die Umgebungsvariable PH angeben
PH = os.environ.get('PH', os.path.join(HIER, 'ph'))
TEX = dict(oak_veneer_01=(1.83, (.36, .212, .099), .53), oak_veneer_05=(1.0, (.395, .256, .165), .493), painted_plaster_wall=(2.0, (.408, .367, .352), .919), brushed_concrete=(2.5, (.149, .127, .1), .784),
  concrete_wall_008=(2.71, (.266, .237, .162), .737), grey_plaster_03=(1.0, (.325, .25, .166), .589), red_brick=(1.4, (.277, .138, .086), .923), rough_linen=(.27, (.288, .412, .617), .718), poly_wool_herringbone=(.27, (.195, .182, .167), .861),
  caban=(.27, (.617, .133, .001), .811), leather_white=(.3, (.305, .291, .217), .617))  # Kantenlänge in Metern, mittlere Farbe (linear), mittlere Rauheit

# ---------------------------------------------------------------- Grundlagen
def neu():
    bpy.ops.wm.read_factory_settings(use_empty=True); M.clear()
    s = C.scene; s.render.engine = 'CYCLES'; c = s.cycles
    c.samples = SPP; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.use_adaptive_sampling = True; c.adaptive_threshold = .02
    c.max_bounces = 8; c.transparent_max_bounces = 48; c.diffuse_bounces = 5; c.glossy_bounces = 4; c.transmission_bounces = 6; c.sample_clamp_indirect = 6; c.caustics_reflective = c.caustics_refractive = False
    s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'
    s.view_settings.exposure = 1.0; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGB'; s.render.use_persistent_data = False; c.denoising_prefilter = 'ACCURATE'
    return s

def lin(h):
    h = h.lstrip('#'); f = lambda v: v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4
    return tuple(f(int(h[i:i+2], 16)/255) for i in (0, 2, 4)) + (1,)

class N:  # kleiner Helfer für Shader-Knoten
    def __init__(s, name):
        s.m = D.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.b = next(n for n in s.t.nodes if n.type == 'BSDF_PRINCIPLED')
    def n(s, typ, **kw):
        k = s.t.nodes.new('ShaderNode'+typ)
        for a, v in kw.items():
            if a.startswith('i_'): k.inputs[a[2:].replace('_', ' ')].default_value = v
            else: setattr(k, a, v)
        return k
    def l(s, a, b): s.t.links.new(a, b)
    def uv(s, sx=1, sy=1, ox=0, oy=0):
        a = s.n('TexCoord'); b = s.n('Mapping'); b.inputs['Scale'].default_value = (sx, sy, 1); b.inputs['Location'].default_value = (ox, oy, 0); s.l(a.outputs['UV'], b.inputs['Vector']); return b.outputs['Vector']
    def noise(s, v, scale, detail=6, rough=.6):
        k = s.n('TexNoise'); k.inputs['Scale'].default_value = scale; k.inputs['Detail'].default_value = detail; k.inputs['Roughness'].default_value = rough
        if v: s.l(v, k.inputs['Vector'])
        return k.outputs[0]
    def ramp(s, f, *st):
        k = s.n('ValToRGB'); e = k.color_ramp.elements
        while len(e) < len(st): e.new(.5)
        for x, (p, c) in zip(e, st): x.position = p; x.color = lin(c)
        s.l(f, k.inputs[0]); return k.outputs[0]
    def bump(s, h, st=.3, dist=.01):
        k = s.n('Bump'); k.inputs['Strength'].default_value = st; k.inputs['Distance'].default_value = dist; s.l(h, k.inputs['Height']); s.l(k.outputs[0], s.b.inputs['Normal']); return k
    def foto(s, v, tex, art, box=False):
        im = D.images.load(os.path.join(PH, 'tex', f'{tex}_{art}.jpg'), check_existing=True)
        if art != 'Diffuse': im.colorspace_settings.name = 'Non-Color'
        k = s.n('TexImage', image=im)
        if box: k.projection = 'BOX'; k.projection_blend = .3
        s.l(v, k.inputs['Vector']); return k.outputs[0]
    def meter(s, g, dreh=False, zufall=False, box=False):
        """Koordinaten in Metern auf Kachelgröße g; dreh: Maserung entlang u; zufall: jedes Brett bekommt einen anderen Ausschnitt"""
        v = s.n('TexCoord').outputs['Object' if box else 'UV']
        if zufall:
            z = s.n('NewGeometry').outputs['Random Per Island']; c = s.n('CombineXYZ')
            for i, f in enumerate((37.3, 91.7)): m = s.n('Math', operation='MULTIPLY'); m.inputs[1].default_value = f; s.l(z, m.inputs[0]); s.l(m.outputs[0], c.inputs[i])
            a = s.n('VectorMath', operation='ADD'); s.l(v, a.inputs[0]); s.l(c.outputs[0], a.inputs[1]); v = a.outputs[0]
        mp = s.n('Mapping'); mp.inputs['Scale'].default_value = (1/g,)*3; mp.inputs['Rotation'].default_value = (0, 0, math.pi/2 if dreh else 0); s.l(v, mp.inputs['Vector']); return mp.outputs[0]
    def pbr(s, v, tex, ton=None, staerke=1, satt=1, hell=1, rau=(.3, .6), nor=0, bump=0, box=False, zufall=0, farbton=0, fleck=0):
        """ton: Farbe oder Knoten; die Foto-Struktur moduliert ihn. Ohne ton gilt die Farbe des Fotos."""
        _, mf, mr = TEX[tex]; c = s.foto(v, tex, 'Diffuse', box)
        if ton is not None:
            bw = s.n('RGBToBW'); s.l(c, bw.inputs[0]); l = .2126*mf[0]+.7152*mf[1]+.0722*mf[2]; ma = s.n('Math', operation='MULTIPLY_ADD'); ma.inputs[1].default_value = staerke/l; ma.inputs[2].default_value = 1-staerke; s.l(bw.outputs[0], ma.inputs[0])
            k = s.n('VectorMath', operation='SCALE'); s.l(ma.outputs[0], k.inputs[3])
            if isinstance(ton, str): k.inputs[0].default_value = lin(ton)[:3]
            else: s.l(ton, k.inputs[0])
            c = k.outputs[0]
        else: h = s.n('HueSaturation'); h.inputs['Hue'].default_value = .5+farbton; h.inputs['Saturation'].default_value = satt; h.inputs['Value'].default_value = hell; s.l(c, h.inputs['Color']); c = h.outputs[0]
        if zufall: # jedes Brett etwas heller oder dunkler
            q = s.n('NewGeometry').outputs['Random Per Island']; mr2 = s.n('MapRange'); mr2.inputs[3].default_value = 1-zufall; mr2.inputs[4].default_value = 1+zufall; s.l(q, mr2.inputs[0]); k = s.n('VectorMath', operation='SCALE'); s.l(c, k.inputs[0]); s.l(mr2.outputs[0], k.inputs[3]); c = k.outputs[0]
        if fleck: k = s.n('VectorMath', operation='SCALE'); s.l(c, k.inputs[0]); m = s.n('MapRange'); m.inputs[1].default_value, m.inputs[2].default_value = .3, .7; m.inputs[3].default_value, m.inputs[4].default_value = 1-fleck, 1+fleck; s.l(s.noise(s.uv(), .55, 5, .6), m.inputs[0]); s.l(m.outputs[0], k.inputs[3]); c = k.outputs[0]
        s.l(c, s.b.inputs['Base Color'])
        m = s.n('MapRange'); m.inputs[1].default_value = mr-.22; m.inputs[2].default_value = min(1, mr+.22); m.inputs[3].default_value, m.inputs[4].default_value = rau; s.l(s.foto(v, tex, 'Rough', box), m.inputs[0]); s.l(m.outputs[0], s.b.inputs['Roughness'])
        n = None
        if nor: k = s.n('NormalMap'); k.inputs['Strength'].default_value = nor; s.l(s.foto(v, tex, 'nor_gl'), k.inputs['Color']); n = k.outputs[0]; s.l(n, s.b.inputs['Normal'])
        if bump:
            k = s.n('Bump'); k.inputs['Strength'].default_value = .8; k.inputs['Distance'].default_value = bump; s.l(s.foto(v, tex, 'Displacement' if tex != 'oak_veneer_01' else 'Rough', box), k.inputs['Height'])
            if n: s.l(n, k.inputs['Normal'])
            s.l(k.outputs[0], s.b.inputs['Normal'])
        return s
    def set(s, **kw):
        for a, v in kw.items(): s.b.inputs[a.replace('_', ' ')].default_value = v
        return s

M = {}
def mat(name):
    if name in M: return M[name]
    n = N(name); b = n.b.inputs
    if name in ('estrich', 'beton'):
        w = n.ramp(n.noise(n.uv(), .7, 8, .62), (.3, '#8b8983'), (.5, '#a3a09a'), (.72, '#b9b6af')); n.pbr(n.meter(2.5), 'brushed_concrete', w, 1.15, rau=(.5, .95), nor=.9)
    elif name == 'decke_beton':  # Schalungsfugen
        v = n.uv(); w = n.ramp(n.noise(v, .9, 7, .6), (.3, '#96948f'), (.7, '#b4b1ab')); br = n.n('TexBrick', offset=0); n.l(v, br.inputs['Vector'])
        for k, x in dict(Scale=1, Brick_Width=1.5, Row_Height=2.5, Mortar_Size=.005, Mortar_Smooth=.4).items(): br.inputs[k.replace('_', ' ')].default_value = x
        n.pbr(n.meter(2.71), 'concrete_wall_008', w, 1.9, rau=(.55, .85), nor=.8); iv = n.n('Math', operation='SUBTRACT'); iv.inputs[0].default_value = 1; n.l(br.outputs[1], iv.inputs[1]); alt = b['Normal'].links[0].from_socket; k = n.bump(iv.outputs[0], .8, .006); n.l(alt, k.inputs['Normal'])
    elif name == 'ziegel':
        w = n.ramp(n.noise(n.uv(), .8, 6, .6), (.3, '#8d5a47'), (.7, '#b07a63')); n.pbr(n.meter(1.4), 'red_brick', None, satt=.78, hell=1.15, fleck=.3, rau=(.75, 1), nor=1.3, bump=.012)
    elif name in ('gips', 'gips_gruen'):
        v = n.uv(); n.l(n.ramp(n.noise(v, 2.5, 6), (.3, '#c3c2ba' if name == 'gips' else '#8fb5a4'), (.7, '#d2d1ca' if name == 'gips' else '#a2c5b5')), b['Base Color']); n.set(Roughness=.9); n.bump(n.noise(v, 240, 3), .1, .001)
    elif name == 'spachtel': n.set(Base_Color=lin('#ecebe6'), Roughness=.85)
    elif name == 'daemmung':
        v = n.uv(1, 5); n.l(n.ramp(n.noise(v, 14, 10, .75), (.28, '#8a7a55'), (.5, '#b5a27a'), (.75, '#cfc2a0')), b['Base Color']); n.bump(n.noise(v, 22, 10, .8), 1, .03); n.set(Roughness=1)
    elif name == 'stahl':
        v = n.uv(1, 1); n.l(n.ramp(n.noise(v, 9, 4), (.3, '#b4b9bc'), (.7, '#d3d7d9')), b['Base Color']); n.set(Metallic=.92, Roughness=.36)
    elif name == 'grau_putz': n.pbr(n.meter(2.5), 'brushed_concrete', n.ramp(n.noise(n.uv(), 1.3, 8, .65), (.3, '#97958f'), (.55, '#adaba5'), (.75, '#c0bdb7')), .55, rau=(.7, .95), nor=.45)
    elif name in ('putz', 'wand', 'blau', 'decke_weiss'):
        c = dict(putz='#e9e6df', wand='#efede8', blau='#17466d', decke_weiss='#f4f3f0')[name]; n.pbr(n.meter(2.0 if name != 'blau' else 1.6), 'painted_plaster_wall', c, .22 if name != 'blau' else .3, rau=(.62, .82) if name != 'blau' else (.42, .62), nor=.45 if name == 'putz' else .3)
    elif name == 'eiche': n.pbr(n.meter(1.83, True, True), 'oak_veneer_01', satt=.92, hell=1.1, farbton=.009, rau=(.27, .5), bump=.0006, zufall=.13); n.set(Coat_Weight=.12, Coat_Roughness=.25)
    elif name in ('eiche_glatt', 'eiche_fein'): n.pbr(n.meter(1.0, False, True), 'oak_veneer_05', satt=1.12, hell=1.04, farbton=.012, rau=(.38, .6), bump=.0004, zufall=.1 if name == 'eiche_fein' else .03)
    elif name == 'fliese':
        g = n.n('NewGeometry'); n.l(n.ramp(g.outputs['Random Per Island'], (0, '#1d5c56'), (.45, '#2c756c'), (.8, '#3f8d82'), (1, '#57a195')), b['Base Color']); n.bump(n.noise(n.uv(), 14, 3), .22, .006); n.set(Roughness=.07, Coat_Weight=.7)
    elif name == 'fuge': n.set(Base_Color=lin('#cfcdc6'), Roughness=.9)
    elif name == 'glas': n.set(Base_Color=(1, 1, 1, 1), Roughness=.0, Transmission_Weight=1, IOR=1.1)
    elif name == 'akustik': n.set(Base_Color=lin('#f1efea'), Roughness=.95); n.bump(n.noise(n.uv(), 260, 2), .3, .002)
    elif name == 'filz': n.set(Base_Color=lin('#20262b'), Roughness=1)
    elif name == 'kreide': n.set(Base_Color=lin('#e8480a'), Roughness=1)
    elif name.startswith('stoff'): n.pbr(n.meter(.42, box=True), 'rough_linen', name.split(':')[1], .62, rau=(.75, .98), bump=.0016, box=True); n.set(Sheen_Weight=.08)
    elif name.startswith('wolle:'): n.pbr(n.meter(.5, box=True), 'poly_wool_herringbone', name.split(':')[1], .8, rau=(.85, 1), bump=.002, box=True); n.set(Sheen_Weight=.12)
    elif name.startswith('leder'): n.pbr(n.meter(.42, box=True), 'leather_white', name.split(':')[1], .4, rau=(.34, .55), bump=.0012, box=True)
    elif name == 'spiegel': n.set(Base_Color=(.94, .95, .95, 1), Metallic=1, Roughness=.012)
    elif name == 'scheibe':  # dünnes Fensterglas: lässt Licht ohne Schatten durch, spiegelt flach angeschaut
        t = n.t; lw = n.n('LayerWeight'); pw = n.n('Math', operation='POWER'); pw.inputs[1].default_value = 5; n.l(lw.outputs['Facing'], pw.inputs[0]); f = n.n('Math', operation='MULTIPLY_ADD'); f.inputs[1].default_value = .6; f.inputs[2].default_value = .04; n.l(pw.outputs[0], f.inputs[0]); gl = n.n('BsdfGlossy'); gl.inputs['Roughness'].default_value = .0; tr = n.n('BsdfTransparent'); mx = n.n('MixShader'); n.l(f.outputs[0], mx.inputs[0]); n.l(tr.outputs[0], mx.inputs[1]); n.l(gl.outputs[0], mx.inputs[2])
        n.l(mx.outputs[0], next(k for k in t.nodes if k.type == 'OUTPUT_MATERIAL').inputs[0])
    elif name.startswith('bild:'):  # Foto oder Bildschirm: bild:datei:leuchtkraft
        _, d, st = name.split(':'); im = n.n('TexImage', image=D.images.load(os.path.join(OUT, d), check_existing=True), extension='EXTEND'); n.l(im.outputs[0], b['Base Color']); n.set(Roughness=.35)
        if float(st): n.l(im.outputs[0], b['Emission Color']); n.set(Emission_Strength=float(st)); n.t.links.remove(b['Base Color'].links[0]); n.set(Base_Color=(.01, .01, .01, 1), Roughness=.15)
    elif name == 'erde': n.l(n.ramp(n.noise(n.meter(.1, box=True), 6, 8, .7), (.35, '#1c130d'), (.7, '#4a3527')), b['Base Color']); n.set(Roughness=1); n.bump(n.noise(n.meter(.1, box=True), 9, 6, .7), 1, .01)
    elif name.startswith('licht'):  # licht:farbe:stärke
        _, c, st = name.split(':'); n.set(Base_Color=lin(c), Emission_Color=lin(c), Emission_Strength=float(st))
    elif name.startswith('lack'):
        n.set(Base_Color=lin(name.split(':')[1]), Roughness=float(name.split(':')[2]) if name.count(':') > 1 else .35)
    elif name.startswith('metall'): n.set(Base_Color=lin(name.split(':')[1]), Metallic=1, Roughness=.3)
    elif name == 'blatt': n.l(n.ramp(n.n('NewGeometry').outputs['Random Per Island'], (0, '#1f4527'), (.6, '#356b38'), (1, '#54853f')), b['Base Color']); n.set(Roughness=.4, Subsurface_Weight=.05)
    elif name == 'logoseite':
        im = n.n('TexImage', image=D.images.load(os.path.join(OUT, 'logo.png'), check_existing=True), extension='CLIP'); n.l(im.outputs[1], b['Alpha']); n.set(Base_Color=lin('#c9ccd0'), Roughness=.5)
    elif name == 'logo':
        im = n.n('TexImage', image=D.images.load(os.path.join(OUT, 'logo.png'), check_existing=True), extension='CLIP'); n.l(im.outputs[1], b['Alpha']); n.set(Base_Color=(1, 1, 1, 1), Roughness=.4)
        if ABEND: n.set(Emission_Color=lin('#fff1dd'), Emission_Strength=2.2)
    else: raise KeyError(name)
    M[name] = n.m; return n.m

ABEND = False
def netz(name, v, f, uv, m, glatt=False):
    me = D.meshes.new(name); me.from_pydata(v, [], f); l = me.uv_layers.new()
    for i, x in enumerate(uv): l.data[i].uv = x
    if glatt: me.shade_smooth()
    me.materials.append(mat(m)); o = D.objects.new(name, me); C.scene.collection.objects.link(o); return o
def kisten(name, L, m, bev=0, seg=2):
    """L = [(x0,x1,y0,y1,z0,z1[,laengs])] als ein Netz; UV in Metern, u entlang der Längsachse"""
    V, F, U = [], [], []
    for q in L:
        x0, x1, y0, y1, z0, z1 = q[:6]; la = q[6] if len(q) > 6 else None; b = len(V)
        P = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]; V += P
        for f, a in (((0, 1, 5, 4), (0, 2)), ((1, 2, 6, 5), (1, 2)), ((2, 3, 7, 6), (0, 2)), ((3, 0, 4, 7), (1, 2)), ((4, 5, 6, 7), (0, 1)), ((3, 2, 1, 0), (0, 1))):
            F.append([b+i for i in f]); a = (a[1], a[0]) if la is not None and a[1] == la else a; U += [(P[i][a[0]], P[i][a[1]]) for i in f]
    o = netz(name, V, F, U, m)
    if bev: k = o.modifiers.new('b', 'BEVEL'); k.width = bev; k.segments = seg; k.limit_method = 'ANGLE'; k.harden_normals = True; o.data.shade_smooth()
    return o
def kiste(x0, x1, y0, y1, z0, z1, m, bev=0, seg=2, la=None): return kisten('k', [(x0, x1, y0, y1, z0, z1, la)], m, bev, seg)
def zyl(x, y, z0, z1, r0, m, r1=None, n=40, rx=0, offen=False):
    bpy.ops.mesh.primitive_cone_add(vertices=n, radius1=r0, radius2=r0 if r1 is None else r1, depth=z1-z0, location=(x, y, (z0+z1)/2), rotation=(rx, 0, 0), end_fill_type='NOTHING' if offen else 'NGON')
    o = C.object; o.data.shade_smooth() if offen else o.data.shade_auto_smooth(use_auto_smooth=True) if hasattr(o.data, 'shade_auto_smooth') else bpy.ops.object.shade_auto_smooth(angle=.6) if False else None; o.data.materials.append(mat(m)); return o
def kugel(x, y, z, r, m): bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=r, location=(x, y, z)); o = C.object; o.data.shade_smooth(); o.data.materials.append(mat(m)); return o
def rohr(pts, r, m):
    cu = D.curves.new('r', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 4; s = cu.splines.new('POLY'); s.points.add(len(pts)-1)
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    o = D.objects.new('r', cu); C.scene.collection.objects.link(o); cu.materials.append(mat(m)); return o
def gruppe(L, x=0, y=0, w=0):
    e = D.objects.new('g', None); C.scene.collection.objects.link(e)
    for o in L:
        if o.parent is None: o.parent = e
    e.location = (x, y, 0); e.rotation_euler = (0, 0, w); return L
def cprofil(L, z0, z1, quer):
    """C-Ständer: Liste von (x, y); quer=True: Öffnung entlang x (Wand in x-Richtung)"""
    b, d, t = .05, .1, .0035; K = []
    for x, y in L:
        for a in ((-b/2, -b/2+t, -d/2, d/2), (-b/2, b/2, -d/2, -d/2+t), (-b/2, b/2, d/2-t, d/2)):
            K.append((x+a[0], x+a[1], y+a[2], y+a[3], z0, z1) if quer else (x+a[2], x+a[3], y+a[0], y+a[1], z0, z1))
    return kisten('staender', K, 'stahl')
def weich(name, V, F, m):
    me = D.meshes.new(name); me.from_pydata(V, [], F); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0004); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.shade_smooth(); me.materials.append(mat(m)); o = D.objects.new(name, me); C.scene.collection.objects.link(o); return o
def polster(x0, x1, y0, y1, z0, z1, m, r=.045, wulst=.014, falten=.0035, sd=0, n=26):
    """Gerundeter Quader mit bauchigen Flächen und leichten Dellen, wie ein echtes Polster"""
    c = Vector(((x0+x1)/2, (y0+y1)/2, (z0+z1)/2)); h = [(x1-x0)/2, (y1-y0)/2, (z1-z0)/2]; r = min(r, *[q*.98 for q in h]); V, F = [], []; T = [-math.cos(math.pi*i/(n-1)) for i in range(n)]
    for k in range(3):
        i, j = [q for q in range(3) if q != k]
        for sg in (-1, 1):
            b = len(V)
            for u in T:
                for v in T:
                    q = [0, 0, 0]; q[k] = sg*h[k]; q[i] = u*h[i]; q[j] = v*h[j]; inn = [max(-(h[a]-r), min(h[a]-r, q[a])) for a in range(3)]; d = Vector([q[a]-inn[a] for a in range(3)]); d = d.normalized()*r if d.length else d; q = [inn[a]+d[a] for a in range(3)]
                    w = [abs(q[a])/h[a] for a in range(3)]
                    for a in range(3): e, f = [t for t in range(3) if t != a]; q[a] += math.copysign(wulst*max(0, 1-w[e]**2)*max(0, 1-w[f]**2)*w[a]**4, q[a])
                    P = Vector(q); V.append(c+P+noise.noise_vector((c+P)*7+Vector((sd, sd*2, 0)))*falten)
            for a in range(n-1):
                for e in range(n-1): p = b+a*n+e; F.append((p, p+1, p+n+1, p+n))
    return weich('polster', V, F, m)
def kissen(b, t, h, m, ort, dreh=(0, 0, 0), sd=1, n=40):
    V, F = [], []
    for sg in (1, -1):
        o = len(V)
        for i in range(n):
            for j in range(n):
                u, v = -math.cos(math.pi*i/(n-1)), -math.cos(math.pi*j/(n-1)); x = u*b/2*(1-.075*(1-v*v)); y = v*t/2*(1-.075*(1-u*u)); q = max(0, (1-u*u)*(1-v*v))**.42
                f = noise.noise(Vector((x*9+sd, y*9, sd)))*.16*q+abs(noise.noise(Vector((x*4, y*4+sd, 3))))*.2*q; V.append((x, y, sg*h/2*q*(1-f)))
        F += [(o+i*n+j, o+i*n+j+1, o+i*n+n+j+1, o+i*n+n+j) for i in range(n-1) for j in range(n-1)]
    o = weich('kissen', V, F, m); o.location = ort; o.rotation_euler = dreh; return o
def tuch(x0, x1, y0, y1, z, m, ueber=(.2, .2, .2, 0), amp=.018, sd=1, dicke=.02, schritt=.022):
    """Decke oder Überwurf: liegt auf, fällt an den Seiten (links, rechts, vorn, hinten) herunter und wirft Falten"""
    S = [x0-ueber[0]+i*schritt for i in range(int((x1-x0+ueber[0]+ueber[1])/schritt)+1)]; T = [y0-ueber[2]+i*schritt for i in range(int((y1-y0+ueber[2]+ueber[3])/schritt)+1)]; R = .05; V = []
    def kante(e): # überstehende Länge -> seitlicher Weg, Höhe
        a = e/R; return (R*math.sin(a), -R*(1-math.cos(a))) if a < math.pi/2 else (R, -R-(e-R*math.pi/2))
    for t in T:
        for u in S:
            ex = max(0, x0-u)-max(0, u-x1); ey = max(0, y0-t)-max(0, t-y1); dx, zx = kante(abs(ex)); dy, zy = kante(abs(ey)); p = Vector((u*1.0+sd, t*1.0, 0))
            w = amp*(1-abs(noise.noise(p*2.1))*2.4)**2*.8+amp*.45*noise.noise(p*6.3)+amp*.25*noise.noise(p*13); hx = max(0, abs(ex)-R); hy = max(0, abs(ey)-R); fa = .016*math.sin(t*19+3*noise.noise(p*2))*min(1, hx*9); fb = .016*math.sin(u*19+3*noise.noise(p*2))*min(1, hy*9)
            V.append(((u if not ex else (x0-dx-fa if ex > 0 else x1+dx+fa)), (t if not ey else (y0-dy-fb if ey > 0 else y1+dy+fb)), z+min(zx, zy)+(w if not (hx or hy) else w*.3)))
    n = len(S); F = [(j*n+i, j*n+i+1, j*n+n+i+1, j*n+n+i) for j in range(len(T)-1) for i in range(n-1)]; o = weich('tuch', V, F, m); k = o.modifiers.new('s', 'SOLIDIFY'); k.thickness = dicke; k.offset = 1; k = o.modifiers.new('u', 'SUBSURF'); k.levels = k.render_levels = 1; return o
def modell(name, ort, w=0, s=1, nur=None, null=(0, 0, 0)):
    """Eingescanntes Modell setzen. nur: Namensteile, die behalten werden; null: Punkt im Modell, der auf ort landet"""
    vor = set(D.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(PH, 'mod', name, name+'.gltf')); L = [o for o in D.objects if o not in vor]
    if nur:
        for o in [o for o in L if o.type == 'MESH' and not any(o.name.startswith(q) for q in nur)]: L.remove(o); D.objects.remove(o)
    e = D.objects.new('g', None); C.scene.collection.objects.link(e)
    for o in L:
        if o.parent is None or o.parent not in L: o.location = Vector(o.location)-Vector(null); o.parent = e
    e.location = ort; e.rotation_euler = (0, 0, w); e.scale = (s,)*3; return [o for o in L if o.type == 'MESH']
def drehkoerper(pts, m, x=0, y=0, n=64):
    V = [(x+r*math.cos(2*math.pi*i/n), y+r*math.sin(2*math.pi*i/n), z) for r, z in pts for i in range(n)]; F = [(k*n+i, k*n+(i+1) % n, k*n+n+(i+1) % n, k*n+n+i) for k in range(len(pts)-1) for i in range(n)]; return weich('dreh', V, F, m)
def pflanze(x, y, h=1.5, topf='lack:#dcd8cf:.75', sd=3, w=None):
    """Glückskastanie aus dem Scan, im Kübel mit Erde"""
    art, hoehe, mx = ('d', 1.89, 4.03) if h > 1.35 else ('c', 1.14, 2.02) if h > .9 else ('b', .73, .05); g = .19 if h > 1.35 else .15; t = g*1.9
    L = [drehkoerper([(0, 0), (g*.72, 0), (g*.76, .012), (g, t-.03), (g*1.04, t-.02), (g*1.04, t), (g*.95, t), (g*.94, t-.05)], topf, x, y), drehkoerper([(0, t-.045), (g*.5, t-.04), (g*.95, t-.05)], 'erde', x, y)]
    return L+modell('pachira_aquatica_01', (x, y, t-.06), sd*1.3 if w is None else w, (h-t+.06)/hoehe, [f'pachira_aquatica_01_{q}_{art}' for q in ('bark', 'leaves')], (mx, 0, 0))
def rahmenbild(x, z, b, h, datei, y=0, seite=None, rand=.035, m='lack:#17191b:.4'):
    """Gerahmtes Foto mit Passepartout an der Rückwand (y) oder an der Seitenwand (seite = x-Wert, x = y-Mitte)"""
    f = .012; t = .022; K = [(x-b/2, x+b/2, -t, 0, z-h/2, z-h/2+f), (x-b/2, x+b/2, -t, 0, z+h/2-f, z+h/2), (x-b/2, x-b/2+f, -t, 0, z-h/2+f, z+h/2-f), (x+b/2-f, x+b/2, -t, 0, z-h/2+f, z+h/2-f)]
    L = [kisten('rahmen', K, m, .0015), kiste(x-b/2+f, x+b/2-f, -.01, -.006, z-h/2+f, z+h/2-f, 'lack:#f3f1ec:.9'), netz('foto', [(x-b/2+f+rand, -.0105, z-h/2+f+rand), (x+b/2-f-rand, -.0105, z-h/2+f+rand), (x+b/2-f-rand, -.0105, z+h/2-f-rand), (x-b/2+f+rand, -.0105, z+h/2-f-rand)], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], f'bild:{datei}:0')]
    e = D.objects.new('g', None); C.scene.collection.objects.link(e)
    for o in L: o.parent = e
    e.location = (0, y, 0)
    if seite is not None: e.rotation_euler = (0, 0, math.pi/2 if seite < 0 else -math.pi/2); e.location = (seite, 0, 0)
    return L
def dose(x, z, y=0, art='dose', n=1):
    """Steckdose oder Lichtschalter auf der Rückwand"""
    L = []
    for i in range(n):
        q = x+i*.071; L.append(kiste(q-.0405, q+.0405, y-.009, y, z-.0405, z+.0405, 'lack:#f6f5f2:.35', .003))
        if art == 'dose': bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=.0205, depth=.004, location=(q, y-.0095, z), rotation=(math.pi/2, 0, 0)); o = C.object; o.data.materials.append(mat('lack:#d9d7d2:.5')); L.append(o); L += [kiste(q+d-.0024, q+d+.0024, y-.0125, y-.011, z-.0024, z+.0024, 'lack:#26282a:.6') for d in (-.0095, .0095)]
        else: L.append(kiste(q-.028, q+.028, y-.0125, y-.008, z-.028, z+.028, 'lack:#fbfaf8:.3', .002))
    return L
def buecher(x0, x1, y, z, sd=1, tief=.2, hoch=(.17, .25)):
    R = random.Random(sd); L = []; x = x0; F = ['#d9d3c6', '#20303c', '#a8492a', '#e8e4da', '#4d6a66', '#c7a25a', '#2b2d30', '#8f9ba1', '#f1eee6', '#6b4a3a']
    while x < x1:
        b = .014+R.random()*.032; h = hoch[0]+R.random()*(hoch[1]-hoch[0]); t = tief*(.7+.3*R.random()); f = R.choice(F)
        L += [kisten('buch', [(x, x+.002, y, y+t, z, z+h), (x+b-.002, x+b, y, y+t, z, z+h), (x, x+b, y, y+.002, z, z+h)], f'lack:{f}:.55', .0006, 1), kiste(x+.002, x+b-.002, y+.003, y+t-.004, z+.003, z+h-.003, 'lack:#ece5d5:.95')]; x += b+.001
    return L
def downlights(L, watt, farbe='#ffecd6', z=None):
    z = H if z is None else z
    for x, y in L:
        bpy.ops.mesh.primitive_torus_add(major_radius=.045, minor_radius=.006, major_segments=40, location=(x, y, z-.002)); C.object.data.materials.append(mat('lack:#f2f1ee:.4')); C.object.data.shade_smooth(); GR.setdefault('spots', []).append(C.object)
        o = zyl(x, y, z-.003, z-.001, .04, f'licht:{farbe}:{14 if watt else .9}'); GR['spots'].append(o)
        if watt: l = D.lights.new('spot', 'SPOT'); l.energy = watt; l.color = lin(farbe)[:3]; l.spot_size = 1.5; l.spot_blend = .7; l.shadow_soft_size = .03; o = D.objects.new('spot', l); o.location = (x, y, z-.02); C.scene.collection.objects.link(o)
def dielen(x0, x1, y0, y1, b, l, z=.0, sd=1, m='eiche'):
    R = random.Random(sd); K = []; y = y0
    while y < y1-.001:
        x = x0-R.random()*l
        while x < x1: K.append((max(x0, x)+.0007, min(x1, x+l)-.0007, y+.0007, min(y1, y+b)-.0007, z-.01, z+.012, 0)); x += l
        y += b
    K = [k for k in K if k[1]-k[0] > .02]; return K
def fischgraet(x0, x1, y0, y1, b, l):
    """Stäbe als gedrehte Rechtecke, auf den Raum zugeschnitten (Sutherland-Hodgman)"""
    P = []; s = math.sqrt(.5); n = 64
    def clip(p):
        for a, w, g in ((0, x0, 1), (0, x1, -1), (1, y0, 1), (1, y1, -1)):
            q = []
            for i in range(len(p)):
                A, B = p[i-1], p[i]; ia, ib = (A[a]-w)*g >= 0, (B[a]-w)*g >= 0
                if ia != ib: t = (w-A[a])/(B[a]-A[a]); q.append(tuple(A[k]+(B[k]-A[k])*t for k in range(4)))
                if ib: q.append(B)
            p = q
            if not p: return None
        return p
    for i in range(-n, n):
        for j in range(-n, n):
            for art in (0, 1):
                # klassisches Fischgrät im 45°-Gitter
                ox, oy = (i*b+j*l, i*b-j*l) ; g = .0008
                if art == 0: r = [(ox+g, oy+g, 0, 0), (ox+l-g, oy+g, l, 0), (ox+l-g, oy+b-g, l, b), (ox+g, oy+b-g, 0, b)]
                else: r = [(ox+g, oy+b+g, 0, b), (ox+g, oy+b+l-g, l, b), (ox+b-g, oy+b+l-g, l, 0), (ox+b-g, oy+b+g, 0, 0)]
                q = [((u-v)*s, (u+v)*s, a, c) for u, v, a, c in r]; q = clip(q)
                if q: P.append(q)
    return P
def platten(name, P, z, m):
    V, F, U = [], [], []
    for p in P: b = len(V); V += [(q[0], q[1], z) for q in p]; F.append(list(range(b, b+len(p)))); U += [(q[2], q[3]) for q in p]
    return netz(name, V, F, U, m)

def licht(tag, wr, aussen_staerke=1):
    """Panorama, Sonne und Lichtportale; wr = Fensteröffnungen rechts (x, y0, y1, z0, z1)"""
    w = D.worlds.new('w'); C.scene.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; neuk = lambda t: nt.nodes.new('ShaderNode'+t)
    if wr:
        e = neuk('TexEnvironment'); e.image = D.images.load(os.path.join(PH, 'hdri', 'stuttgart_suburbs.hdr'), check_existing=True); mp = neuk('Mapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(float(os.environ.get('PAN', 2)))); nt.links.new(neuk('TexCoord').outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], e.inputs[0])
        h = neuk('HueSaturation'); h.inputs['Saturation'].default_value = .75 if tag else .9; nt.links.new(e.outputs[0], h.inputs['Color']); g = neuk('Mix'); g.data_type = 'RGBA'; g.blend_type = 'MULTIPLY'; g.inputs[0].default_value = 1; nt.links.new(h.outputs[0], g.inputs[6]); g.inputs[7].default_value = (1.04, 1, .95, 1) if tag else (.42, .62, 1, 1); nt.links.new(g.outputs[2], bg.inputs[0])
        lp = neuk('LightPath'); mr = neuk('MapRange'); mr.inputs[3].default_value, mr.inputs[4].default_value = (8.5, 3.2) if tag else (.34, .3); nt.links.new(lp.outputs['Is Camera Ray'], mr.inputs[0]); nt.links.new(mr.outputs[0], bg.inputs[1])
    if tag: l = D.lights.new('sonne', 'SUN'); l.energy = 11; l.angle = math.radians(.9); l.color = (1, .93, .83); o = D.objects.new('sonne', l); o.rotation_euler = Vector((-1, .42, -.66)).to_track_quat('-Z', 'Y').to_euler(); C.scene.collection.objects.link(o)
    for x, y0, y1, z0, z1 in wr:
        l = D.lights.new('portal', 'AREA'); l.shape = 'RECTANGLE'; l.size = y1-y0; l.size_y = z1-z0; l.cycles.is_portal = True
        o = D.objects.new('p', l); o.location = (x, (y0+y1)/2, (z0+z1)/2); o.rotation_euler = Vector((-1, 0, 0)).to_track_quat('-Z', 'Z').to_euler(); C.scene.collection.objects.link(o)
def flaechenlicht(x, y, z, w, d, e, farbe='#ffd9ab', ziel=(0, 0, -1), sichtbar=False):
    l = D.lights.new('f', 'AREA'); l.shape = 'RECTANGLE'; l.size = w; l.size_y = d; l.energy = e*.55; l.color = lin(farbe)[:3]; o = D.objects.new('f', l); o.location = (x, y, z); o.rotation_euler = Vector(ziel).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = o.visible_glossy = sichtbar; C.scene.collection.objects.link(o)
def punkt(x, y, z, e, farbe='#ffdcb0', r=.04):
    l = D.lights.new('l', 'POINT'); l.energy = e*.5; l.color = lin(farbe)[:3]; l.shadow_soft_size = r; o = D.objects.new('l', l); o.location = (x, y, z); C.scene.collection.objects.link(o)
def kamera(x, y, z, w, h, brennweite, sx, sy):
    c = D.cameras.new('c'); o = D.objects.new('c', c); C.scene.collection.objects.link(o); o.location = (x, y, z); o.rotation_euler = (math.pi/2, 0, 0); c.sensor_fit = 'HORIZONTAL'; c.sensor_width = 36; c.lens = brennweite; c.shift_x = sx; c.shift_y = sy
    C.scene.camera = o; r = C.scene.render; r.resolution_x = int(w*SK); r.resolution_y = int(h*SK); r.resolution_percentage = 100; C.view_layer.update(); return o
def schuss(name):
    C.scene.render.filepath = os.path.join(OUT, name+'.png'); t0 = __import__('time').time(); bpy.ops.render.render(write_still=True); print('FERTIG', name, round(__import__('time').time()-t0), flush=True)
def fenster(x, L, aussen=.3):
    for y0, y1, z0, z1 in L:
        r = .055; a = x+.1; K = [(a, a+.07, y0, y1, z0, z0+r), (a, a+.07, y0, y1, z1-r, z1), (a, a+.07, y0, y0+r, z0+r, z1-r), (a, a+.07, y1-r, y1, z0+r, z1-r), (a, a+.07, (y0+y1)/2-.035, (y0+y1)/2+.035, z0+r, z1-r)]
        kisten('rahmen', K, 'lack:#23282d:.4', .004); kiste(a+.03, a+.034, y0+r, y1-r, z0+r, z1-r, 'scheibe'); kiste(a-.012, a, (y0+y1)/2-.014, (y0+y1)/2+.014, (z0+z1)/2-.1, (z0+z1)/2-.03, 'metall:#c9cccd', .003); kiste(a-.045, a-.03, (y0+y1)/2-.011, (y0+y1)/2+.011, (z0+z1)/2-.17, (z0+z1)/2-.05, 'metall:#c9cccd', .005); kiste(x-.03, x+.1, y0-.03, y1+.03, z0-.035, z0, 'lack:#d9d7d1:.5', .004)
def lochwand(x0, x1, ya, yb, za, zb, L, m):
    """Wand in y-Richtung mit Fensteröffnungen L=(y0,y1,z0,z1)"""
    K = []; y = ya
    for y0, y1, z0, z1 in sorted(L): K += [(x0, x1, y, y0, za, zb), (x0, x1, y0, y1, za, z0), (x0, x1, y0, y1, z1, zb)]; y = y1
    K.append((x0, x1, y, yb, za, zb)); return kisten('wand', K, m)
def hof(): pass  # das Panorama bringt seinen eigenen Boden mit

def kabel(P, z=.006, m='lack:#d9480c:.5'):
    cu = D.curves.new('k', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .0055; cu.bevel_resolution = 3; q = cu.splines.new('BEZIER'); q.bezier_points.add(len(P)-1)
    for b, (x, y) in zip(q.bezier_points, P): b.co = (x, y, z); b.handle_left_type = b.handle_right_type = 'AUTO'
    o = D.objects.new('k', cu); C.scene.collection.objects.link(o); cu.materials.append(mat(m)); return o
def plattenstapel(x, y, n=14, w=0, l=2.0):
    R = random.Random(2); L = [kiste(-l/2+i*(l-.1)/2, -l/2+i*(l-.1)/2+.1, -.6, .6, 0, .1, 'eiche_fein') for i in range(3)]
    for i in range(n): d = R.random()*.02; L.append(kiste(-l/2+d, l/2+d, -.6+d, .6+d, .1+i*.0135, .1125+i*.0135, 'gips'))
    return gruppe(L, x, y, w)
def eimer(x, y, farbe='#e9e7e2', r=.15, h=.3): zyl(x, y, 0, h, r*.86, 'lack:%s:.45' % farbe, r); zyl(x, y, h-.035, h-.02, r*1.04, 'lack:%s:.45' % farbe); zyl(x, y, h-.004, h+.001, r*.93, 'spachtel')
def profile(x, y, w, n=9, l=2.6):
    L = []
    for i in range(n): a = (i % 5)*.062-.14; z = (i//5)*.055; L.append(kisten('pb', [(-l/2, l/2, a, a+.05, z+.002, z+.006), (-l/2, l/2, a, a+.003, z, z+.05), (-l/2, l/2, a+.047, a+.05, z, z+.05)], 'stahl'))
    return gruppe(L, x, y, w)
def leiter(x, y, w, h=1.75):
    L = []
    for s in (-1, 1):
        L += [rohr([(s*.24, -.42, 0), (s*.19, 0, h)], .018, 'metall:#cfd3d5'), rohr([(s*.24, .42, 0), (s*.19, 0, h)], .014, 'metall:#cfd3d5')]
    for i in range(1, 6): t = i/6; L.append(kiste(-.235+.05*t, .235-.05*t, -.42*(1-t)-.05, -.42*(1-t)+.05, h*t-.012, h*t+.012, 'metall:#cfd3d5', .003))
    L.append(kiste(-.2, .2, -.09, .09, h-.01, h+.03, 'lack:#e2500f:.5', .01)); return gruppe(L, x, y, w)

# ---------------------------------------------------------------- Raum A: Empfang
AX0, AX1, AY0, T0, T1, TH, DW = -4.2, 4.2, -7.4, .95, 2.15, 2.3, .062
FA = [(-5.6, -3.9, .85, 2.65), (-3.5, -1.8, .85, 2.65), (-1.4, -.55, .85, 2.65)]
def a_staender():
    L = [AX0+.03+i*.625 for i in range(15)]; return sorted([x for x in L if x < AX1-.02 and not (T0-.06 < x < T1+.06)]+[T0-.03, T1+.03])
def a_platten():
    P = []
    for a, b in ((AX0, T0), (T1, AX1)):
        x = a
        while x < b-.02: P.append((x, min(b, x+1.25), 0, H)); x += 1.25
    return P+[(T0, T1, TH, H)]
A_SEITE = [-.55-i*.625 for i in range(11)]
DB, DL = .19, 2.2  # Dielen: Breite, Länge
def raumA(st):
    global ABEND; ABEND = st == 7; farbe = st >= 4
    kiste(AX0-.3, AX1+.3, AY0, 4.2, -.2, 0, 'estrich'); kiste(AX0-.3, AX1+.3, AY0, 4.2, H+.14, H+.4, 'decke_beton')
    for y in (-4.6, -1.9): kiste(AX0, AX1, y, y+.3, H-.06, H+.15, 'decke_beton') if st < 3 else None
    kiste(AX0-.4, AX0-.1, AY0, 4.2, 0, H+.2, 'ziegel'); lochwand(AX1, AX1+.3, AY0, 4.2, 0, H+.2, FA+[(1.2, 3.2, .85, 2.65)], 'ziegel' if not farbe else 'wand')
    kiste(AX0-.3, AX1+.3, 4, 4.3, 0, H+.2, 'ziegel' if not farbe else 'wand'); kiste(AX0-.4, AX1+.3, AY0-.2, AY0, 0, H+.2, 'grau_putz' if not farbe else 'wand')
    fenster(AX1, FA+[(1.2, 3.2, .85, 2.65)]); hof()
    if st >= 1:
        cprofil([(x, 0) for x in a_staender()], 0, H, True); K = [(AX0, T0, -.052, .052, 0, .004), (T1, AX1, -.052, .052, 0, .004), (AX0, AX1, -.052, .052, H-.004, H), (T0, T1, -.05, .05, TH, TH+.004)]
        for a, b in ((AX0, T0), (T1, AX1)): K += [(a, b, s*.052-.001, s*.052+.001, 0, .04) for s in (-1, 1)]
        K += [(AX0, AX1, s*.052-.001, s*.052+.001, H-.04, H) for s in (-1, 1)]+[(T0, T1, s*.052-.001, s*.052+.001, TH, TH+.04) for s in (-1, 1)]
        kisten('uw', K, 'stahl'); cprofil([(T0+.4, 0), (T0+.8, 0)], TH, H, True)
        cprofil([(AX0+.03, y) for y in A_SEITE], 0, H, False)
        if st < 3:
            kisten('cd', [(AX0, AX1, y-.03, y+.03, H-.005, H+.02) for y in [-.5-i*.5 for i in range(13)]]+[(x-.03, x+.03, AY0, 0, H+.022, H+.047) for x in [-3.4+i*1.13 for i in range(7)]], 'stahl')
    if st == 2:
        X = a_staender(); kisten('wolle', [(a+.026, b-.026, -.045, .04, 0.02, H-.02, 2) for a, b in zip(X, X[1:]) if b-a > .12 and not (a < T0+.1 and b > T1-.1)]+[(T0, T1, -.045, .04, TH+.02, H-.02)], 'daemmung', .02, 2)
        kisten('wolle2', [(AX0-.02, AX0+.07, y-.6, y-.025, .02, H-.02, 2) for y in A_SEITE[:-1]], 'daemmung', .02, 2)
    if st >= 3:
        w = 'gips' if st == 3 else None; sp = .001 if st == 3 else 0
        for i, (a, b, c, d) in enumerate(a_platten()): kiste(a+sp, b-sp, -DW, -DW+.0125, c, d, w or ('blau' if b <= T0+.01 and a >= AX0+1.2 else 'wand'))
        for a, b, c, d in a_platten(): kiste(a, b, DW-.0125, DW, c, d, w or 'wand')
        y = -DW
        while y > AY0: kiste(AX0+.083, AX0+.0955, max(AY0, y-1.25)+sp, y-sp, 0, H, w or 'wand'); y -= 1.25
        for i in range(4):
            for j in range(4): kiste(AX0+i*2.1+sp, AX0+(i+1)*2.1-sp, -DW-(j+1)*1.9+sp, -DW-j*1.9-sp, H, H+.0125, w or 'decke_weiss')
        kiste(AX0, AX1, DW, 4, H, H+.0125, w or 'decke_weiss')
        if st == 3:
            kisten('fugen', [(x-.055, x+.055, -DW-.0012, -DW, 0, H) for x in [p[0] for p in a_platten()[:-1]] if x not in (AX0, T1)]+[(T0-.05, T0+.05, -DW-.0012, -DW, TH, H), (T1-.05, T1+.05, -DW-.0012, -DW, TH, H)], 'spachtel')
            kisten('fugen2', [(AX0+.0955, AX0+.0967, -DW-1.25*i-.055, -DW-1.25*i+.055, 0, H) for i in range(1, 6)], 'spachtel')
            kisten('fugen3', [(AX0+i*2.1-.06, AX0+i*2.1+.06, AY0, -DW, H-.0016, H) for i in range(1, 4)]+[(AX0, AX1, -DW-j*1.9-.06, -DW-j*1.9+.06, H-.0012, H) for j in range(1, 4)], 'spachtel')
            V = []
            for a, b, c, d in a_platten()[:-1]:
                for q in (a+.1, (a+b)/2, b-.1):
                    for k in range(11): V.append((q-.013, q+.013, -DW-.001, -DW, .15+k*.27-.013, .15+k*.27+.013))
            kisten('schrauben', V, 'spachtel')
    if st >= 5:
        kisten('dielen', dielen(AX0+.1, AX1, AY0, -DW, DB, DL, sd=2)+dielen(T0, T1, -DW, DW, DB, DL, sd=5)+dielen(AX0, AX1, DW, 4, DB, DL, sd=7), 'eiche', .0012, 1)
    if st >= 6:
        kisten('sockel', [(AX0+.0955, T0-.08, -DW-.016, -DW, .012, .085), (T1+.08, AX1, -DW-.016, -DW, .012, .085), (AX0+.0955, AX0+.112, AY0, -DW, .012, .085), (AX1-.016, AX1, AY0, -DW, .012, .085), (AX0, AX1, 3.984, 4, .012, .085)], 'wand', .004)
        kisten('zarge', [(T0, T0+.045, -.1, .1, 0, TH), (T1-.045, T1, -.1, .1, 0, TH), (T0+.045, T1-.045, -.1, .1, TH-.045, TH), (T0-.055, T0+.012, -.084, -.062, 0, TH+.055), (T1-.012, T1+.055, -.084, -.062, 0, TH+.055), (T0+.012, T1-.012, -.084, -.062, TH-.012, TH+.055)], 'eiche_glatt', .003)
        kisten('lamellen', [(AX0+1.3-1.2+.03+i*.05, AX0+1.3-1.2+.03+i*.05+.026, -DW-.045, -DW-.01, .075, H-.02, 2) for i in range(23)], 'eiche_fein', .002, 1); kiste(AX0+.1, AX0+1.25, -DW-.01, -DW, .075, H-.02, 'filz')
        # Tresen
        x0, x1, y0, y1 = -2.75, .1, -2.15, -1.5; tz = 1.065
        kiste(x0+.04, x1-.04, y0+.05, y1, .06, 1.02, 'lack:#1d262e:.5'); kiste(x0+.08, x1-.08, y0+.09, y1-.04, 0, .06, 'lack:#0c0f12:.6')
        kisten('tl', [(x0+.04+i*.0402, x0+.04+i*.0402+.024, y0+.016, y0+.05, .07, 1.015, 2) for i in range(69)], 'eiche_fein', .002, 1); kiste(x0, x1, y0-.02, y1+.03, 1.02, tz, 'lack:#e7e4dd:.22', .004)
        kiste(-.98, -.42, -1.725, -1.7, tz+.11, tz+.44, 'lack:#1b1e21:.45', .008, 3); kiste(-.83, -.57, -1.728, -1.69, tz+.17, tz+.33, 'lack:#24282b:.5', .006); kiste(-.725, -.675, -1.74, -1.72, tz+.02, tz+.25, 'metall:#a9adb0', .004); kiste(-.83, -.57, -1.8, -1.62, tz, tz+.008, 'metall:#a9adb0', .004)
        modell('clipboard', (-1.45, -1.95, tz), .25); modell('stationery_supplies', (-1.83, -1.9, tz+.07), .0, 1, ['stationery_supplies_pencilcup'], (.095, 0, 0)); modell('ceramic_vase_04', (-2.5, -1.82, tz), .6); modell('ceramic_vase_02', (-2.3, -1.72, tz), 0, .62)
        modell('calathea_orbifolia_01', (-.12, -1.82, tz+.1), .4, .95, ['calathea_orbifolia_01_b']); drehkoerper([(0, 0), (.058, 0), (.062, .006), (.078, .125), (.08, .13), (.072, .13), (.07, .11), (0, .11)], 'lack:#b4552e:.8', -.12, -1.82).location.z = tz
        stifte(-1.83, -1.9, tz)
        # Logo als Wandschild mit Tiefe: zwölf Lagen hintereinander
        lw, lz = 1.36, 2.6; lx = -1.3
        for i in range(12):
            y = -DW-.012-.0018*i; netz('logo', [(lx-lw/2, y, lz-lw*.1925), (lx+lw/2, y, lz-lw*.1925), (lx+lw/2, y, lz+lw*.1925), (lx-lw/2, y, lz+lw*.1925)], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], 'logo' if i == 11 else 'logoseite')
        for x in (-2.706, -1.53, -.354):  # so gesetzt, dass kein Kabel vor dem Schriftzug hängt
            rohr([(x, -1.85, H), (x, -1.85, 2.06)], .0035, 'lack:#111111:.5'); zyl(x, -1.85, H-.025, H, .05, 'lack:#e2500f:.35'); o = zyl(x, -1.85, 1.85, 2.05, .15, 'lack:#d9480c:.3', .03, 72, offen=True); q = o.modifiers.new('s', 'SOLIDIFY'); q.thickness = .004; zyl(x, -1.85, 2.04, 2.075, .03, 'lack:#d9480c:.3', .012)
            kugel(x, -1.85, 1.91, .035, 'licht:#ffd7a0:%s' % (30 if ABEND else .4))
            if ABEND: punkt(x, -1.85, 1.84, 22)
        # Wartebereich
        modell('modern_arm_chair_01', (3.2, -1.2, .012), -.95, .95); modell('modern_arm_chair_01', (2.62, -.62, .012), -.12, .95); tuch(1.75, 3.75, -2.35, -.35, .016, 'wolle:#b9b0a0', (0, 0, 0, 0), .0022, 5, .008)
        pflanze(3.78, -.45, 1.9, sd=2); zyl(2.2, -1.45, .02, .42, .016, 'lack:#1d2227:.4'); zyl(2.2, -1.45, .02, .032, .15, 'lack:#1d2227:.4'); zyl(2.2, -1.45, .42, .44, .23, 'eiche_glatt', n=72); kiste(2.1, 2.31, -1.6, -1.32, .441, .449, 'lack:#e8e2d6:.5', .001).rotation_euler.z = 0; modell('potted_plant_04', (2.32, -1.36, .441), 0, .8)
        rahmenbild(2.72, 1.72, .56, .74, 'foto1.jpg', -DW); rahmenbild(3.38, 1.72, .56, .74, 'foto2.jpg', -DW)
        dose(T1+.2, 1.08, -DW, 'schalter'); dose(T1+.2, .32, -DW, n=2); dose(.55, .32, -DW, n=2)
        # Blick durch die Tür
        rahmenbild(1.62, 1.6, 1.0, .72, 'foto3.jpg', 4); modell('modern_wooden_cabinet', (1.75, 3.7, .012), 0, .8); modell('ceramic_vase_01', (1.25, 3.68, .556), 0, .9); pflanze(2.55, 3.55, 1.35, sd=4)
        GR.clear(); downlights([(-3.3, -.75), (2.7, -.75), (3.5, -.75), (-3.3, -3.2), (-1.1, -3.6), (1.1, -3.6), (3.3, -3.2), (1.6, 2.4)], 30 if ABEND else 0)
        if ABEND: flaechenlicht(-1.3, -.42, H-.03, 3.6, .05, 30, '#ffe8cf', (0, .25, -1)); flaechenlicht(1.5, 2, H-.05, 2.4, 1.2, 44, '#fff0dc'); flaechenlicht(0, -4.5, H-.02, 5, 1.6, 22, '#fff4e8'); flaechenlicht(0, -3.4, 2.3, 7, 5, 24, '#fff3e6', (0, 0, 1)); kisten('led', [(AX0+1.4, T0-.15, -.44, -.4, H-.004, H-.001)], 'licht:#ffe9cf:12')
    if st < 3:
        n = [26, 26, 22][st]; plattenstapel(-2.5, -2.6, n, .05); z = .1+n*.0135; modell('metal_toolbox', (-2.95, -2.55, z), .35, 1.1); modell('Drill_01', (-2.2, -2.75, z), .9, 1.15); modell('measuring_tape_01', (-1.85, -2.5, z), .5)
    if st < 5: kabel([(-3.9, -3.6), (-3.2, -3.35), (-2.2, -3.75), (-1.2, -3.5), (-.6, -3.9), (.2, -3.95), (.9, -3.75), (1.6, -4.1), (2.6, -3.7), (3.6, -3.9), (4.2, -3.4)])
    if st < 2: profile(.6, -3.1, .22, 14 if st == 0 else 6)
    if st == 3: eimer(-2.2, -1.5); eimer(-1.75, -1.75, '#e2500f', .13, .25)
    if st in (3, 4): leiter(3.0, -1.6, .5)
    if st == 4: eimer(-1.5, -1.2, '#e9e7e2', .13, .26); kiste(-2.2, -1.75, -1.5, -1.2, 0, .07, 'lack:#22282c:.5', .02)
    licht(st < 7, [(AX1+.2, *f) for f in FA+[(1.2, 3.2, .85, 2.65)]])
    if st < 7: flaechenlicht(0, AY0+.1, 1.8, 7, 2.2, 66 if st < 4 else 46, '#eef3f8', (0, 1, -.05))
def kamA(f):
    if f == 'quer': return kamera(.1, -6.9, 1.45, 1920, 1200, 20.5, 0, -.012)
    return kamera(.35, -6.9, 1.45, 1000, 1780, 32, 0, -.08)

# ---------------------------------------------------------------- Raum B: Ihr Raum
BX0, BX1, BY0 = -3.6, 3.6, -7.2
FB = [(-6.1, -4.5, .8, 2.6), (-4.05, -2.45, .8, 2.6), (-2, -.6, .8, 2.6)]
TB = (-3.1, -2.1, 2.1); FL = (1.75, BX1)     # Brandschutztür, Fliesenfeld
B_STAENDER = [-.1-i*.625 for i in range(12)]; B_PLATTEN = [(-.002-i*1.25, max(BY0, -.002-(i+1)*1.25)) for i in range(6)]
WOLKEN = [(-2.75+i*1.95, -2.75+i*1.95+1.6, -1.05-j*1.75-1.4, -1.05-j*1.75) for j in range(4) for i in range(3)]
FW, FHH = .075, .3
def b_fliesen():
    K = []; n = int((FL[1]-FL[0])/FW)
    for i in range(n):
        for j in range(10): K.append((FL[0]+i*FW+.0015, FL[0]+(i+1)*FW-.0015, j*FHH+.0015, min(H, (j+1)*FHH)-.0015))
    return K
BODEN = None
def b_boden():
    global BODEN
    if BODEN is None: BODEN = fischgraet(BX0, BX1, BY0, 0, .12, .6)
    return BODEN
GR = {}  # Gruppe -> Objekte (für Masken)
def teil(g, *o):
    for x in o: GR.setdefault(g, []).extend(x if isinstance(x, (list, tuple)) else [x])
def raumB(fertig, abend, moebel=None):
    """fertig: alle Gewerke ausgeführt. Jede Schicht belegt ihren eigenen Bildbereich, deshalb lassen sie sich einzeln überlagern."""
    global ABEND; ABEND = abend; GR.clear(); f = fertig
    teil('rest', kiste(BX0-.3, BX1+.3, BY0, .3, -.2, -.004, 'estrich'), kiste(BX0-.4, BX0-.12, BY0, .3, 0, H+.2, 'ziegel'), kiste(BX0-.4, BX1+.3, BY0-.2, BY0, 0, H+.2, 'grau_putz' if not f else 'wand'), kiste(BX0-.3, BX1+.3, .3, .5, 0, H+.2, 'lack:#3a3f43:.9'))
    if not f: teil('rest', kiste(BX0, BX1, BY0, 0, -.004, 0, 'estrich'))
    else:
        teil('b', platten('parkett', b_boden(), 0, 'eiche'), kiste(BX0, BX1, BY0, 0, -.004, -.002, 'lack:#3a2a1c:.9'))
        teil('b', kisten('sockel', [(BX0, BX0+.016, BY0, 0, 0, .08), (BX1-.016, BX1, BY0, 0, 0, .08), (BX0, TB[0]-.0, -.016, 0, 0, .08), (TB[1], FL[0], -.016, 0, 0, .08)], 'wand', .004))
        teil('rest', rahmenbild(-2.2, 1.6, .9, .65, 'foto1.jpg', BY0)); n0 = set(D.objects); modell('modern_wooden_cabinet', (2.3, BY0+.3, 0), math.pi, .9); pflanze(.6, BY0+.5, 1.8, sd=6); teil('rest', [o for o in D.objects if o not in n0])
        for o in GR['rest'][-12:]: o.visible_camera = False
    teil('a' if f else 'rest', kiste(BX0-.1, BX1+.3, BY0, .3, H, H+.3, 'decke_weiss' if f else 'decke_beton'))
    if not f: teil('rest', kisten('rohre', [(BX0, BX1, -2.2, -2.08, H-.14, H-.02)], 'lack:#8f9496:.7'), rohr([(2.6, 0, H-.07), (2.6, BY0, H-.07)], .035, 'lack:#b9bcbd:.5'), rohr([(.4, -2.6, H), (.4, -2.6, 2.5)], .005, 'lack:#151515:.6'), kugel(.4, -2.6, 2.44, .045, 'licht:#ffd7a0:%s' % (60 if abend else .6)))
    if not f: teil('rest', plattenstapel(1.75, -3.85, 11, -.07)); n0 = set(D.objects); modell('metal_toolbox', (2.2, -3.75, .25), -.5, 1.1); modell('Drill_01', (1.5, -4.05, .25), 2.4, 1.15); kabel([(-3.6, -2.9), (-2.6, -3.2), (-1.7, -2.9), (-.9, -3.3), (-.3, -3.9), (.4, -4.3), (1.2, -4.75), (2.3, -4.7), (3.6, -4.9)]); eimer(.1, -3.45, '#e9e7e2', .14, .27); eimer(.42, -3.7, '#e2500f', .12, .23); teil('rest', [o for o in D.objects if o not in n0])
    # Rückwand
    w = 'blau' if f else 'grau_putz'
    teil('m', kisten('rueck', [(BX0-.1, TB[0], 0, .2, 0, H), (TB[0], TB[1], 0, .2, TB[2], H), (TB[1], FL[0], 0, .2, 0, H)], w))
    if f:
        teil('f', kisten('fliesen', [(a, b, -.009, 0, c, d) for a, b, c, d in b_fliesen()], 'fliese', .0025, 2), kiste(FL[0], FL[1], -.004, .2, 0, H, 'fuge'))
        # Waschplatz
        becken = kiste(2.16, 3.04, -.47, -.01, .8, .915, 'lack:#f5f4f1:.1', .022, 5); mulde = kiste(2.27, 2.93, -.42, -.13, .83, 1.0, 'lack:#f5f4f1:.1', .035, 6); bo = becken.modifiers.new('mulde', 'BOOLEAN'); bo.object = mulde; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'; mulde.hide_render = True
        teil('f', becken, kiste(2.17, 3.03, -.455, -.01, .4, .6, 'eiche_glatt', .003), kiste(2.17, 3.03, -.455, -.01, .606, .792, 'eiche_glatt', .003), kiste(2.18, 3.02, -.44, -.01, .41, .79, 'lack:#22262a:.6'), zyl(2.6, -.27, .83, .836, .022, 'metall:#cfd3d5'))
        ar = 'metall:#b98a55'; teil('f', rohr([(2.6, -.01, 1.1), (2.6, -.15, 1.1), (2.6, -.175, 1.095), (2.6, -.185, 1.075), (2.6, -.185, 1.06)], .011, ar), zyl(2.73, -.03, 1.09, 1.11, .019, ar, rx=0), rohr([(2.73, -.02, 1.1), (2.73, -.055, 1.1), (2.73, -.06, 1.135)], .006, ar), zyl(2.27, -.2, .915, 1.03, .03, 'lack:#3b2b20:.12'), zyl(2.27, -.2, 1.03, 1.05, .012, 'lack:#15181a:.4'), rohr([(2.27, -.2, 1.05), (2.27, -.2, 1.075), (2.27, -.235, 1.075)], .004, 'lack:#15181a:.4'))
        teil('f', rohr([(1.92, -.01, 1.16), (1.92, -.055, 1.16), (2.1, -.055, 1.16), (2.1, -.01, 1.16)], .006, ar), polster(1.925, 2.095, -.075, -.035, .66, 1.175, 'stoff:#e9e4da', .016, .004, .006, 3), rohr([(2.93, -.17, .915), (2.95, -.16, 1.0)], .003, 'lack:#d9d2c2:.6') if False else [])
        bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=.4, depth=.012, location=(2.6, -.026, 1.72), rotation=(math.pi/2, 0, 0)); o = C.object; o.data.materials.append(mat('spiegel')); teil('f', o)
        bpy.ops.mesh.primitive_torus_add(major_radius=.402, minor_radius=.0065, major_segments=96, location=(2.6, -.03, 1.72), rotation=(math.pi/2, 0, 0)); o = C.object; o.data.materials.append(mat(ar)); o.data.shade_smooth(); teil('f', o)
        if abend: flaechenlicht(2.68, -.3, H-.04, 1.7, .05, 15, '#fff0dd', (0, .3, -1))
    else:
        teil('f', kiste(FL[0], FL[1], 0, .2, 0, H, 'gips_gruen'), *[rohr([(x, -.01, .5), (x, -.07, .5)], .018, 'metall:#c98a52') for x in (2.45, 2.75)], rohr([(2.6, -.005, .38), (2.6, -.1, .38)], .035, 'lack:#8d9194:.5'), kisten('gf', [(x-.04, x+.04, -.0012, 0, 0, H) for x in (3,)], 'spachtel'))
    if f:
        a, b, c = TB; teil('s', kisten('tz', [(a, a+.07, -.02, .12, 0, c), (b-.07, b, -.02, .12, 0, c), (a+.07, b-.07, -.02, .12, c-.07, c)], 'lack:#9aa1a5:.4', .004), kiste(a+.07, b-.07, .0, .06, .005, c-.07, 'lack:#b9bfc2:.38', .003), kiste(a+.17, a+.19, -.07, -.05, .98, 1.02, 'metall:#d5d8da'), kiste(a+.14, a+.3, -.07, -.05, 1.0, 1.02, 'metall:#d5d8da', .006), kiste(a+.14, a+.2, -.004, 0, .86, 1.08, 'metall:#d5d8da', .002), kiste(b-.42, b-.12, -.05, 0, c-.15, c-.09, 'metall:#b9bec1', .006))
        x, z = (a+b)/2, c+.24; teil('s', kiste(x-.2, x+.2, -.05, -.002, z-.1, z+.1, 'lack:#e9ebea:.4', .006), netz('flucht', [(x-.19, -.0515, z-.09), (x+.19, -.0515, z-.09), (x+.19, -.0515, z+.09), (x-.19, -.0515, z+.09)], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], 'bild:notausgang.png:%s' % (2.0 if abend else .75)))
        teil('m', dose(TB[1]+.2, 1.08, 0, 'schalter'), dose(TB[1]+.2, .32, 0, n=2), dose(.9, .32, 0, n=2))
    else: teil('rest', kiste(TB[0], TB[1], .18, .2, 0, TB[2], 'lack:#22272b:.9'))
    # linke Wand
    if not f:
        teil('rest', cprofil([(BX0-.06, y) for y in B_STAENDER], 0, H, False), kisten('uw', [(BX0-.115, BX0-.005, BY0, 0, 0, .004), (BX0-.006, BX0-.004, BY0, 0, 0, .04), (BX0-.115, BX0-.005, BY0, 0, H-.004, H), (BX0-.006, BX0-.004, BY0, 0, H-.04, H)], 'stahl'))
    else: teil('t', *[kiste(BX0-.0125, BX0, b, a, 0, H, 'wand') for a, b in B_PLATTEN])
    # rechte Wand mit Fenstern
    teil('p', lochwand(BX1, BX1+.3, BY0, .3, 0, H+.2, FB, 'putz' if f else 'ziegel')); n0 = set(D.objects); fenster(BX1, FB); teil('rest', [o for o in D.objects if o not in n0]); hof()
    if f:
        for x0, x1, y0, y1 in WOLKEN: teil('a', kiste(x0, x1, y0, y1, H-.085, H-.045, 'akustik', .006, 3), kiste((x0+x1)/2-.6, (x0+x1)/2+.6, (y0+y1)/2-.022, (y0+y1)/2+.022, H-.088, H-.084, 'licht:#ffe3bf:%s' % (16 if abend else .9)))
    n0 = set(D.objects)
    if moebel is not None: MOEBEL[moebel]()
    teil('x', [o for o in D.objects if o not in n0 and o.type != 'LIGHT'])
    licht(not abend, [(BX1+.2, *q) for q in FB])
    if abend:
        flaechenlicht(-.2, -.75, H-.1, 3.4, .06, 40, '#ffeedb', (0, .42, -1)); flaechenlicht(0, -3.4, H-.1, 5, 3.4, 50, '#fff7ee'); flaechenlicht(0, -3.4, 2.2, 6, 5, 18, '#fff3e6', (0, 0, 1))
    else: flaechenlicht(0, BY0+.1, 1.8, 6, 2.2, 48, '#eef3f8', (0, 1, -.05))
def kamB(): return kamera(.05, -6.75, 1.5, 1920, 1200, 19.5, -.12, -.03)

# Einrichtung je Branche (Reihenfolge wie BRANCHEN in app.js). FUSS = Grundriss als Rechtecke/Kreise für die Kreidelinien
SW = 'lack:#1d2227:.4'; CH = 'metall:#d5d8da'
def rollen(L, x, y, n=5, r=.27, z=.06, w0=.3, m=CH):
    """Fußkreuz mit Doppelrollen"""
    for i in range(n):
        a = w0+i*2*math.pi/n; c, q = math.cos(a), math.sin(a); L.append(rohr([(x+.03*c, y+.03*q, z+.045), (x+r*.6*c, y+r*.6*q, z+.03), (x+r*c, y+r*q, z+.01)], .015, m))
        for d in (-.013, .013): bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=.027, depth=.017, location=(x+r*c-q*d*1.2, y+r*q+c*d*1.2, .027), rotation=(math.pi/2, 0, a)); o = C.object; o.data.materials.append(mat(SW)); k = o.modifiers.new('b', 'BEVEL'); k.width = .004; k.segments = 3; L.append(o)
def stifte(x, y, z):
    for i, (f, w, d) in enumerate((('#e2500f', .16, .4), ('#17466d', -.14, 2.1), ('#2b2d30', .1, 4.0), ('#d8b45a', -.19, 5.3))): o = zyl(0, 0, 0, .155, .0036, f'lack:{f}:.4', n=12); o.location = (x+.012*math.cos(d), y+.012*math.sin(d), z+.085); o.rotation_euler = (w, w*.8, d)
def lampe_tisch(x, y, z, an): zyl(x, y, z, z+.012, .055, 'metall:#b98a55'); zyl(x, y, z+.01, z+.2, .006, 'metall:#b98a55'); o = zyl(x, y, z+.18, z+.36, .115, 'licht:#ffe6c4:%s' % (5 if an else .55), .085, 64, offen=True); (punkt(x, y, z+.27, 10, r=.06) if an else None)
def m_praxis():
    g = 'leder:#e3dccd'; L = [polster(-.98, .3, -.34, .34, .68, .765, g, .032, .006, .0012, 1), polster(.32, .98, -.34, .34, .68, .765, g, .032, .006, .0012, 2), kiste(-.92, .28, -.29, .29, .655, .683, 'lack:#2a2f33:.5', .004), kiste(.34, .93, -.29, .29, .655, .683, 'lack:#2a2f33:.5', .004), kisten('holm', [(-.9, .9, s*.2-.02, s*.2+.02, .6, .655) for s in (-1, 1)], 'lack:#eceae6:.35', .004)]
    for x in (-.62, .62): L += [kiste(x-.05, x+.05, -.07, .07, .33, .62, CH, .01), kiste(x-.07, x+.07, -.095, .095, .08, .38, 'lack:#eceae6:.3', .014, 4), kiste(x-.05, x+.05, -.33, .33, .035, .085, 'lack:#eceae6:.3', .012, 4)]+[zyl(x, q, 0, .04, .022, SW) for q in (-.3, .3)]
    L += [kisten('quer', [(-.62, .62, -.03, .03, .045, .08)], 'lack:#eceae6:.3', .006), tuch(-.97, .15, -.25, .25, .772, 'lack:#fbfaf6:.8', (.0, 0, 0, 0), .0035, 4, .0012), zyl(-1.02, 0, .62, .66, .05, 'lack:#fbfaf6:.8')]; gruppe(L, -.5, -2.0, .06)
    kugel(1.55, -1.55, .325, .325, 'leder:#d9552a')
    L = [polster(-.19, .19, -.19, .19, .46, .54, 'leder:#2a2e31', .04, .008, .001), zyl(0, 0, .1, .46, .014, CH), zyl(0, 0, .12, .3, .025, SW), zyl(0, 0, .445, .46, .12, SW)]; rollen(L, 0, 0, 5, .25); gruppe(L, .95, -2.75)
    pflanze(-1.75, -.5, 1.65, sd=1)
    # Regal mit Handtüchern
    x0, y0 = .98, -.42; kisten('reg', [(x0, x0+.02, y0, -.03, 0, .92), (x0+.6, x0+.62, y0, -.03, 0, .92)]+[(x0+.02, x0+.6, y0, -.03, z, z+.02) for z in (.06, .34, .62, .9)], 'eiche_glatt', .002)
    for z, f in ((.36, '#e9e4da'), (.64, '#9db0ad')):
        for i in range(3):
            for j in range(2 if i < 2 else 1): o = zyl(x0+.12+i*.17, -.22, 0, .3, .06, 'stoff:'+f); o.rotation_euler = (math.pi/2, 0, 0); o.location = (x0+.12+i*.17+(.02 if j else 0), -.23, z+.06+j*.1)
    modell('wicker_basket_01', (x0+.3, -.22, .08), 0, 1.15); modell('ceramic_vase_02', (x0+.15, -.22, .92), 0, .7); modell('potted_plant_04', (x0+.45, -.22, .92), .5, .95)
def m_pflege():
    h = 'eiche_glatt'; L = [kiste(-1.04, -1.0, -.47, .47, .22, 1.0, h, .012, 3), kiste(1.0, 1.04, -.47, .47, .22, .82, h, .012, 3), kiste(-1.0, 1.0, -.42, .42, .33, .39, 'lack:#dcdcd9:.4', .008), polster(-.98, .98, -.44, .44, .39, .56, 'stoff:#f2f0eb', .05, .006, .003, 1)]
    L += [tuch(-.42, .98, -.45, .45, .575, 'stoff:#8fb0bb', (0, .0, .24, .2), .022, 4, .03), tuch(-.52, -.26, -.475, .475, .655, 'stoff:#f6f4ef', (.0, .0, .2, .2), .004, 9, .018), kissen(.5, .72, .17, 'stoff:#fbfaf7', (-.72, 0, .66), (0, -.12, 0), 3)]
    L += [kiste(a, b, .478, .5, c, d, h, .006) for a, b, c, d in ((-.35, .75, .72, .78), (-.35, .75, .56, .62))]+[kiste(x-.02, x+.02, .47, .492, .36, .74, 'lack:#c9cccd:.4', .004) for x in (-.3, .7)]
    for x in (-.78, .78):
        for q in (-.34, .34): L += [kiste(x-.022, x+.022, q-.022, q+.022, .12, .34, 'lack:#c9cccd:.4', .005)]; bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=.06, depth=.03, location=(x, q, .06), rotation=(math.pi/2, 0, 0)); o = C.object; o.data.materials.append(mat('lack:#3a3f43:.5')); L.append(o)
    gruppe(L, -.35, -1.75, 0)
    kiste(-1.96, -1.52, -1.66, -1.22, .08, .6, h, .006); kiste(-1.95, -1.53, -1.672, -1.655, .36, .585, h, .003); kiste(-1.95, -1.53, -1.672, -1.655, .1, .345, h, .003); kiste(-1.8, -1.68, -1.69, -1.672, .47, .48, CH, .002); kiste(-1.92, -1.56, -1.62, -1.26, 0, .08, SW)
    lampe_tisch(-1.83, -1.4, .6, ABEND); modell('potted_plant_04', (-1.62, -1.36, .6), 1, .8); modell('wheelchair_01', (1.5, -1.85, 0), -.62, .96)
    modell('modern_arm_chair_01', (1.35, -.62, 0), -.25, .95)
def m_handel():
    R = random.Random(4); ST = ['#d8d2c5', '#2c4a5e', '#b8532c', '#e9e5dc', '#5f7a6c', '#2a2e31', '#c7a25a', '#8f9ba1']
    for k, x in enumerate((-1.2, .1)):
        modell('steel_frame_shelves_01', (x, -.62, 0), 0, .0905)[0].parent.scale.z = .0765
        for e, z in enumerate((.14, .495, .846, 1.197)):
            art = (k*2+e) % 4
            if art == 0: # gestapelte Textilien
                for i in range(4):
                    zz = z+.008
                    for j in range(R.randint(2, 5)): hh = .032; f = R.choice(ST); polster(x-.43+i*.215, x-.43+i*.215+.185, -.78, -.5, zz, zz+hh, 'stoff:'+f, .012, .003, .004, i*7+j, 12); zz += hh+.001
            elif art == 1: buecher(x-.43, x+.05, -.76, z, k*3+e); modell('ceramic_vase_01', (x+.2, -.62, z), 0, .72); modell('ceramic_vase_04', (x+.36, -.6, z), 1, .7)
            elif art == 2: modell('wicker_basket_01', (x-.24, -.62, z), 0, 1.0); modell('wicker_basket_01', (x+.2, -.62, z), .1, 1.0); [polster(x-.36+i*.08+.19*(i > 2), x-.29+i*.08+.19*(i > 2), -.72, -.52, z+.05, z+.16, 'stoff:'+ST[i], .025, .004, .006, i, 12) for i in range(6)]
            else: [kiste(x-.42+i*.3, x-.42+i*.3+.26, -.8, -.46, z+j*.11, z+j*.11+.105, 'lack:%s:.75' % ['#c9a77c', '#e7e2d8', '#b98f63'][(i+j) % 3], .003) for i in range(3) for j in range(2)]
    # Kasse
    kiste(1.0, 2.1, -2.5, -1.98, .06, .95, 'lack:#eae7e0:.45', .004); kiste(1.04, 2.06, -2.46, -2.0, 0, .06, SW); kisten('kl', [(1.0+i*.05, 1.0+i*.05+.03, -2.532, -2.5, .06, .945, 2) for i in range(22)], 'eiche_fein', .002, 1); kiste(.95, 2.15, -2.57, -1.93, .95, .985, 'eiche_glatt', .003)
    kiste(1.36, 1.68, -2.235, -2.215, 1.05, 1.28, 'lack:#1b1e21:.4', .008, 3); kiste(1.49, 1.55, -2.26, -2.2, .985, 1.08, 'metall:#a9adb0', .004); kiste(1.42, 1.62, -2.31, -2.15, .985, .993, 'metall:#a9adb0', .003)
    o = kiste(-.04, .04, -.085, .085, 0, .022, SW, .006); o.location = (1.83, -2.35, 1.0); o.rotation_euler = (.35, 0, -.2); modell('calathea_orbifolia_01', (2.02, -2.1, 1.07), .4, .8, ['calathea_orbifolia_01_b']); drehkoerper([(0, 0), (.05, 0), (.066, .1), (.06, .1), (.058, .085), (0, .085)], 'lack:#b4552e:.8', 2.02, -2.1).location.z = .985
    for i, f in enumerate(('#c9a77c', '#e7e2d8')): kiste(1.06+i*.13, 1.06+i*.13+.11, -2.2, -2.06, .985, 1.22-i*.03, f'lack:{f}:.85', .002)
def buerostuhl(x, y, w, f):
    L = [polster(-.25, .25, -.24, .25, .45, .525, 'stoff:'+f, .035, .012, .002, 2), kiste(-.2, .2, -.18, .18, .435, .455, SW, .008)]
    V = [(u*.23*(1-.12*v*v), -.27-.055*(1-u*u)-.05*math.sin(v*2.2)+.09*(1-u*u)*.0, .62+v*.56) for v in [i/24 for i in range(25)] for u in [-1+j/10 for j in range(21)]]; F = [(i*21+j, i*21+j+1, i*21+22+j, i*21+21+j) for i in range(24) for j in range(20)]; o = weich('lehne', V, F, 'stoff:'+f); k = o.modifiers.new('s', 'SOLIDIFY'); k.thickness = .035; k = o.modifiers.new('b', 'BEVEL'); k.width = .012; k.segments = 3; k.limit_method = 'ANGLE'; L.append(o)
    L += [rohr([(0, -.12, .43), (0, -.33, .46), (0, -.375, .58), (0, -.385, .85)], .02, SW), zyl(0, 0, .12, .44, .016, CH), zyl(0, 0, .12, .3, .027, SW)]
    for q in (-1, 1): L += [rohr([(q*.2, -.02, .44), (q*.3, -.02, .46), (q*.31, -.02, .66)], .013, SW), polster(q*.31-.042, q*.31+.042, -.15, .12, .66, .69, SW, .014, .003, 0)]
    rollen(L, 0, 0, 5, .3, .06, .3, SW); return gruppe(L, x, y, w)
def m_buero():
    for k, x in enumerate((-1.05, .75)):
        kiste(x-.8, x+.8, -2.15, -1.4, .715, .74, 'eiche_glatt', .002)
        for a in (-.72, .72): kisten('b', [(x+a-.03, x+a+.03, -1.82, -1.74, .03, .715), (x+a-.03, x+a+.03, -2.12, -1.43, 0, .03), (x+a-.025, x+a+.025, -2.1, -1.45, .69, .715)], 'lack:#e9e9e7:.35', .004)
        kiste(x-.7, x+.7, -1.8, -1.76, .64, .69, 'lack:#e9e9e7:.35', .004)
        kiste(x-.345, x+.345, -1.6, -1.572, .865, 1.265, 'lack:#17191b:.45', .006, 3); netz('schirm', [(x-.335, -1.6005, .88), (x+.335, -1.6005, .88), (x+.335, -1.6005, 1.255), (x-.335, -1.6005, 1.255)], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], 'bild:schirm%d.png:%s' % (k+1, 1.0 if ABEND else .95)); kiste(x-.025, x+.025, -1.572, -1.555, .745, 1.08, 'metall:#a9adb0', .004); kiste(x-.12, x+.12, -1.66, -1.48, .74, .747, 'metall:#a9adb0', .003)
        kiste(x-.22, x+.22, -1.96, -1.84, .74, .75, 'lack:#dcdcd9:.5', .004); kisten('tasten', [(x-.212+i*.0283, x-.212+i*.0283+.0245, -1.952+j*.0262, -1.952+j*.0262+.0225, .75, .7545) for i in range(15) for j in range(4)], 'lack:#f4f3f0:.5', .0012, 1); polster(x+.29, x+.35, -1.95, -1.845, .74, .768, 'lack:#e9e9e7:.35', .014, .006, 0, 0, 14); polster(x+.23, x+.41, -2.0, -1.8, .7385, .7415, 'stoff:#3a4046', .001, 0, 0, 0, 8)
        buerostuhl(x+.12, -2.5, [.35, -.3][k], ['#2f4a5c', '#b5522c'][k])
    modell('desk_lamp_arm_01', (-1.68, -1.6, .83), -.6, .78); modell('stationery_supplies', (.18, -1.62, .81), 0, 1, ['stationery_supplies_pencilcup'], (.095, 0, 0)); stifte(.18, -1.62, .74); modell('clipboard', (.2, -1.98, .74), .2); buecher(1.28, 1.44, -1.72, .74, 5, .2, (.2, .26)); zyl(-.5, -1.95, .74, .83, .04, 'lack:#e7e2d8:.3', .042); rohr([(-.46, -1.95, .81), (-.43, -1.95, .8), (-.43, -1.95, .765), (-.46, -1.95, .755)], .005, 'lack:#e7e2d8:.3')
    pflanze(2.0, -.55, 1.7, sd=5); modell('modern_wooden_cabinet', (.1, -.3, 0), 0, .72)
def m_amt():
    kiste(-1.7, .7, -1.5, -.95, .06, 1.0, 'lack:#eceae5:.4', .004); kiste(-1.66, .66, -1.46, -.98, 0, .06, SW); kisten('al', [(-1.7+i*.05, -1.7+i*.05+.03, -1.532, -1.5, .06, .99, 2) for i in range(48)], 'eiche_fein', .002, 1); kiste(-1.75, .75, -1.57, -.9, 1.0, 1.035, 'lack:#23292e:.25', .003)
    kiste(-.95, -.42, -1.16, -1.135, 1.14, 1.46, 'lack:#1b1e21:.45', .008, 3); kiste(-.71, -.66, -1.17, -1.15, 1.04, 1.25, 'metall:#a9adb0', .004); kiste(-.8, -.57, -1.23, -1.05, 1.035, 1.043, 'metall:#a9adb0', .003); modell('clipboard', (-1.2, -1.32, 1.035), .2); modell('calathea_orbifolia_01', (.45, -1.2, 1.14), .4, 1.0, ['calathea_orbifolia_01_b']); drehkoerper([(0, 0), (.058, 0), (.062, .006), (.078, .125), (.08, .13), (.072, .13), (.07, .11), (0, .11)], 'lack:#e7e2d8:.7', .45, -1.2).location.z = 1.035
    for i, f in enumerate(('#17466d', '#e7e2d8', '#b8532c')): o = kiste(-.05, .05, -.001, .001, 0, .21, f'lack:{f}:.4'); o.location = (-1.58+i*.12, -1.36, 1.05); o.rotation_euler = (-.3, 0, 0); kiste(-1.635+i*.12, -1.525+i*.12, -1.39, -1.31, 1.035, 1.06, 'scheibe')
    f = 'stoff:#2f5a78'
    for k, x in enumerate((-.15, .5, 1.15, 1.8)):
        polster(x-.27, x+.27, -2.86, -2.4, .41, .475, f, .028, .012, .002, k); V = [(x+u*.26*(1-.1*v*v), -2.865-.03*(1-u*u)-.1*v, .52+v*.4) for v in [i/18 for i in range(19)] for u in [-1+j/9 for j in range(19)]]; F = [(i*19+j, i*19+j+1, i*19+20+j, i*19+19+j) for i in range(18) for j in range(18)]; o = weich('rl', V, F, f); q = o.modifiers.new('s', 'SOLIDIFY'); q.thickness = .035; q = o.modifiers.new('b', 'BEVEL'); q.width = .012; q.segments = 3; q.limit_method = 'ANGLE'
        for d in (-.2, .2): rohr([(x+d, -2.45, .4), (x+d, -2.86, .4), (x+d, -2.9, .45), (x+d, -2.93, .72)], .009, CH)
    kisten('bk', [(-.42, 2.07, -2.67, -2.61, .345, .4)], SW, .004)
    for x in (.02, 1.63): L = [kiste(x-.03, x+.03, -2.67, -2.61, .03, .36, CH, .006), kiste(x-.035, x+.035, -2.9, -2.38, .012, .035, CH, .008)]; [zyl(x, q, 0, .014, .022, SW) for q in (-2.87, -2.41)]
    pflanze(1.5, -.5, 1.75, sd=8)
def m_hotel():
    g = 'stoff:#4a5862'; n = 7
    for i in range(n): b = 2.2/n; polster(-1.4+i*b+.003, -1.4+i*b+b-.003, -.14, -.03, .02, 1.22, g, .045, .012, .003, i, 18)
    polster(-1.2, .6, -2.18, -.15, .08, .33, g, .03, .004, .002, 2); polster(-1.18, .58, -2.16, -.15, .33, .55, 'stoff:#f3f1ec', .06, .008, .003, 3); [kiste(x-.03, x+.03, y-.03, y+.03, 0, .08, SW) for x in (-1.1, .5) for y in (-2.08, -.3)]
    tuch(-1.18, .58, -2.16, -.82, .565, 'stoff:#faf9f6', (.3, .3, .26, 0), .034, 6, .04); tuch(-1.2, .6, -.98, -.74, .61, 'stoff:#f2efe8', (.24, .24, 0, 0), .018, 8, .03); tuch(-1.2, .6, -2.12, -1.6, .625, 'wolle:#b5623a', (.34, .34, .05, 0), .016, 2, .012)
    for i, x in enumerate((-.78, .18)): kissen(.72, .5, .2, 'stoff:#fdfcfa', (x, -.36, .81), (1.02, 0, .03*(i*2-1)), i+2); kissen(.46, .46, .16, 'wolle:#5b6b74' if i else 'stoff:#c9622f', (x+.1*(1-2*i), -.55, .78), (.95, 0, .12*(1-2*i)), i+6)
    for k, x in enumerate((-1.68, 1.08)):
        kiste(x-.22, x+.22, -.48, -.05, .24, .48, 'eiche_glatt', .003); kiste(x-.21, x+.21, -.488, -.478, .26, .46, 'eiche_glatt', .002); lampe_tisch(x-.04, -.26, .48, ABEND)
    modell('potted_plant_04', (1.22, -.22, .48), 0, .75); o = buecher(-1.6, -1.54, -.4, .48, 3, .18, (.16, .2))
    L = [polster(-.2, .2, -.13, .13, .06, .7, 'lack:#b5522c:.32', .05, .006, 0, 1)]+[kisten('ril', [(-.15+i*.05, -.135+i*.05, -.1385, -.128, .12, .64) for i in range(7)], 'lack:#a84a27:.35', .003, 2), rohr([(-.09, .05, .68), (-.09, .05, 1.0), (-.08, .05, 1.015), (.08, .05, 1.015), (.09, .05, 1.0), (.09, .05, .68)], .009, CH)]+[kugel(q, t, .03, .03, SW) for q in (-.15, .15) for t in (-.09, .09)]; gruppe(L, 1.4, -1.6, -.35)
def m_wohnen():
    tuch(-1.95, 1.5, -3.05, -1.05, .004, 'wolle:#cfc6b4', (0, 0, 0, 0), .0025, 5, .012); f = 'stoff:#66806f'
    polster(-1.5, .8, -1.5, -.62, .13, .33, f, .03, .004, .002, 1); polster(-1.5, .8, -.82, -.6, .2, .74, f, .06, .006, .002, 2)
    for k, (a, b) in enumerate(((-1.47, -.36), (-.34, .77))): polster(a, b, -1.53, -.8, .33, .49, f, .05, .022, .005, k+3); o = polster(-.54, .54, -.085, .085, -.22, .24, f, .07, .035, .008, k+5); o.location = ((a+b)/2, -.88, .69); o.rotation_euler = (-.2, 0, .01*(1-2*k))
    for k, (a, b) in enumerate(((-1.7, -1.49), (.79, 1.0))): polster(a, b, -1.52, -.62, .13, .6, f, .05, .008, .003, k+8)
    [zyl(x, y, 0, .13, .016, 'eiche_glatt', .022) for x in (-1.6, .9) for y in (-1.42, -.7)]
    kissen(.46, .46, .17, 'stoff:#c9622f', (.5, -1.06, .7), (1.15, .0, -.25), 3); kissen(.5, .5, .17, 'wolle:#d8d0c0', (-1.15, -1.06, .71), (1.15, 0, .2), 5); tuch(-.98, -.55, -1.53, -.95, .535, 'wolle:#d9d2c2', (0, 0, .3, 0), .011, 7, .012)
    zyl(-.3, -2.35, .37, .395, .42, 'eiche_glatt', n=96); [rohr([(-.3+.12*math.cos(a), -2.35+.12*math.sin(a), .37), (-.3+.33*math.cos(a), -2.35+.33*math.sin(a), .016)], .013, SW) for a in (.5, 2.6, 4.7)]
    modell('ceramic_vase_02', (-.1, -2.22, .395), 0, .7); o = kiste(-.12, .12, -.16, .16, 0, .018, 'lack:#e8e4da:.5', .001); o.location = (-.42, -2.4, .395); o.rotation_euler.z = .4; o = kiste(-.1, .1, -.14, .14, 0, .022, 'lack:#2f4a5c:.5', .001); o.location = (-.41, -2.4, .413); o.rotation_euler.z = .25
    rohr([(1.45, -.75, .02), (1.45, -.75, 1.45)], .009, SW); zyl(1.45, -.75, 0, .022, .15, SW); zyl(1.45, -.75, 1.36, 1.66, .2, 'licht:#ffe6c4:%s' % (4 if ABEND else .5), .15, 72, offen=True)
    if ABEND: punkt(1.45, -.75, 1.5, 18, r=.08)
    modell('mid_century_lounge_chair', (1.62, -2.1, .0), -1.05, .92); pflanze(-1.98, -.5, 1.75, sd=9)
K_ = lambda x, y, r: ['k', x, y, r]
MOEBEL = [m_praxis, m_pflege, m_handel, m_buero, m_amt, m_hotel, m_wohnen]
FUSS = [[[-1.5, -2.36, .5, -1.64], K_(1.55, -1.55, .33), K_(.95, -2.75, .24), K_(-1.75, -.55, .2)], [[-1.37, -2.23, .67, -1.27], [-1.95, -1.65, -1.5, -1.22], [1.1, -2.4, 1.9, -1.4], [.95, -1.05, 1.75, -.2]], [[-1.67, -.85, -.73, -.4], [-.37, -.85, .57, -.4], [.95, -2.57, 2.15, -1.93]],
 [[-1.85, -2.15, -.25, -1.4], [-.05, -2.15, 1.55, -1.4], K_(-.93, -2.5, .3), K_(.87, -2.5, .3), K_(2.0, -.55, .2)], [[-1.75, -1.56, .75, -.9], [-.42, -2.89, .12, -2.4], [.23, -2.89, .77, -2.4], [.88, -2.89, 1.42, -2.4], [1.53, -2.89, 2.07, -2.4]], [[-1.24, -2.22, .64, -.05], [-1.9, -.48, -1.46, -.05], [.86, -.48, 1.3, -.05], [1.2, -1.75, 1.6, -1.45]], [[-1.68, -1.5, .98, -.6], K_(-.3, -2.35, .42), K_(1.45, -.75, .16), K_(1.62, -2.1, .4), K_(-1.98, -.5, .2)]]

def werkzeug(n):  # freigestellte Farbrolle und Glättkelle, frontal vor der Wand
    s = C.scene; s.render.film_transparent = True; s.render.image_settings.color_mode = 'RGBA'; licht(False, []); s.world.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); s.world.node_tree.nodes['Background'].inputs[1].default_value = .38; flaechenlicht(1, -1.5, 1.2, 1, 1, 34, '#ffffff', (-.6, 1, -.7))
    if n == 'rolle':
        bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=.032, depth=.25, rotation=(0, math.pi/2, 0)); o = C.object; k = o.modifiers.new('b', 'BEVEL'); k.width = .008; k.segments = 4; k.limit_method = 'ANGLE'; o.data.shade_smooth(); o.data.materials.append(mat('stoff:#2f668f'))
        rohr([(-.125, 0, 0), (.15, 0, 0), (.155, -.01, -.01), (.155, -.02, -.085), (.15, -.025, -.095), (.01, -.04, -.1), (0, -.045, -.11), (0, -.06, -.2)], .0042, 'metall:#cfd3d5'); L = [zyl(0, 0, -.14, 0, .017, 'lack:#e2500f:.35', .013), zyl(0, 0, -.02, .01, .011, 'lack:#22272b:.4')]; e = gruppe(L, 0, -.06); L[0].parent.location.z = -.2
    else:
        kiste(-.14, .14, -.004, 0, -.06, .06, 'metall:#dfe3e5', .001); kiste(-.11, .11, -.012, -.004, -.012, .012, 'metall:#b9bec1', .002); o = kiste(-.07, .07, -.06, -.03, -.016, .016, 'eiche_glatt', .012, 4); [kiste(x-.006, x+.006, -.045, -.01, -.008, .008, 'metall:#b9bec1', .002) for x in (-.055, .055)]
    kamera(0, -2, -.17 if n == 'rolle' else 0, 520, 520, 36*2/.6, 0, 0)

# ---------------------------------------------------------------- Masken und Geometrie
def maske(farben, name):
    """farben: Gruppe -> (r,g,b). Alles andere schwarz."""
    s = C.scene; s.cycles.samples = 24; s.cycles.use_denoising = False; s.cycles.use_adaptive_sampling = False; s.view_settings.view_transform = 'Raw'; s.view_settings.look = 'None'; s.cycles.max_bounces = 0; s.cycles.film_exposure = 1
    for o in list(D.objects):
        if o.type == 'LIGHT': D.objects.remove(o)
    s.world.node_tree.nodes['Background'].inputs[1].default_value = 0; MM = {}
    def em(c):
        if c not in MM:
            m = D.materials.new('e'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); e = t.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*c, 1); t.links.new(e.outputs[0], t.nodes.new('ShaderNodeOutputMaterial').inputs[0]); MM[c] = m
        return MM[c]
    wo = {o.name: c for g, c in farben.items() for o in GR.get(g, [])}
    for o in D.objects:
        if o.type not in ('MESH', 'CURVE'): continue
        c = wo.get(o.name, (0, 0, 0)); al = None
        for m in o.data.materials:
            pb = next((k for k in m.node_tree.nodes if k.type == 'BSDF_PRINCIPLED'), None) if m and m.use_nodes else None
            if pb and pb.inputs['Alpha'].is_linked: al = m; break
        if al: # Blattform aus dem Alphakanal behalten
            m = al.copy(); t = m.node_tree; pb = next(k for k in t.nodes if k.type == 'BSDF_PRINCIPLED'); q = pb.inputs['Alpha'].links[0].from_socket; e = t.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*c, 1); mx = t.nodes.new('ShaderNodeMixShader'); t.links.new(q, mx.inputs[0]); t.links.new(t.nodes.new('ShaderNodeBsdfTransparent').outputs[0], mx.inputs[1]); t.links.new(e.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], next(k for k in t.nodes if k.type == 'OUTPUT_MATERIAL').inputs[0])
        else: m = em(c)
        o.data.materials.clear(); o.data.materials.append(m)
    schuss(name)
def geo():
    G = {}
    def pr(k, p): c = world_to_camera_view(C.scene, k, Vector(p)); return [round(c.x, 4), round(1-c.y, 4)]
    q4 = lambda k, L: [[pr(k, p) for p in q] for q in L]
    for f in ('quer', 'hoch'):
        neu(); k = kamA(f); g = {}; y = -DW; vorn = lambda a, b, c, d, t: [(a, t, c), (b, t, c), (b, t, d), (a, t, d)]
        yk = -6.2
        g['kreide'] = q4(k, [[(AX0, -.055, 0), (AX1, -.055, 0)], [(AX0+.1, 0, 0), (AX0+.1, yk, 0)], [(AX0+.02, -.02, 0), (AX0+.02, -.02, H)], [(AX1-.02, -.02, 0), (AX1-.02, -.02, H)]])
        g['staender'] = q4(k, [vorn(x-.04, x+.04, 0, H, -.052) for x in a_staender()]); g['seite'] = q4(k, [[(AX0-.05, t+.04, 0), (AX0+.09, t-.04, 0), (AX0+.09, t-.04, H), (AX0-.05, t+.04, H)] for t in A_SEITE if t > yk])
        X = a_staender(); g['wolle'] = q4(k, [vorn(a, b, 0, H, -.05) for a, b in zip(X, X[1:]) if b-a > .12 and not (a < T0+.1 and b > T1-.1)]+[[(AX0+.02, t-.625, 0), (AX0+.02, t, 0), (AX0+.02, t, H), (AX0+.02, t-.625, H)] for t in A_SEITE if t-.625 > yk])
        g['platten'] = q4(k, [vorn(a, b, c, d, y) for a, b, c, d in a_platten()]); g['seitplatten'] = q4(k, [[(AX0+.0955, max(yk, y-1.25*i-1.25), 0), (AX0+.0955, y-1.25*i, 0), (AX0+.0955, y-1.25*i, H), (AX0+.0955, max(yk, y-1.25*i-1.25), H)] for i in range(5)])
        g['decke'] = q4(k, [[(AX0+i*2.1, max(yk, y-(j+1)*1.9), H), (AX0+(i+1)*2.1, max(yk, y-(j+1)*1.9), H), (AX0+(i+1)*2.1, y-j*1.9, H), (AX0+i*2.1, y-j*1.9, H)] for j in range(3) for i in range(4)])
        bahnen = lambda a, b, n: [(a+(b-a)*i/n, a+(b-a)*(i+1)/n) for i in range(n)]
        g['farbe'] = q4(k, [vorn(a, b, 0, H, y) for a, b in bahnen(AX0+.1, T0, 16)]+[vorn(a, b, TH, H, y) for a, b in bahnen(T0, T1, 3)]+[vorn(a, b, 0, H, y) for a, b in bahnen(T1, AX1, 6)])
        g['dielen'] = q4(k, [[(a, c, .012), (b, c, .012), (b, d, .012), (a, d, .012)] for a, b, c, d, *_ in dielen(AX0+.1, AX1, AY0, -DW, DB, DL, sd=2) if c > yk])
        g['tuer'] = q4(k, [vorn(T0, T1, 0, TH, -.1)])[0]; G['A_'+f] = g
    neu(); k = kamB(); g = {}; yk = -6.1
    wand = lambda a, b, c, d, t=0: [(a, t, c), (b, t, c), (b, t, d), (a, t, d)]
    g['t'] = q4(k, [[(BX0, max(yk, b), 0), (BX0, a, 0), (BX0, a, H), (BX0, max(yk, b), H)] for a, b in B_PLATTEN if a > yk])
    n = 15; g['m'] = q4(k, [wand(TB[1]+(FL[0]-TB[1])*i/n, TB[1]+(FL[0]-TB[1])*(i+1)/n, 0, H) for i in range(n)]+[wand(BX0, TB[0], 0, H), wand(TB[0], TB[1], TB[2], H)])
    g['b'] = q4(k, [[(q[0], q[1], 0) for q in p] for p in sorted(b_boden(), key=lambda p: -max(q[1] for q in p)) if min(q[1] for q in p) > yk])
    g['f'] = q4(k, [wand(a, b, c, d) for a, b, c, d in b_fliesen()]); g['a'] = q4(k, [[(x0, max(yk, y0), H-.085), (x1, max(yk, y0), H-.085), (x1, y1, H-.085), (x0, y1, H-.085)] for x0, x1, y0, y1 in WOLKEN if y1 > yk])
    g['p'] = q4(k, [[(BX1, max(yk, -.55*(i+1)), 0), (BX1, -.55*i, 0), (BX1, -.55*i, H), (BX1, max(yk, -.55*(i+1)), H)] for i in range(12) if -.55*i > yk]); g['s'] = q4(k, [wand(TB[0], TB[1], 0, TB[2])])
    g['schild'] = q4(k, [wand(-1.85, 1.55, 1.75, 2.35, -.02)])[0]; g['rueck'] = q4(k, [wand(BX0, BX1, 0, H)])[0]
    def fl(u): return [(u[0], u[1], 0), (u[2], u[1], 0), (u[2], u[3], 0), (u[0], u[3], 0)] if u[0] != 'k' else [(u[1]+u[3]*math.cos(i*math.pi/16), u[2]+u[3]*math.sin(i*math.pi/16), 0) for i in range(32)]
    g['fuss'] = [q4(k, [fl(u) for u in F]) for F in FUSS]; G['B'] = g
    json.dump(G, open(os.path.join(OUT, 'geo.json'), 'w'), separators=(',', ':')); print('FERTIG geo', flush=True)

for j in JOBS:
    t = j.split(':'); n = j.replace(':', '_')
    if os.path.exists(os.path.join(OUT, n+'.png')): continue
    if t[0] == 'geo': geo(); continue
    s = neu()
    if t[0] == 'S': werkzeug(t[1]); schuss(n); continue
    if t[0] == 'A': raumA(int(t[2])); kamA(t[1]); schuss(n)
    elif t[1] in ('roh', 'fertig'): raumB(t[1] == 'fertig', t[2] == 'abend'); kamB(); schuss(n)
    elif t[1] == 'maske':
        for i, F in enumerate(({'t': (1, 0, 0), 'm': (0, 1, 0), 'b': (0, 0, 1)}, {'f': (1, 0, 0), 'a': (0, 1, 0), 'p': (0, 0, 1)}, {'s': (1, 0, 0)})): neu(); raumB(True, False); kamB(); maske(F, n+str(i))
    elif t[1].startswith('mm'): raumB(True, False, int(t[1][2:])); kamB(); maske({'x': (1, 1, 1)}, n)
    elif t[1].startswith('m'):
        raumB(True, t[2] == 'abend', int(t[1][1:])); kamB(); r = s.render; r.use_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = .3, .95, .12, .68; schuss(n)
