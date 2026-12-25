"""Every LUMIS lamp on the footed walnut base of the pillow lamp: same feet, same thin White Oak line, same dotted white wall. mm, z = 0 is the table.
Shapes come from LUMIS/lampa/spec.json, lustra.py, prototip-globe-v1 and prototip-v008-bulb; the base, line, dots, bulb holder and colours from lamps-soft/lamps.py."""
import sys, os, json; D = os.path.dirname(os.path.abspath(__file__)) + "/"; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lamps import *
SPEC = json.load(open(D + "spec.json")); Z0, RING = 10., 2.8; SM = lambda x: smooth(np.asarray(x, float))


# ---------------------------------------------------------------- outlines and base
def outline(xy, cols=720):
    """Closed curve (counter-clockwise from +x) sampled evenly along its length."""
    e = np.r_[xy, xy[:1]]; u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(e, axis=0), axis=1))]; w = np.linspace(0, u[-1], cols, endpoint=False); P = np.c_[np.interp(w, u, e[:, 0]), np.interp(w, u, e[:, 1])]
    T = np.roll(P, -2, 0) - np.roll(P, 2, 0); N = np.c_[T[:, 1], -T[:, 0]]; return P, N / np.linalg.norm(N, axis=1)[:, None], u[-1]


def table(rfoot, H, dark="Black Walnut", light="White Oak", power=.75):
    """Everything below the shade. rfoot(angle) = outline where wood, line and white meet; H = height of the walnut cushion."""
    t = np.linspace(0, TAU, 20001)[:-1]; r = rfoot(t); C, N, L = outline(np.c_[r * np.cos(t), r * np.sin(t)]); b = Body(C, N, L, 0, lambda z: 1.); p = {}; Wd, Wl, Wf = wood(dark), wood(light), white(.2, name="PLA Matte inside"); zt = Z0 + H; zs = zt + RING
    d, z, al, s = pillow(H, 52); T = 2.4; di, zi = d - (T - .9) * np.cos(al), z + (T - .9) * np.sin(al); o_ = [(x + .9 * math.cos(a), y + Z0 - .9 * math.sin(a)) for x, y, a in zip(d[::3], z[::3], al[::3])]
    line = lambda y: -9.7 + (zt - y); keep = [(x, y + Z0) for x, y in zip(di, zi) if y > 3.6 and x < line(y + Z0) and y < H - 4][::3]; yt = keep[-1][1]
    sec = o_ + [(-7.3, zt), (-7.3, zt + 9.4, zt), (-7.9, zt + 10, zt), (-9.1, zt + 10, zt), (-9.7, zt + 9.4, zt), (-9.7, zt)] + [(line(yt + .5), yt + .5)] + keep[::-1] + [(-10, Z0 + 3.2), (-10, Z0)]
    B = loop("Base", [b.rows(sec)], Wd); FR = float(rfoot(np.array([math.pi / 4]))[0]) - 10.8; feet = [(FR * math.cos(math.radians(45 + 90 * i)), FR * math.sin(math.radians(45 + 90 * i))) for i in range(4)]; back = float(rfoot(np.array([math.pi / 2]))[0])
    cut(B, [cyl(6.3, 6.3, Z0, Z0 + 14, x, y) for x, y in feet], "UNION"); SC = [b.at(i / 4, -3.6, zt)[0] for i in range(4)]
    cut(B, [cyl(1.3, 1.3, Z0 - 1, Z0 + 11, x, y) for x, y in feet] + [cyl(1.7, 1.7, zt - 9, zt + 1, *q) for q in SC] + [cyl(3.3, 3.3, zt - 22, zt - 3.2, *q) for q in SC] + [prism([(-30, Z0 - 1), (12, Z0 - 1), (12, Z0 + 7.4), (-30, Z0 + 7.4)], 7.4, *b.at(.25, 0, Z0))]); p["base"] = B
    P = solid2("Bottom plate", b.rows([(-3, Z0 - 3), (-3, Z0)]), Wd); cut(P, [cyl(5.6, 7, 0, Z0 - 2.9, x, y) for x, y in feet], "UNION")
    HS = [(20.8 * math.cos(math.radians(a)), 20.8 * math.sin(math.radians(a))) for a in (30, 150, 270)]; air = [cyl(3, 3, Z0 - 5, Z0 + 1, *q) for q in [(0., 0.)] + [(7.6 * math.cos(x), 7.6 * math.sin(x)) for x in np.radians(np.arange(6) * 60)]]; ty = min(60., back - 16)
    cut(P, [cyl(1.7, 1.7, -1, Z0 + 1, x, y) for x, y in feet] + [cyl(3.4, 3.4, -1, Z0 - 4.4, x, y) for x, y in feet] + [cyl(1.7, 1.7, 0, Z0 + 1, *q) for q in HS] + air + [prism([(-1, Z0 - 5), (1, Z0 - 5), (1, Z0 + 1), (-1, Z0 + 1)], 4.4, np.array([x, ty]), np.array([1., 0.])) for x in (-6.2, 6.2)]); p["plate"] = P
    r_ = 1.2; q = [(-7, zt), (1.6, zt), (2.4, zt + .5)] + [(2.8 - r_ + r_ * math.cos(a), zt + RING - r_ + r_ * math.sin(a)) for a in np.linspace(0, math.pi / 2, 7)] + [(-7, zt + RING)]
    R = loop("Light line", [b.rows(q)], Wl); cut(R, [cyl(1.7, 1.7, zt - 1, zs + 1, *v) for v in SC]); p["ring"] = R
    p["holder"] = holder(Z0, 46., Wf, HS); p.update(bulb1(46., power)); y = back; p["cable"] = wire([((0, 0, 40), (0, 0, -8)), ((0, 26, 15), (0, 8, 0)), ((0, y - 1, 13.6), (0, 7, 0)), ((3, y + 25, 3.3), (4, 16, -1)), ((70, y + 115, 3.3), (50, 30, 0)), ((420, y + 95, 3.3), (120, -10, 0))])
    for i, (x, y) in enumerate(feet): f = cyl(5, 5, -1.2, 0, x, y); f.name = f"Felt {i}"; f.data.materials.append(plain("felt", (.05, .045, .04), .95)); p[f"felt{i}"] = f
    p["_zs"], p["_SC"], p["_pose"] = zs, SC, {"plate": Matrix.Rotation(math.pi, 4, "X")}; return p


