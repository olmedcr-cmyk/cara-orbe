"""Genera la marioneta calcetin: malla, esqueleto, animaciones, .blend y .glb.

Uso:  Blender -b --factory-startup --python build_marioneta.py
Ejes: Z arriba, la marioneta mira hacia -Y. El brazo baja hasta z=-1 para que el
encuadre a medio cuerpo nunca ensene el final del calcetin.
"""
import bpy, math, os, json, struct, sys
import numpy as np
from mathutils import Vector, Quaternion

OUT = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(OUT, "texturas")
os.makedirs(TEX, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
rng = np.random.default_rng(7)
# Calcetin a medida:  ... --python build_marioneta.py -- patron.png [salida.glb]
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PATRON = ARGS[0] if ARGS else None
SALIDA = ARGS[1] if len(ARGS) > 1 else "marioneta.glb"

# ---------------------------------------------------------------- parametros
X = Vector((1, 0, 0))
S0 = -1.0                     # donde empieza el brazo (fuera de cuadro)
H1 = 1.5                      # altura del antebrazo (tramo vertical)
RB = 0.5                      # radio de la curva de la muneca
PHI = math.radians(85)        # cuanto se dobla la muneca
S_A1 = H1 + RB * PHI          # fin de la curva
S_H = S_A1 + 0.35             # bisagra de la boca (nudillos)
S_END = S_H + 0.90            # punta del calcetin
LC = 0.55                     # longitud del cierre redondeado de la punta
S_C = S_END - LC
NA = 48                       # vertices por anillo
K = 9                         # columnas interiores de la boca
D_BOCA = 0.11                 # concavidad del interior de la boca
VT = 0.64                     # alto (en unidades) de una repeticion de la textura
M_TEJ, M_TEJ2, M_BOCA, M_LENGUA, M_OJO, M_PUPILA = range(6)


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def spine(s):
    """Punto y tangente del eje del calcetin a la distancia s desde la base."""
    if s <= H1:
        return Vector((0, 0, s)), Vector((0, 0, 1))
    if s <= S_A1:
        p = (s - H1) / RB
        return (Vector((0, -RB + RB * math.cos(p), H1 + RB * math.sin(p))),
                Vector((0, -math.sin(p), math.cos(p))))
    P1, T1 = spine(S_A1)
    return P1 + T1 * (s - S_A1), T1


def frame(s):
    P, T = spine(s)
    return P, T, T.cross(X)       # N: espalda en el brazo, arriba en la cabeza


def radios(s):
    """Semiancho (X) y semialto (N) de la seccion."""
    k = smooth(0.0, 1.25, s)                      # antebrazo ovalado que se estrecha hacia la muneca
    w = smooth(1.25, S_H + 0.1, s)                # la mano se ensancha
    a = 0.41 - 0.10 * k + 0.19 * w
    b = 0.35 - 0.09 * k + 0.15 * w
    if s > S_C:
        u = min(1.0, (s - S_C) / LC)
        f = max(0.0, 1 - u ** 2.4) ** (1 / 2.2)
        a *= f; b *= f
    return a, b


def holgura(s, th):
    """Factor de radio: arrugas del calcetin en la muneca y en el brazo, y bultos suaves."""
    zm = smooth(0.75, 1.15, s) * (1 - smooth(S_A1 - 0.1, S_A1 + 0.25, s))
    zp = smooth(0.2, 0.5, s) * (1 - smooth(0.7, 0.9, s))
    zb = smooth(0.1, 0.6, s) * (1 - smooth(S_A1, S_H, s))
    f = 0.050 * zm * math.sin(2 * math.pi * s / 0.21 + 1.6 * math.sin(th + 0.7))
    f += 0.030 * zp * math.sin(2 * math.pi * s / 0.17 + math.sin(2 * th))
    f += zb * (0.040 * math.sin(3.1 * s + 1.0) * math.cos(th - 0.8) + 0.028 * math.sin(5.3 * s + 2 * th))
    return 1 + f


def desvio(s):
    """El brazo no sube recto: se ladea un poco, como un brazo de verdad."""
    k = smooth(0, 0.5, s) * (1 - smooth(H1, S_A1, s))
    return X * (0.050 * math.sin(2.2 * s) * k) + Vector((0, 0.035 * math.sin(1.7 * s + 1.0) * k, 0))


def mano(s, th, sn):
    """Relieve del dorso: nudillos junto a la bisagra y cuatro dedos hacia la punta."""
    if sn <= 0:
        return 0.0
    dedos = math.cos(4 * math.pi * math.cos(th) + math.pi)
    nud = 0.050 * math.exp(-((s - (S_H - 0.13)) / 0.10) ** 2) * (0.55 + 0.45 * dedos)
    surco = 0.016 * dedos * smooth(S_H, S_H + 0.15, s) * (1 - smooth(S_END - 0.4, S_END - 0.1, s))
    return (nud + surco) * sn


def pinch(s):
    return 0.10 * smooth(S_H, S_H + 0.25, s)


def pesos_cuerpo(s, lado):
    k1 = smooth(0.4, 1.2, s)
    k2 = smooth(H1 - 0.3, H1 + 0.5, s)
    w = {"antebrazo": 1 - k1, "muneca": k1 * (1 - k2), "cabeza": k1 * k2}
    kj = smooth(S_H, S_H + 0.3, s)
    if kj > 0 and lado in "UL":
        w["mandibula_sup" if lado == "U" else "mandibula_inf"] = w["cabeza"] * kj
        w["cabeza"] *= (1 - kj)
    return {k: v for k, v in w.items() if v > 1e-4}


class Geo:
    def __init__(self):
        self.verts, self.wts, self.tags = [], [], []
        self.faces, self.fmat, self.fuv = [], [], []

    def v(self, co, w, tag="cuerpo"):
        self.verts.append(Vector(co)); self.wts.append(w); self.tags.append(tag)
        return len(self.verts) - 1

    def f(self, idx, mat, uvs=None):
        self.faces.append(tuple(idx)); self.fmat.append(mat)
        self.fuv.append(uvs or [(0.5, 0.5)] * len(idx))

    def pelusa(self, mapa, capas, paso):
        """Capas de pelusa corta: copia las caras de tejido desplazadas a lo largo de la normal."""
        ns = [Vector() for _ in self.verts]
        for f in self.faces:
            p = [self.verts[i] for i in f]
            n = Vector()
            for a in range(len(p)):
                n += p[a].cross(p[(a + 1) % len(p)])
            for i in f:
                ns[i] += n
        ns = [n.normalized() if n.length > 1e-9 else Vector((0, 0, 1)) for n in ns]
        nf = len(self.faces)
        for l in range(capas):
            dup = {}
            for fi in range(nf):
                if self.fmat[fi] not in mapa:
                    continue
                idx = []
                for i in self.faces[fi]:
                    if i not in dup:
                        dup[i] = self.v(self.verts[i] + ns[i] * (paso * (l + 1)), self.wts[i], self.tags[i])
                    idx.append(dup[i])
                self.f(idx, mapa[self.fmat[fi]] + l, self.fuv[fi])

    def hebras(self, mapa, n, nf0, largo=0.04):
        """Pelos sueltos largos: cintas finas que nacen del tejido y caen un poco por su peso."""
        cand = [fi for fi in range(nf0) if self.fmat[fi] in mapa]
        area = []
        for fi in cand:
            p = [self.verts[i] for i in self.faces[fi]]
            area.append((p[1] - p[0]).cross(p[-1] - p[0]).length + 1e-9)
        area = np.array(area); area /= area.sum()
        for fi in rng.choice(cand, size=n, p=area):
            idx = self.faces[fi]
            p = [self.verts[i] for i in idx]
            w = rng.dirichlet(np.ones(len(idx)))
            base = Vector()
            for pi, wi in zip(p, w):
                base += pi * float(wi)
            nrm = (p[1] - p[0]).cross(p[-1] - p[0])
            if nrm.length < 1e-9:
                continue
            nrm.normalize()
            src = idx[int(np.argmax(w))]
            L = float(np.clip(rng.lognormal(math.log(largo), 0.55), 0.02, 0.17))
            t = Vector(rng.normal(size=3).tolist()); t = t - nrm * t.dot(nrm)
            if t.length < 1e-6:
                continue
            t.normalize(); lado = nrm.cross(t)
            rizo = float(rng.uniform(0.4, 1.4))
            filas = []
            for k in range(4):
                u = k / 3
                c = base + nrm * (L * u) + t * (L * rizo * u * u) + Vector((0, 0, -1)) * (L * 0.35 * u * u)
                if k < 3:
                    a = lado * (0.0011 * (1 - 0.7 * u))
                    filas.append((self.v(c - a, self.wts[src], self.tags[src]),
                                  self.v(c + a, self.wts[src], self.tags[src])))
                else:
                    punta = self.v(c, self.wts[src], self.tags[src])
            m = mapa[self.fmat[fi]]
            for k in range(2):
                self.f((filas[k][0], filas[k][1], filas[k + 1][1], filas[k + 1][0]), m)
            self.f((filas[2][0], filas[2][1], punta), m)

    def casquete(self, c, r, d, ang, mat, w, tag, nu=20, nv=8):
        """Casquete esferico de radio r alrededor de la direccion d (ang=pi: esfera)."""
        d = d.normalized(); e1 = d.orthogonal().normalized(); e2 = d.cross(e1)
        top = self.v(c + d * r, w, tag)
        rings = []
        cerrada = ang >= math.pi - 1e-6
        for iv in range(1, (nv - 1 if cerrada else nv) + 1):
            p = ang * iv / nv
            rings.append([self.v(c + (e1 * math.cos(2 * math.pi * iu / nu) +
                                      e2 * math.sin(2 * math.pi * iu / nu)) * (r * math.sin(p))
                                 + d * (r * math.cos(p)), w, tag) for iu in range(nu)])
        uv = lambda iu, iv: (2 * iu / nu, iv / nv)
        for iu in range(nu):
            j = (iu + 1) % nu
            self.f((top, rings[0][iu], rings[0][j]), mat, [uv(iu + .5, 0), uv(iu, 1), uv(iu + 1, 1)])
            for iv in range(len(rings) - 1):
                self.f((rings[iv][iu], rings[iv + 1][iu], rings[iv + 1][j], rings[iv][j]), mat,
                       [uv(iu, iv + 1), uv(iu, iv + 2), uv(iu + 1, iv + 2), uv(iu + 1, iv + 1)])
        if cerrada:
            bot = self.v(c - d * r, w, tag)
            for iu in range(nu):
                self.f((rings[-1][iu], bot, rings[-1][(iu + 1) % nu]), mat,
                       [uv(iu, nv - 1), uv(iu + .5, nv), uv(iu + 1, nv - 1)])

    def to_object(self, name, mats):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in self.verts], [], self.faces)
        me.polygons.foreach_set("material_index", self.fmat)
        me.polygons.foreach_set("use_smooth", [True] * len(self.faces))
        uvl = me.uv_layers.new(name="UVMap")
        uvl.data.foreach_set("uv", [c for uvs in self.fuv for uv in uvs for c in uv])
        me.update()
        for m in mats:
            me.materials.append(m)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        groups = {}
        for i, w in enumerate(self.wts):
            tot = sum(w.values())
            assert tot > 0, f"vertice {i} sin pesos"
            for bone, val in w.items():
                if bone not in groups:
                    groups[bone] = ob.vertex_groups.new(name=bone)
                groups[bone].add([i], val / tot, "REPLACE")
        return ob