# ---------------------------------------------------------------- the dotted wall
def dotted(F, n, zs, SC, mat, amp=NET, inner=None, spd=SPD, rs=RS, extra=None, Fin=None):
    """Open white shade. F(U, u) = surface points (…,3) for column angle U and share u of the height; n dots around; inner(U, u) = wall under the dots (mm)."""
    U = np.linspace(0, TAU, n * spd, endpoint=False); uu = np.linspace(0, 1, 3000); M = F(np.linspace(0, TAU, 180, endpoint=False)[None], uu[:, None]); rm = np.hypot(M[..., 0], M[..., 1]).mean(1); zm = M[..., 2].mean(1)
    ds = np.hypot(np.diff(rm), np.diff(zm)); ph = np.r_[0, np.cumsum(ds / (TAU * (rm[1:] + rm[:-1]) / 2 / n / 2))]; q = np.arange(0, math.ceil(ph[-1] * rs)) / rs; q = np.r_[q, ph[-1]]; u = np.interp(q, ph, uu); S = F(U[None], u[:, None]); k = len(q)
    class B_: pass
    b = B_(); b.n, b.cols = n, len(U); lean = np.arctan2(np.gradient(rm), np.gradient(zm)); b.lean = np.interp(u, uu, lean); i = np.arange(k); fade = SM(i / (2 * rs)) * (1 - SM((i - (k - 1) + 2.5 * rs) / (2 * rs))); nt = normals(S)
    zr = np.interp(u, uu, zm) - zs; er = S[..., :2] / np.linalg.norm(S[..., :2], axis=2, keepdims=True); le = (b.lean * SM(zr / 6))[:, None]      # offsets follow the calm body, not each rib: walls can never cross in a valley. Level at the foot, so the first layer is flat
    nn = np.concatenate([er * np.cos(le)[..., None], np.broadcast_to(-np.sin(le)[..., None], er.shape[:2] + (1,))], -1); thick = 1 / np.clip(np.einsum("ijk,ijk->ij", nn, nt), .6, 1)[..., None]
    h = net(b, q, fade) * amp / NET + (NET - amp) * .75 * (1 - fade[:, None]); O = S + nn * h[..., None]; O[0, :, 2] = zs; w = WALL if inner is None else inner(U[None], u[:, None])[..., None]; I = (S if Fin is None else Fin(U[None], u[:, None])) - nn * w * thick      # Fin: calmer inside, so the crests are thicker and the ribs still show when the lamp is lit
    c_, hv = (O[-1] + I[-1]) / 2, (O[-1] - I[-1]) / 2; up = S[-1] - S[-3]; up /= np.linalg.norm(up, axis=1)[:, None]; rim = np.stack([c_ + hv * math.cos(a) + up * np.linalg.norm(hv, axis=1)[:, None] * math.sin(a) for a in np.linspace(0, math.pi, 8)[1:-1]])
    st = 1 if inner is not None else 2; sel = [j for j in range(0, k - 1, st) if zr[j] > 3.] + [k - 1]; C = S[0, :, :2]; T = np.roll(C, -1, 0) - np.roll(C, 1, 0); N = np.c_[T[:, 1], -T[:, 0]]; N /= np.linalg.norm(N, axis=1)[:, None]; fl = lambda z: np.c_[C - 7. * N, np.full(len(C), z)][None]
    o = loop("Shade", [O, rim, I[sel][::-1], fl(zs + 2.4), fl(zs)], mat); o["dot_pitch_mm"] = float(TAU * rm.mean() / n)
    if inner is not None:
        t_ = np.exp(-.85 * (w[..., 0] + h - .8)); row = np.full(len(U), .25); at = np.concatenate([t_.ravel(), np.tile(row, len(rim)), np.full(len(sel) * len(U), -1.), np.tile(row, 2)]); a_ = o.data.attributes.new("T", "FLOAT", "POINT"); a_.data.foreach_set("value", at.astype(np.float32))
    if os.environ.get("SKETCH"): return o
    cut(o, [cyl(3.4, 3.4, zs, zs + 6.4, *v) for v in SC] + (extra or []), "UNION"); cut(o, [cyl(1.3, 1.3, zs - 1, zs + 5.4, *v) for v in SC]); return o


def cylinder(kind, zs, boost=1.):
    """Wave, Twist, Ribbed and Litofanie from spec.json."""
    s = SPEC["shade"]; R, Hh = s["radius"], s["height"]; q = s["shapes"][kind]
    def F(U, u):
        if kind == "litho": r = R + 0 * U * u
        else:
            env = SM((u - q["env_in"][0]) / q["env_in"][1]) * SM((1 - u) / q["env_out"]); a = q["amplitude"] * boost
            if kind == "wave": r = R * (1 + a * env * np.cos(q["lobes"] * (U + math.radians(q["twist_deg"]) * u)))
            if kind == "twist": f = q["ribs"] * (U + math.radians(q["twist_deg"]) * u); r = R * (1 + a * env * (.75 * (1 - 2 * np.arccos(np.clip(np.cos(f), -1, 1)) / math.pi) + .25 * np.cos(f)))
            if kind == "ribbed":
                pr = np.ones_like(u * 1.); P_ = q["profile"]
                for (a0, a1), (b0, b1) in zip(P_[:-1], P_[1:]): pr = np.where((u >= a0) & (u <= b0), a1 + (b1 - a1) * (1 - np.cos(math.pi * (u - a0) / (b0 - a0))) / 2, pr)
                r = R * pr * (1 + a * env * (np.sqrt((.5 + .5 * np.cos(q["ribs"] * U)) ** 1.2 + .01) - .5))
        r, th, z = np.broadcast_arrays(r, U, zs + Hh * u); return np.stack([r * np.cos(th), r * np.sin(th), z], -1)
    return F