# ---------------------------------------------------------------- cuerpo
def seg(a, b, ds):
    n = max(1, round((b - a) / ds))
    return [a + (b - a) * k / n for k in range(n)]


S = seg(S0, .2, .07) + seg(.2, H1, .04) + seg(H1, S_A1, .04) + seg(S_A1, S_H, .05)
IH = len(S)                                   # indice del anillo de la bisagra
S += seg(S_H, S_C, .06)
NT = 10
S += [S_C + LC * (1 - math.cos(math.pi / 2 * k / NT) ** 2.2) ** (1 / 2.4) for k in range(NT)]
NR = len(S)
HALF = NA // 2

g = Geo()
U = []          # U[i][j]: anillo i; en la boca, j=0 y j=HALF son el labio superior
LO = {}         # LO[(i, j)]: copia del labio inferior
RIMX, RIMX_L = [], []
XN = []          # coordenadas locales (x, n) de cada vertice del anillo, para las UV de la punta
for i, s in enumerate(S):
    P, T, N = frame(s)
    a, b = radios(s)
    pz = pinch(s)
    bl = b * (1 - 0.15 * smooth(S_H, S_H + 0.3, s))        # mandibula inferior mas fina
    kl = 1 - 0.12 * smooth(S_H, S_H + 0.3, s)              # el pulgar es mas estrecho que los dedos
    RIMX.append(a * (1 - pz)); RIMX_L.append(a * (1 - pz) * kl)
    P = P + desvio(s)
    ring = []
    XN.append([])
    for j in range(NA):
        th = 2 * math.pi * j / NA
        sn = 0.0 if j in (0, HALF) else math.sin(th)
        hg = holgura(s, th)
        x = a * math.cos(th) * (1 - pz * math.exp(-abs(sn) / 0.22)) * hg
        co = P + X * (x * (kl if sn < 0 else 1)) + N * ((b if sn >= 0 else bl) * sn * hg + mano(s, th, sn))
        XN[-1].append(((co - P).dot(X), (co - P).dot(N)))
        ring.append(g.v(co, pesos_cuerpo(s, "U" if sn >= 0 else "L")))
        if sn == 0.0 and i > IH:
            LO[(i, j)] = g.v(P + X * (x * kl), pesos_cuerpo(s, "L"))
    U.append(ring)


def up(i, j): return U[i][j % NA]
def low(i, j): return LO.get((i, j % NA), U[i][j % NA])


def uvc(i, jj):
    """UV del cuerpo: cilindrica, y en la punta pasa a proyeccion plana para que el dibujo no se apriete."""
    w = smooth(S_END - 0.34, S_END - 0.06, S[i])
    x, n = XN[i][jj % NA]
    return ((1 - w) * 3 * jj / NA + w * (1.5 + x / .8), (1 - w) * S[i] / VT + w * (S_C / VT + .9 + n / VT))


UV_POLO = (1.5, S_C / VT + .9)
for i in range(NR - 1):
    for j in range(NA):
        get = up if j < HALF else low
        uv = [uvc(i, j), uvc(i, j + 1), uvc(i + 1, j + 1), uvc(i + 1, j)]
        g.f((get(i, j), get(i, j + 1), get(i + 1, j + 1), get(i + 1, j)), M_TEJ, uv)

P_END = spine(S_END)[0]
PU = g.v(P_END, {"mandibula_sup": 1})
PL = g.v(P_END, {"mandibula_inf": 1})
for j in range(NA):
    get, pole = (up, PU) if j < HALF else (low, PL)
    g.f((get(NR - 1, j), get(NR - 1, j + 1), pole), M_TEJ,
        [uvc(NR - 1, j), uvc(NR - 1, j + 1), UV_POLO])


# interior de la boca: dos placas que comparten la linea de la bisagra
def prof_boca(s):
    return math.sin(math.pi * min(1, max(0, (s - S_H) / (S_END - S_H)))) ** 0.7


def placa(sign, lado, rim, rimx):
    rows = []
    for i in range(IH, NR):
        P, T, N = frame(S[i])
        row = [rim(i, 0)]
        for c in range(1, K + 1):
            sc = 1 - 2 * c / (K + 1)
            if i == IH:
                row.append(HINGE[c])
            else:
                co = P + X * (rimx[i] * sc) + N * (sign * D_BOCA * prof_boca(S[i]) * (1 - sc * sc))
                row.append(g.v(co, pesos_cuerpo(S[i], lado)))
        row.append(rim(i, HALF))
        rows.append(row)
    return rows


P_H = spine(S_H)[0]
HINGE = {c: g.v(P_H + X * (RIMX[IH] * (1 - 2 * c / (K + 1))), {"cabeza": 1}) for c in range(1, K + 1)}
pu = placa(+1, "U", up, RIMX)
pl = placa(-1, "L", low, RIMX_L)
for r in range(len(pu) - 1):
    for c in range(K + 1):
        g.f((pu[r][c], pu[r + 1][c], pu[r + 1][c + 1], pu[r][c + 1]), M_BOCA)
        g.f((pl[r][c], pl[r][c + 1], pl[r + 1][c + 1], pl[r + 1][c]), M_BOCA)
for c in range(K + 1):
    g.f((pu[-1][c], PU, pu[-1][c + 1]), M_BOCA)
    g.f((pl[-1][c], pl[-1][c + 1], PL), M_BOCA)

# lengua
P, T, N = frame(S_H + 0.40)
c_l = P - N * (D_BOCA * 0.75)
i0 = len(g.verts)
g.casquete(c_l, 1.0, N, math.pi, M_LENGUA, {"mandibula_inf": 1}, "lengua", nu=16, nv=8)
for i in range(i0, len(g.verts)):
    d = g.verts[i] - c_l
    dx, dt, dn = d.dot(X), d.dot(T), d.dot(N)
    surco = 0.014 * math.exp(-(dx * 0.19 / 0.035) ** 2) * max(0.0, dn) * (1 - smooth(0.5, 0.95, dt))
    # lengua de fieltro: plana, alargada, con un surco cosido en el centro
    g.verts[i] = c_l + X * (dx * 0.19) + T * (dt * 0.34 + 0.03) + N * (dn * 0.038 - surco)