PHOTO = json.load(open(D + "litho.json"))
def photo(W=2048, H=1024, plain_=.42, soft=70):
    """Brightness map of the sample photo, 0..1, processed as in LUMIS/lampa/litofanie.py (local contrast, auto levels). Its edges melt into the plain dotted wall."""
    a = np.fromfile(D + "litho.raw", np.uint8).reshape(2, H, W, 3).astype(np.float32) @ np.array([.299, .587, .114], np.float32); L = a[0] + .9 * (a[0] - a[1]); X, Y, w, h = PHOTO; q = L[Y + 9:Y + h - 9:2, X + 9:X + w - 9:2]; lo, hi = np.percentile(q, 1), np.percentile(q, 99)
    v = .055 + np.clip((L - lo) / max(24., hi - lo), 0, 1) ** 1.15 * .945; x, y = np.arange(W), np.arange(H); m = (SM((x - X - 4) / soft) * SM((X + w - 4 - x) / soft))[None] * (SM((y - Y - 4) / soft) * SM((Y + h - 4 - y) / soft))[:, None]; return v * m + plain_ * (1 - m)


def photo_lit():
    """The photo lamp when lit. Light through the wall falls by half for each 0.8 mm (exp(-0.85 t), the value LUMIS already uses for its pictures); t is the real wall thickness, photo and dots together."""
    m = bpy.data.materials.new("PLA Matte photo, lit"); nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new; o = N("ShaderNodeOutputMaterial"); at = N("ShaderNodeAttribute"); at.attribute_name = "T"; mx = N("ShaderNodeMixShader"); ad = N("ShaderNodeAddShader"); tr, di, tl = N("ShaderNodeBsdfTransparent"), N("ShaderNodeBsdfDiffuse"), N("ShaderNodeBsdfTranslucent")
    di.inputs[0].default_value = (.60, .585, .555, 1); vm = N("ShaderNodeVectorMath"); vm.operation = "SCALE"; vm.inputs[0].default_value = (.72, .70, .655); mu = N("ShaderNodeMath"); mu.operation = "MAXIMUM"; mu.inputs[1].default_value = 0; L(at.outputs["Fac"], mu.inputs[0]); L(mu.outputs[0], vm.inputs["Scale"]); L(vm.outputs[0], tl.inputs[0])
    L(di.outputs[0], ad.inputs[0]); L(tl.outputs[0], ad.inputs[1]); gt = N("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = -.01; L(at.outputs["Fac"], gt.inputs[0]); L(gt.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(ad.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0]); return m


CALM = float(os.environ.get("CALM", .6))
def ball(kind, zs, foot=68., mouth=64., boost=1.):
    """The pendant spheres from lustra.py, cut a little higher at the foot so they stand and print better."""
    q = SPEC["pendant"]["shapes"][kind]; R = SPEC["pendant"]["radius"]; t0, t1 = math.asin(foot / R), math.pi - math.asin(mouth / R); zc = zs + R * math.cos(t0)
    def F(U, u):
        env = SM(u / q["fade"]) * SM((1 - u) / q["fade"]) * (1 - CALM * SM((.42 - u) / .36)); a = q["amplitude"] * boost      # ribs grow slowly where the wall leans out: easier to print
        if kind == "twist": f = q["ribs"] * (U + math.radians(q["twist_deg"]) * u); d = a * env * (.5 + .5 * (.75 * (1 - 2 * np.arccos(np.clip(np.cos(f), -1, 1)) / math.pi) + .25 * np.cos(f)))
        if kind == "ribbed": d = a * env * (.5 + .5 * np.cos(q["ribs"] * U)) ** .6
        if kind == "wave": d = a * env * (.5 + .5 * np.cos(q["ribs"] * (U + math.radians(q["meander_deg"]) * np.sin(TAU * q["periods"] * u)))) ** .7
        t = t0 + (t1 - t0) * u; d, th, t = np.broadcast_arrays(d, U, t); return np.stack([(R + d) * np.sin(t) * np.cos(th), (R + d) * np.sin(t) * np.sin(th), zc - (R + d) * np.cos(t)], -1)
    return F


G = dict(H=198., BELLY=102., FOOT=68., MOUTH=59., SQUARE=3.3, TWIST=52., PLEATS=72, DEPTH=1.4); G["lo"], G["hi"] = math.sqrt(1 - (68 / 102) ** 2), math.sqrt(1 - (59 / 102) ** 2); G["A"] = G["H"] / (G["lo"] + G["hi"])
def globe_r(th, z):
    """prototip-globe-v1/source/globe_shape.py, smooth_r."""
    t = np.clip(z / G["H"], 0, 1); n = 2 + (G["SQUARE"] - 2) * (1 - SM(t * 1.02)); ph = th - math.radians(G["TWIST"]) * t; k = (np.abs(np.cos(ph)) ** n + np.abs(np.sin(ph)) ** n) ** (-1 / n)
    return G["BELLY"] * np.sqrt(np.clip(1 - ((z - G["lo"] * G["A"]) / G["A"]) ** 2, 0, 1)) * k * (1 - .045 * (n - 2))
def globe(zs, boost=1.):
    def F(U, u):
        z = G["H"] * u; th = U + math.radians(G["TWIST"]) * u; r = globe_r(th, z) + np.abs(np.sin(U * G["PLEATS"] / 2)) * G["DEPTH"] * boost * SM(z / 9) * SM((G["H"] - z) / 7); r, th, z = np.broadcast_arrays(r, th, zs + z); return np.stack([r * np.cos(th), r * np.sin(th), z], -1)
    return F


def swirl(zs, mat, turn):
    """prototip-v008-bulb: 18 twisted waves, 262 mm high, with its turning cap. Only the foot is new: it runs out into a circle, so it stands on the same base."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import lamp4; lamp4.RES = .62; import lamp8 as V; P = V.P; Ht = P["H"]
    def F(U, u):
        z = zs + (Ht - P["crown"] * (1 - V.crest(U)) - .85 - zs) * u; k = SM((z - zs - 5) / 18); r = 54. * (1 - k) + V.shade_r(U, z) * k; th = U + V.tw(z); r, th, z = np.broadcast_arrays(r, th, z); return np.stack([r * np.cos(th), r * np.sin(th), z], -1)
    tabs = []; tip = V.plug_r() - 1.6; zc = V.plug_z() + V.L.TAPER - 1.6 + V.L.TAB_UP; w = np.linspace(-1.2 / 44, 1.2 / 44, 5)
    for t in V.tab_angles():
        zz = np.array([zc - 1 - 6.6, zc - 1, zc, zc + 1.75]); ri = np.array([tip + 6.6, tip, tip, tip + 1.8]); wall = V.shade_r(np.array([t]), zz) - .35; wall[0] = ri[0] + .01; m, n = 4, 5; pt = lambda r: np.stack([r[:, None] * np.cos(t + w + V.tw(zz)[:, None]), r[:, None] * np.sin(t + w + V.tw(zz)[:, None]), np.repeat(zz[:, None], n, 1)], -1).reshape(-1, 3)
        wall = np.maximum(wall, ri + .01); v = np.concatenate([pt(wall), pt(ri)]); k = m * n; f = []
        for i in range(m - 1):
            for j in range(n - 1): c_ = i * n + j; f += [(c_, c_ + 1, c_ + n + 1, c_ + n), (k + c_, k + c_ + n, k + c_ + n + 1, k + c_ + 1)]
            f += [(i * n, (i + 1) * n, k + (i + 1) * n, k + i * n), (i * n + n - 1, k + i * n + n - 1, k + (i + 1) * n + n - 1, (i + 1) * n + n - 1)]
        for j in range(n - 1): f += [(j, k + j, k + j + 1, j + 1), ((m - 1) * n + j, (m - 1) * n + j + 1, k + (m - 1) * n + j + 1, k + (m - 1) * n + j)]
        tabs.append(V.tri(obj("tab", v, f)))
    return F, tabs, lambda W: dict(valleys=V.build_margin(mat), waves=V.build_top(W, V.STEP * turn))


# ---------------------------------------------------------------- the lamps
ROUND = lambda R: (lambda t: R + 0 * t)
LAMPS = {"wave": "Wave", "twist": "Twist", "ribbed": "Ribbed", "litho": "Litofanie", "swirl": "Twist with cap", "globe": "Globe", "bwave": "Sphere Wave", "btwist": "Sphere Twist", "bribbed": "Sphere Ribbed"}
BOOST = {"twist": 1.35, "ribbed": 2.0, "bribbed": 1.3, "btwist": 1.2, "bwave": 1.3, "globe": 1.4}
def lamp(kind, turn=0., power=.75):
    Wh = matte_white(); bo = float(os.environ.get("BOOST", BOOST.get(kind, 1.)))
    if kind in ("wave", "twist", "ribbed", "litho"):
        p = table(ROUND(54.), 38., power=power); zs = p["_zs"]; n = {"wave": 80, "twist": 84, "ribbed": 72, "litho": 80}[kind]; F = cylinder(kind, zs, bo); top = zs + 172
        if kind == "litho":
            v = photo(); vh, vw = v.shape
            def inn(U, u): U, u = np.broadcast_arrays(U, u); x = ((U / TAU - .25) % 1) * vw - .5; y = (1 - u) * (vh - 1); x0, y0 = np.floor(x).astype(int), np.clip(np.floor(y).astype(int), 0, vh - 2); fx, fy = x - x0, y - y0; g = lambda a, b: v[a, b % vw]; b_ = (g(y0, x0) * (1 - fx) + g(y0, x0 + 1) * fx) * (1 - fy) + (g(y0 + 1, x0) * (1 - fx) + g(y0 + 1, x0 + 1) * fx) * fy; return .8 + (1 - b_) * 2.2
            p["shade"] = dotted(F, n, zs, p["_SC"], Wh, amp=.6, inner=inn, spd=8 if os.environ.get('SKETCH') else 12, rs=4 if os.environ.get('SKETCH') else 6)
        else: p["shade"] = dotted(F, n, zs, p["_SC"], Wh)
    if kind == "swirl":
        p = table(ROUND(54.), 38., power=power); zs = p["_zs"]; F, tabs, cap = swirl(zs, Wh, turn); p["shade"] = dotted(F, 72, zs, p["_SC"], Wh, extra=tabs); p.update(cap(wood("Black Walnut"))); top = 263.
    if kind == "globe": p = table(lambda t: globe_r(t, 0.), 40., power=power); zs = p["_zs"]; p["shade"] = dotted(globe(zs, bo), 144, zs, p["_SC"], Wh, Fin=globe(zs, bo * .35)); top = zs + 198
    if kind[0] == "b": p = table(ROUND(68.), 40., power=power); zs = p["_zs"]; k = kind[1:]; p["shade"] = dotted(ball(k, zs, boost=bo), {"wave": 140, "twist": 154, "ribbed": 160}[k], zs, p["_SC"], Wh, Fin=ball(k, zs, boost=bo * {"wave": .45, "twist": .5, "ribbed": .6}[k])); top = zs + 100 * (math.cos(math.asin(.68)) + math.cos(math.asin(.64)))
    p["_top"] = top; p["_kind"] = kind; return p