# ojos de fieltro con una cuenta negra
P, T, N = frame(S_H + 0.10)
OJOS = {}
for lado, sx, r, alto in (("izq", 1, 0.235, 0.36), ("der", -1, 0.205, 0.39)):
    c = P + N * alto + X * (sx * (r - 0.02)) + T * (0.04 if sx < 0 else 0)
    mira = (T + N * 0.16 - X * (sx * 0.14)).normalized()
    OJOS[lado] = (c, r, mira)
    g.casquete(c, r, mira, math.pi, M_OJO, {"ojo_" + lado: 1}, "ojo_" + lado, nu=24, nv=14)
    g.casquete(c + mira * (r * 1.0), r * 0.27, mira, math.pi, M_PUPILA, {"ojo_" + lado: 1}, "ojo_" + lado,
               nu=12, nv=8)

# ---------------------------------------------------------------- gorro
h = Geo()
Pm, Tm, Nm = frame(S_A1 - 0.04)
A = Vector((0.16, 0.22, 1.0)).normalized()
Q = Pm + Nm * 0.20 + Vector((0, 0.04, 0))
e1 = A.orthogonal().normalized(); e2 = A.cross(e1)
R0, HH, NH = 0.43, 0.62, 32
perfil = [(0.95, 0.04), (1.02, -0.01), (1.09, 0.02), (1.11, 0.08), (1.09, 0.14), (1.02, 0.17)]
for k in range(1, 11):
    u = k / 11
    perfil.append(((1 - u ** 2.2) ** (1 / 2.2), 0.17 + (HH - 0.17) * u))
atras = (Vector((0, 1, 0)) - A * A.y).normalized()
hr = []
for rr, hh in perfil:
    cen = Q + A * hh + atras * (0.10 * (hh / HH) ** 2)
    hr.append([h.v(cen + (e1 * math.cos(2 * math.pi * j / NH) + e2 * math.sin(2 * math.pi * j / NH)) * (R0 * rr),
                   {"cabeza": 1}, "gorro") for j in range(NH)])
for i in range(len(hr) - 1):
    for j in range(NH):
        uv = [(4 * j / NH, perfil[i][1] / .5), (4 * (j + 1) / NH, perfil[i][1] / .5),
              (4 * (j + 1) / NH, perfil[i + 1][1] / .5), (4 * j / NH, perfil[i + 1][1] / .5)]
        h.f((hr[i][j], hr[i][(j + 1) % NH], hr[i + 1][(j + 1) % NH], hr[i + 1][j]), 0, uv)
top = h.v(Q + A * (HH + 0.01) + atras * 0.10, {"cabeza": 1}, "gorro")
for j in range(NH):
    h.f((hr[-1][j], hr[-1][(j + 1) % NH], top), 0,
        [(4 * j / NH, HH / .5), (4 * (j + 1) / NH, HH / .5), (4 * (j + .5) / NH, (HH + .02) / .5)])


# ---------------------------------------------------------------- texturas
def guardar(nombre, rgb, color=True, alfa=None):
    """Guarda la textura (JPEG si es opaca, PNG si lleva alfa) y la carga como archivo."""
    n = rgb.shape[0]
    img = bpy.data.images.new(nombre, n, n, alpha=alfa is not None)
    px = np.ones((n, n, 4), np.float32); px[..., :3] = np.clip(rgb, 0, 1)
    if alfa is not None:
        px[..., 3] = alfa
    if not color:
        img.colorspace_settings.name = "Non-Color"     # antes de escribir los pixeles
    img.pixels.foreach_set(px.ravel())
    ext, fmt = (".png", "PNG") if alfa is not None else (".jpg", "JPEG")
    ruta = os.path.join(TEX, nombre + ext)
    img.filepath_raw = ruta; img.file_format = fmt
    try:
        img.save(quality=90)
    except TypeError:
        img.save()
    bpy.data.images.remove(img)
    img = bpy.data.images.load(ruta)
    if not color:
        img.colorspace_settings.name = "Non-Color"
    return img


def relieve_a_normal(Hm, k):
    n = Hm.shape[0]
    dx = (np.roll(Hm, -1, 1) - np.roll(Hm, 1, 1)) * n / 2
    dy = (np.roll(Hm, -1, 0) - np.roll(Hm, 1, 0)) * n / 2
    v = np.dstack([-k * dx, -k * dy, np.ones_like(Hm)])
    v /= np.linalg.norm(v, axis=2, keepdims=True)
    return v * .5 + .5


def fibras(n, largo, eje=0):
    """Ruido estirado en una direccion (fibras del hilo), normalizado a 0..1 y repetible."""
    r = rng.random((n, n)).astype(np.float32)
    s = sum(np.roll(r, k, eje) for k in range(largo)) / largo
    return np.clip((s - s.mean()) / (s.std() * 4) + .5, 0, 1)


def tex_punto(n=1024, celdas=32):
    """Punto jersey fino: relieve del hilo, variacion por puntada e indices de puntada."""
    y, x = np.mgrid[0:n, 0:n] / n
    gx, gy = x * celdas, y * celdas
    cx, cy = gx % 1, gy % 1
    leg = np.abs(cx - .5)
    hebra = (.5 + .5 * np.cos(2 * np.pi * (cy - .9 * leg))) ** .8
    env = np.abs(np.sin(2 * np.pi * cx)) ** .45
    H = np.clip(env * hebra * (1 + .10 * np.sin(2 * np.pi * (3 * cy + 5 * leg))), 0, 1)
    tabla = rng.random((celdas, 2 * celdas)).astype(np.float32)
    fila = np.floor(gy - .9 * leg).astype(int) % celdas
    return H, tabla[fila, np.floor(gx * 2).astype(int) % (2 * celdas)], np.floor(gx).astype(int) % celdas, fila


def rombos(ci, fi, p=16):
    """Dibujo tejido: rombos grandes alternos y, dentro de cada uno, un rombo de linea con un punto."""
    x, y = (ci % p) - p / 2 + .5, (fi % p) - p / 2 + .5
    d = np.abs(x) + np.abs(y)
    x2, y2 = ((ci + p // 2) % p) - p / 2 + .5, ((fi + p // 2) % p) - p / 2 + .5
    d2 = np.abs(x2) + np.abs(y2)
    return d < p / 2, (np.abs(d - 4) < .5) | (np.abs(d2 - 4) < .5) | (d < 1.2) | (d2 < 1.2)


def tex_canale(n=512, celdas=8):
    y, x = np.mgrid[0:n, 0:n] / n
    gx, gy = x * celdas, y * celdas * 4
    cx, cy = gx % 1, gy % 1
    H = (.5 + .5 * np.cos(2 * np.pi * cx)) ** .7 * (.75 + .25 * np.cos(2 * np.pi * (cy - .5 * np.abs(cx - .5))))
    tabla = rng.random((celdas * 4, celdas)).astype(np.float32)
    return H, tabla[np.floor(gy).astype(int) % (celdas * 4), np.floor(gx).astype(int) % celdas]


def hexrgb(hx):
    return np.array([int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)


def lineal(hx, k=1.0):
    return [float(min(1.0, c ** 2.2 * k)) for c in hexrgb(hx)]


def color_tejido(Hm, var, base):
    """base: color (n,n,3) o hex. Anade sombra del relieve, variacion de hilo y fibras claras sueltas."""
    n = Hm.shape[0]
    if isinstance(base, str):
        base = np.broadcast_to(hexrgb(base), (n, n, 3))
    sombra = (.58 + .46 * Hm) * (1 + .14 * (var - .5) + .20 * (fibras(n, 10) - .5))
    col = base * sombra[..., None]
    mota = (rng.random((n, n)) > .985).astype(np.float32)
    mota = np.clip(sum(np.roll(mota, k, 0) for k in range(7)), 0, 1)[..., None] * .28
    return col * (1 - mota) + np.clip(base * 1.5 + .12, 0, 1) * mota


C_OSC, C_MED, C_LIN, C_VERDE = "#17424f", "#2f8494", "#a9d3d4", "#6f8a3c"
Hp, Vp, CI, FI = tex_punto()
Hc, Vc = tex_canale()
grande, linea = rombos(CI, FI)
dibujo = np.where(grande[..., None], hexrgb(C_OSC), hexrgb(C_MED))
dibujo = np.where(linea[..., None], hexrgb(C_LIN), dibujo)
if PATRON:                                   # cada puntada toma el color del pixel que le toca del patron
    _im = bpy.data.images.load(os.path.abspath(PATRON))
    _w, _h = _im.size
    _px = np.empty(_w * _h * 4, np.float32); _im.pixels.foreach_get(_px)
    _px = _px.reshape(_h, _w, 4)[..., :3]
    dibujo = _px[(FI * _h) // 32, (CI * _w) // 32]
    _m = dibujo.reshape(-1, 3).mean(0)
    _hx = lambda c: "#" + "".join(f"{int(np.clip(v, 0, 1) * 255):02x}" for v in c)
    C_MED, C_LIN = _hx(_m), _hx(_m * 1.5 + .15)
img_tej = guardar("punto_" + (os.path.splitext(os.path.basename(PATRON))[0] if PATRON else "rombos"),
                  color_tejido(Hp, Vp, dibujo))
# sombreado del punto sin color: el visor lo multiplica por el patron que se le suelte
guardar("punto_sombra", np.repeat(((.58 + .46 * Hp) * (1 + .14 * (Vp - .5)) / 1.3)[..., None], 3, 2))
img_verde = guardar("canale_verde", color_tejido(Hc, Vc, C_VERDE))
img_np = guardar("punto_normal", relieve_a_normal(Hp + .10 * fibras(1024, 10), 0.008), color=False)
img_nc = guardar("canale_normal", relieve_a_normal(Hc + .10 * fibras(512, 8), 0.035), color=False)
# fieltro (boca y lengua): fibras cortas en todas direcciones, sin trama
_f = (fibras(512, 9, 0) + fibras(512, 9, 1) + fibras(512, 3, 0)) / 3
_f = np.clip((_f - _f.mean()) / (_f.std() * 4) + .5, 0, 1)


def color_fieltro(hx):
    mota = (rng.random((512, 512)) > .99).astype(np.float32)
    mota = np.clip(sum(np.roll(mota, k, 1) for k in range(6)), 0, 1)[..., None] * .22
    base = hexrgb(hx)[None, None, :] * (.72 + .56 * _f)[..., None]
    return base * (1 - mota) + np.clip(hexrgb(hx) * 1.5 + .1, 0, 1) * mota


C_BOCA, C_LENGUA = "#5c1a2d", "#d65a72"
img_boca = guardar("fieltro_boca", color_fieltro(C_BOCA))
img_lengua = guardar("fieltro_lengua", color_fieltro(C_LENGUA))
img_nf = guardar("fieltro_normal", relieve_a_normal(_f, 0.006), color=False)
_a = rng.random((256, 256)).astype(np.float32)
img_pelusa = guardar("pelusa", np.ones((512, 512, 3), np.float32), alfa=np.kron(_a, np.ones((2, 2), np.float32)))

CAPAS, PASO = 3, 0.008
CORTES = [0.72, 0.85, 0.93]
PELUSA_GLTF = {}             # nombre de material -> (color lineal, corte) para retocar el .glb


def nodos(nombre):
    m = bpy.data.materials.new(nombre)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(bsdf.outputs[0], out.inputs[0])
    m.use_backface_culling = False
    return m, nt, bsdf


def material(nombre, color=None, img=None, normal=None, rough=0.9, tela=None, k=1.0):
    m, nt, bsdf = nodos(nombre)
    bsdf.inputs["Roughness"].default_value = rough
    if color:
        bsdf.inputs["Base Color"].default_value = (*lineal(color, k), 1)
    if img:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = img
        nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    if normal:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = normal
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.0
        nt.links.new(t.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    if tela:                                   # tejido: sin reflejo de plastico, con velo del color del hilo
        bsdf.inputs["Roughness"].default_value = 1.0
        bsdf.inputs["Specular IOR Level"].default_value = 0.08
        bsdf.inputs["Sheen Weight"].default_value = 0.4
        bsdf.inputs["Sheen Roughness"].default_value = 0.5
        bsdf.inputs["Sheen Tint"].default_value = (*lineal(tela, 1.4), 1)
    return m


def mats_pelusa(nombre, hx, claro=1.0):
    out = []
    for l in range(CAPAS):
        m, nt, bsdf = nodos(f"pelusa_{nombre}_{l + 1}")
        col = lineal(hx, claro * (0.85 + 0.6 * l / (CAPAS - 1)))          # las puntas, mas claras
        bsdf.inputs["Roughness"].default_value = 1.0
        bsdf.inputs["Specular IOR Level"].default_value = 0.0
        bsdf.inputs["Base Color"].default_value = (*col, 1)
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = img_pelusa
        lt = nt.nodes.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = CORTES[l]
        sub = nt.nodes.new("ShaderNodeMath"); sub.operation = "SUBTRACT"; sub.inputs[0].default_value = 1.0
        nt.links.new(t.outputs["Alpha"], lt.inputs[0])
        nt.links.new(lt.outputs[0], sub.inputs[1])
        nt.links.new(sub.outputs[0], bsdf.inputs["Alpha"])
        PELUSA_GLTF[m.name] = (col, CORTES[l])
        out.append(m)
    return out


m_tej = material("tejido", img=img_tej, normal=img_np, tela=C_MED)
mats = [m_tej, m_tej,
        material("boca", img=img_boca, normal=img_nf, tela=C_BOCA),
        material("lengua", img=img_lengua, normal=img_nf, tela=C_LENGUA),
        material("ojo", color="#d8d6cf", tela="#d8d6cf"),
        material("pupila", color="#070708", rough=0.12)]
mats += mats_pelusa("tejido", C_MED) + mats_pelusa("ojo", "#d8d6cf", 0.75)
mats += [material("hebra_tejido", color=C_MED, tela=C_LIN, k=1.5), material("hebra_ojo", color="#f4f3ef", tela="#ffffff")]
mats += mats_pelusa("boca", C_BOCA) + mats_pelusa("lengua", C_LENGUA)
mat_gorro = material("gorro", img=img_verde, normal=img_nc, tela=C_VERDE)

for fi, f in enumerate(g.faces):               # UV planas para el fieltro de la boca y la lengua
    if g.fmat[fi] in (M_BOCA, M_LENGUA):
        g.fuv[fi] = [(g.verts[i].x / .3, g.verts[i].y / .3) for i in f]
nf0 = len(g.faces)
g.pelusa({M_BOCA: 8 + 2 * CAPAS, M_LENGUA: 8 + 3 * CAPAS}, CAPAS, 0.004)      # fieltro: pelusa mas corta
g.pelusa({M_TEJ: 6, M_OJO: 6 + CAPAS}, CAPAS, PASO)
g.hebras({M_TEJ: 6 + 2 * CAPAS}, 420, nf0)
g.hebras({M_OJO: 7 + 2 * CAPAS}, 90, nf0, largo=0.025)
nh0 = len(h.faces)
h.pelusa({0: 1}, CAPAS, PASO)
h.hebras({0: 1 + CAPAS}, 120, nh0)
cuerpo = g.to_object("Marioneta", mats)
gorro = h.to_object("Gorro", [mat_gorro] + mats_pelusa("gorro", C_VERDE)
                    + [material("hebra_gorro", color=C_VERDE, tela=C_VERDE, k=2.0)])

# ---------------------------------------------------------------- shape keys
C_CAB = Vector((0, -1.0, 2.05))
_, T_H, N_H = frame(S_H)


def campo_apretar(p, tag):
    w = smooth(H1 - 0.3, H1 + 0.25, p.z)
    d = p - C_CAB
    return p.lerp(C_CAB + Vector((d.x * 1.16, d.y * 1.05, d.z * 0.78)), w)


def campo_sorpresa(p, tag):
    for lado, (c, r, _) in OJOS.items():
        if tag == "ojo_" + lado:
            return c + (p - c) * 1.22 + N_H * 0.05
    w = smooth(H1 - 0.3, H1 + 0.25, p.z)
    d = p - C_CAB
    return p.lerp(C_CAB + Vector((d.x * 0.96, d.y, d.z * 1.07)), w)


for ob, geo in ((cuerpo, g), (gorro, h)):
    ob.shape_key_add(name="Basis")
    for nombre, campo in (("apretar", campo_apretar), ("sorpresa", campo_sorpresa)):
        sk = ob.shape_key_add(name=nombre)
        for i, (p, tag) in enumerate(zip(geo.verts, geo.tags)):
            sk.data[i].co = campo(p, tag)

# ---------------------------------------------------------------- esqueleto
arm_data = bpy.data.armatures.new("Rig")
arm = bpy.data.objects.new("Rig", arm_data)
bpy.context.scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
P_W = spine(H1 + 0.15)[0]
huesos = [("antebrazo", Vector((0, 0, S0)), Vector((0, 0, 0.8)), None),      # pivota en el "codo", fuera de cuadro
          ("muneca", Vector((0, 0, 0.8)), P_W, "antebrazo"),
          ("cabeza", P_W, P_H, "muneca"),
          ("mandibula_sup", P_H, P_END + N_H * 0.15, "cabeza"),
          ("mandibula_inf", P_H, P_END - N_H * 0.15, "cabeza")]
for lado, (c, r, mira) in OJOS.items():
    huesos.append(("ojo_" + lado, c, c + T_H * r, "cabeza"))
for nombre, a, b, padre in huesos:
    eb = arm_data.edit_bones.new(nombre)
    eb.head, eb.tail = a, b
    eb.align_roll(X.cross((b - a).normalized()))      # eje X local = eje X global
    if padre:
        eb.parent = arm_data.edit_bones[padre]
bpy.ops.object.mode_set(mode="OBJECT")
for b in arm_data.bones:
    assert (b.matrix_local.to_3x3().col[0] - X).length < 1e-3, b.name

for ob in (cuerpo, gorro):
    ob.parent = arm
    ob.modifiers.new("Armature", "ARMATURE").object = arm

# ---------------------------------------------------------------- animaciones
# Cada clip se describe con "objetivos" por hueso y eje (grados sobre los ejes globales en reposo:
# x cabecea, y ladea, z gira). Un muelle sigue esos objetivos: da inercia, rebote y hace que la
# cabeza llegue mas tarde que la muneca, como una mano de verdad dentro del calcetin.
sc = bpy.context.scene
FPS = 24
sc.render.fps = FPS
arm.animation_data_create()
AX = {"x": X, "y": Vector((0, 1, 0)), "z": Vector((0, 0, 1))}
BOCA_INF, BOCA_SUP = 35.0, -15.0
MUELLE = {"antebrazo": (2.2, .75), "muneca": (2.6, .55), "cabeza": (2.0, .42),       # (Hz, amortiguacion)
          "mandibula_inf": (6.0, .65), "mandibula_sup": (6.0, .65), "ojo_izq": (5.0, .7), "ojo_der": (5.0, .7)}


def pose(hueso, frame_, x=0.0, y=0.0, z=0.0):
    pb = arm.pose.bones[hueso]
    q = (Quaternion(AX["z"], math.radians(z)) @ Quaternion(AX["y"], math.radians(y))
         @ Quaternion(AX["x"], math.radians(x)))
    rq = arm_data.bones[hueso].matrix_local.to_quaternion()
    pb.rotation_quaternion = rq.inverted() @ q @ rq
    pb.keyframe_insert("rotation_quaternion", frame=frame_)


def escalones(claves, n):
    """[(fotograma, valor), ...] -> un valor por fotograma (se mantiene hasta la clave siguiente)."""
    out, v, k = [], 0.0, 0
    claves = sorted(claves)
    for f in range(n):
        while k < len(claves) and claves[k][0] <= f:
            v = claves[k][1]; k += 1
        out.append(v)
    return out


def muelle(obj, hz, z):
    w = 2 * math.pi * hz
    x, v, out = obj[0], 0.0, []
    for o in obj:
        for _ in range(8):
            dt = 1 / FPS / 8
            v += (w * w * (o - x) - 2 * z * w * v) * dt
            x += v * dt
        out.append(x)
    return out


def clip(nombre, n, pistas, bucle=False):
    """pistas: {hueso: {eje: [(fotograma, valor), ...] o funcion(f)}}; n fotogramas."""
    for pb in arm.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0)
    act = bpy.data.actions.new(nombre)
    arm.animation_data.action = act
    if hasattr(act, "slots") and arm.animation_data.action_slot is None:
        arm.animation_data.action_slot = act.slots.new(id_type="OBJECT", name="Rig")
    curvas = {}
    for pb in arm.pose.bones:
        for eje in "xyz":
            src = pistas.get(pb.name, {}).get(eje)
            if src is None:
                vals = [0.0] * (n + 1)
            elif callable(src):
                vals = [src(f) for f in range(n + 1)]
            elif bucle:                              # tres vueltas y nos quedamos con la ultima: bucle limpio
                rep = [(f + k * n, v) for k in range(3) for f, v in src]
                vals = muelle(escalones(rep, 3 * n + 1), *MUELLE[pb.name])[2 * n:3 * n + 1]
                vals[-1] = vals[0]
            else:
                vals = muelle(escalones(src, n + 1), *MUELLE[pb.name])
                for k in range(8):                   # los ultimos fotogramas vuelven al reposo exacto
                    vals[n - k] *= k / 8
            curvas[(pb.name, eje)] = vals
    for f in range(n + 1):
        for pb in arm.pose.bones:
            pose(pb.name, f + 1, *(curvas[(pb.name, e)][f] for e in "xyz"))
    arm.animation_data.action = None
    tr = arm.animation_data.nla_tracks.new(); tr.name = nombre
    tr.strips.new(nombre, 1, act)


def onda(*terminos, n):
    """Suma de senos con periodos enteros dentro de n fotogramas (bucle perfecto)."""
    return lambda f: sum(a * math.sin(2 * math.pi * k * f / n + ph) for a, k, ph in terminos)


def boca_pistas(claves, extra=None):
    p = {"mandibula_inf": {"x": [(f, BOCA_INF * o) for f, o in claves]},
         "mandibula_sup": {"x": [(f, BOCA_SUP * 0.45 * o) for f, o in claves]}}
    p.update(extra or {})
    return p


N = 120
clip("reposo", N, {
    "antebrazo": {"x": onda((1.0, 1, 0), (0.4, 3, 1), n=N), "y": onda((0.9, 1, 1.3), (0.3, 2, 0), n=N)},
    "muneca": {"x": onda((2.2, 1, .6), (0.8, 2, 0), n=N), "z": onda((2.0, 1, 2), (1.0, 3, 1), n=N)},
    "cabeza": {"x": onda((1.5, 2, .4), (0.6, 5, 2), n=N), "y": onda((2.2, 1, 2.6), n=N),
               "z": onda((1.5, 2, 1), (0.5, 3, 0), n=N)},
    "mandibula_inf": {"x": lambda f: 1.0 + 1.0 * math.sin(4 * math.pi * f / N)}}, bucle=True)

SIL = [(0, .9), (4, .15), (8, .7), (11, .1), (15, 1), (20, .2), (24, .6), (27, 0), (34, .8), (38, .2),
       (42, 1), (47, .1), (51, .6), (55, .15), (59, .9), (64, 0)]
clip("hablar", 72, boca_pistas(SIL, {
    "cabeza": {"x": [(f, -6 * o) for f, o in SIL], "y": [(0, 3), (30, -4), (55, 2)]},
    "muneca": {"x": [(0, 0), (15, 7), (19, 0), (42, 7), (46, 0)], "z": [(0, 4), (24, -5), (48, 3)]},
    "antebrazo": {"x": [(f, 2.5 * o) for f, o in SIL], "y": [(0, 1.5), (36, -1.5)]}}), bucle=True)

clip("asentir", 48, {
    "cabeza": {"x": [(2, 18), (10, -4), (18, 16), (27, 0)]},
    "muneca": {"x": [(2, 8), (10, -2), (18, 7), (27, 0)]},
    "antebrazo": {"x": [(2, 2.5), (10, 0), (18, 2), (27, 0)]}})

clip("negar", 56, {
    "muneca": {"z": [(2, 22), (11, -22), (21, 18), (31, -12), (40, 0)]},
    "cabeza": {"z": [(2, 9), (11, -9), (21, 7), (31, -5), (40, 0)], "x": [(2, 4), (40, 0)]},
    "antebrazo": {"y": [(2, -2), (11, 2), (21, -2), (31, 1), (40, 0)]}})

clip("pensar", 80, {
    "cabeza": {"x": [(2, -9), (58, 0)], "y": [(2, 15), (58, 0)], "z": [(2, 6), (58, 0)]},
    "muneca": {"x": [(2, -3), (58, 0)], "z": [(2, 10), (58, 0)]},
    "antebrazo": {"y": [(2, -2), (58, 0)]},
    "ojo_izq": {"x": [(6, -18), (58, 0)], "z": [(6, 14), (58, 0)]},
    "ojo_der": {"x": [(6, -18), (58, 0)], "z": [(6, 14), (58, 0)]},
    "mandibula_inf": {"x": [(4, 3), (58, 0)]}})

clip("saludo", 64, boca_pistas([(4, .75), (46, 0)], {
    "antebrazo": {"y": [(2, 8), (12, -8), (22, 8), (32, -8), (42, 0)]},
    "muneca": {"y": [(2, 4), (12, -4), (22, 4), (32, -4), (42, 0)]},
    "cabeza": {"y": [(2, -6), (12, 6), (22, -6), (32, 6), (42, 0)], "x": [(4, -7), (46, 0)]}}))

clip("boca", 24, {"mandibula_inf": {"x": lambda f: BOCA_INF * f / 24},
                  "mandibula_sup": {"x": lambda f: BOCA_SUP * f / 24}})
for pb in arm.pose.bones:
    pb.rotation_quaternion = (1, 0, 0, 0)

# ---------------------------------------------------------------- exportar glb
tris = sum(len(p.vertices) - 2 for ob in (cuerpo, gorro) for p in ob.data.polygons)
print(f"TRIANGULOS: {tris}")
glb = os.path.join(OUT, SALIDA)
bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", export_animations=True,
                          export_animation_mode="NLA_TRACKS", export_morph=True,
                          export_morph_normal=False, export_skins=True, export_image_format="AUTO")


def retocar_glb(ruta):
    """Fija en el .glb el recorte de alfa y el color de cada capa de pelusa."""
    d = open(ruta, "rb").read()
    n = struct.unpack("<I", d[12:16])[0]
    j = json.loads(d[20:20 + n]); resto = d[20 + n:]
    for m in j["materials"]:
        if m["name"] in PELUSA_GLTF:
            col, corte = PELUSA_GLTF[m["name"]]
            m["alphaMode"] = "MASK"; m["alphaCutoff"] = corte; m["doubleSided"] = True
            pbr = m.setdefault("pbrMetallicRoughness", {})
            pbr["baseColorFactor"] = [*col, 1.0]
            assert "baseColorTexture" in pbr, m["name"] + " sin textura de alfa"
    js = json.dumps(j, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    with open(ruta, "wb") as f:
        f.write(d[:8] + struct.pack("<I", 12 + 8 + len(js) + len(resto)))
        f.write(struct.pack("<I", len(js)) + b"JSON" + js + resto)


retocar_glb(glb)
print(f"GLB: {os.path.getsize(glb) / 1e6:.2f} MB")

# ---------------------------------------------------------------- escena para render
for tr in arm.animation_data.nla_tracks:
    tr.mute = tr.name != "reposo"
sc.frame_start, sc.frame_end = 1, N

world = bpy.data.worlds.new("Mundo"); sc.world = world
try:
    world.use_nodes = True
except Exception:
    pass
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value = (0.030, 0.028, 0.045, 1)
MIRA = Vector((0, -0.75, 1.85))


def luz(nombre, loc, energia, color, size):
    d = bpy.data.lights.new(nombre, "AREA"); d.energy = energia; d.color = color; d.size = size
    o = bpy.data.objects.new(nombre, d); o.location = loc
    o.rotation_euler = (MIRA - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(o)


luz("Principal", (3.2, -4.0, 4.2), 380, (1, .97, .93), 4)
luz("Relleno", (-4.0, -3.0, 1.5), 140, (.75, .82, 1), 5)
luz("Contra", (-2.2, 3.2, 3.6), 2600, (1, .86, .98), 1.2)       # contraluz: enciende la pelusa del borde
luz("Contra2", (2.8, 2.6, 2.4), 900, (.85, .9, 1), 1.5)

cam_d = bpy.data.cameras.new("Camara"); cam_d.lens = 75
cam = bpy.data.objects.new("Camara", cam_d)
cam.location = (2.4, -5.3, 2.55)
cam.rotation_euler = (MIRA - cam.location).to_track_quat("-Z", "Y").to_euler()
cam_d.dof.use_dof = True
cam_d.dof.focus_distance = (Vector((0, -1.3, 2.1)) - cam.location).length
cam_d.dof.aperture_fstop = 4.0
sc.collection.objects.link(cam); sc.camera = cam

sc.render.engine = "CYCLES"
sc.cycles.samples = 64
sc.cycles.use_denoising = True
sc.cycles.transparent_max_bounces = 32
sc.render.resolution_x, sc.render.resolution_y = 900, 1000
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, os.path.splitext(SALIDA)[0] + ".blend"))
print("OK")
