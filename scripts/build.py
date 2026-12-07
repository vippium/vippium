#!/usr/bin/env python3
"""assets/banner.svg -- static composition, quietly alive:
   your photo (centre, feathered into its own background colour), MERN + DevOps icons on both sides,
   a flickering cigarette ember, natural drifting smoke, gently floating icons and faint dust.
No intro animation. Pick a background: python build.py rain|code|net  (first argument becomes banner.svg).
Needs: pip install pillow numpy cairosvg      Photo: assets/avatar.(jpg|png|webp|gif)"""
import base64, io, json, math, os, random
import numpy as np
from PIL import Image, ImageFilter
import cairosvg

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "assets")
ICONS = json.load(open(os.path.join(HERE, "icons.json")))
random.seed(5); np.random.seed(5)

W, H = 1000, 320
PHOTO = (348, 8, 304, 304)
INK = "#e9eef3"
DOTS_PER_ICON = 300

# both sides carry both stacks (MERN + DevOps)
LEFT = [("docker", 62, 58, 72), ("mongodb", 168, 46, 66), ("kubernetes", 276, 70, 72),
        ("react", 66, 160, 74), ("terraform", 196, 160, 70),
        ("githubactions", 62, 262, 72), ("javascript", 168, 272, 62), ("linux", 276, 252, 68)]
RIGHT = [("jenkins", 938, 58, 70), ("express", 832, 46, 70), ("git", 724, 70, 66),
         ("nodedotjs", 934, 160, 74), ("ansible", 804, 160, 70),
         ("nginx", 938, 262, 66), ("npm", 832, 272, 66), ("prometheus", 724, 252, 68)]

def hexc(c): return "#%02x%02x%02x" % tuple(int(v) for v in c)

# ---------------------------------------------------------------- photo
def gblur(x, s):
    r = int(s * 3); k = np.exp(-(np.arange(-r, r + 1) ** 2) / (2 * s * s)); k /= k.sum()
    f = lambda v: np.convolve(np.pad(v, r, mode="edge"), k, mode="valid")
    return np.apply_along_axis(f, 1, np.apply_along_axis(f, 0, x))

def clean_photo():
    """Square-crop the avatar and paint out the baked-in smoke (it is redrawn as live smoke)."""
    for ext in ("jpg", "jpeg", "png", "webp", "gif"):
        p = os.path.join(ASSETS, f"avatar.{ext}")
        if os.path.exists(p): break
    else:
        raise SystemExit("put your photo at assets/avatar.jpg")
    im = Image.open(p).convert("RGB"); s = min(im.size)
    l, t = (im.width - s) // 2, (im.height - s) // 2
    im = im.crop((l, t, l + s, t + s)).resize((460, 460), Image.LANCZOS)
    a = np.asarray(im, dtype=float); h, w, _ = a.shape; gray = a.mean(axis=2)
    yy, xx = np.mgrid[0:h, 0:w]
    zone = (yy > 20) & (xx < 92) & (yy < 238 - (xx - 28) * (23 / 84.0) - 9)      # above the cigarette
    bgc = np.median(a[zone & (gray < 95) & (a[..., 2] - a[..., 0] > 14)].reshape(-1, 3), axis=0)
    mask = zone & (np.linalg.norm(a - bgc, axis=2) > 8) & ~(gray < bgc.mean() - 6)
    mk = np.asarray(Image.fromarray((mask * 255).astype("uint8")).filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(2)), dtype=float) / 255
    keep = 1 - np.clip(mk * 1.7, 0, 1)
    out = np.zeros_like(a)
    for c in range(3):
        out[..., c] = a[..., c] * keep + gblur(a[..., c] * keep, 9) / np.maximum(gblur(keep, 9), 1e-3) * (1 - keep)
    return Image.fromarray(np.clip(out, 0, 255).astype("uint8"))

def photo_uri_and_bg(im):
    b = io.BytesIO(); im.resize((456, 456), Image.LANCZOS).save(b, "JPEG", quality=88, optimize=True)
    a = np.asarray(im, dtype=float)
    edge = np.concatenate([a[:6].reshape(-1, 3), a[-6:].reshape(-1, 3), a[:, :6].reshape(-1, 3), a[:, -6:].reshape(-1, 3)])
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode(), np.median(edge, axis=0)

# ---------------------------------------------------------------- icons as dot clusters
def dart(weights, n, mind):
    h, w = weights.shape
    flat = (weights / weights.sum()).ravel()
    pts, grid, tries = [], {}, 0
    while len(pts) < n and tries < n * 300:
        for i in np.random.choice(flat.size, size=2000, p=flat):
            tries += 1
            y, x = divmod(int(i), w)
            x += random.random() - .5; y += random.random() - .5
            cx, cy = int(x // mind), int(y // mind)
            if any((qx - x) ** 2 + (qy - y) ** 2 < mind * mind
                   for a in (-1, 0, 1) for b in (-1, 0, 1) for (qx, qy) in grid.get((cx + a, cy + b), ())):
                continue
            grid.setdefault((cx, cy), []).append((x, y)); pts.append((x, y))
            if len(pts) >= n: break
    return pts

def sample(weights, n, mind):
    while True:
        pts = dart(weights, n, mind)
        if len(pts) >= n or mind < 1.0: return pts
        mind *= .93

def icon_dots(name, cx, cy, size):
    """Dots tracing one icon (outline weighted), returned in banner coordinates."""
    box = int(size + 8)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{box}" height="{box}"><rect width="{box}" height="{box}" fill="#000"/>'
           f'<path transform="translate(4,4) scale({size/24})" d="{ICONS[name]}" fill="#fff"/></svg>')
    im = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode()))).convert("L")
    m = np.asarray(im, dtype=float) / 255
    e = m - np.asarray(im.filter(ImageFilter.MinFilter(5)), dtype=float) / 255
    pts = sample(.22 * m + e, DOTS_PER_ICON, 2.3)
    return [(x + cx - box / 2, y + cy - box / 2) for x, y in pts]

SPL = ".45 0 .55 1"
def icon_group(name, cx, cy, size):
    pts = icon_dots(name, cx, cy, size)
    bob, dx = random.uniform(5, 9), random.uniform(3, 7)
    dur, ph = random.uniform(6.5, 9.5), random.uniform(0, 9)
    dots = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.2"/>' for x, y in pts)
    return (f'<g fill="{INK}"><animateTransform attributeName="transform" type="translate" '
            f'values="0 0;{dx:.0f} {-bob:.0f};0 0;{-dx:.0f} {bob*.45:.0f};0 0" keyTimes="0;.25;.5;.75;1" '
            f'dur="{dur:.1f}s" begin="-{ph:.1f}s" repeatCount="indefinite" calcMode="spline" '
            f'keySplines="{SPL};{SPL};{SPL};{SPL}"/>{dots}</g>')

# ---------------------------------------------------------------- smoke, ember, dust
TIP = (368.0, 164.0)                                  # cigarette tip
PX = [0, 3, 11, 19, 22, 17, 10]; PY = [0, -20, -42, -66, -92, -118, -142]
PR = [1.6, 4, 7.5, 11, 15, 19, 23]; PO = [0, .8, .75, .55, .35, .18, 0]
def smoke_svg():
    o = ['<g filter="url(#sm)">']
    n, T = 18, 7.5
    for i in range(n):
        amp = random.uniform(.55, 1.5); wob = random.uniform(-5, 5)
        pts = ";".join(f"{TIP[0] + PX[k] * amp + wob * k / 6:.0f} {TIP[1] + PY[k] * random.uniform(.92, 1.08):.0f}" for k in range(7))
        kt = ";".join(f"{k/6:.3f}" for k in range(7)); b = f'{-i * T / n:.2f}s'
        o.append(f'<g><animateTransform attributeName="transform" type="translate" values="{pts}" keyTimes="{kt}" dur="{T}s" begin="{b}" repeatCount="indefinite"/>'
                 f'<circle r="2" fill="url(#pf)" opacity="0">'
                 f'<animate attributeName="r" values="{";".join(str(r) for r in PR)}" keyTimes="{kt}" dur="{T}s" begin="{b}" repeatCount="indefinite"/>'
                 f'<animate attributeName="opacity" values="{";".join(str(p) for p in PO)}" keyTimes="{kt}" dur="{T}s" begin="{b}" repeatCount="indefinite"/></circle></g>')
    o.append('</g>')
    return "".join(o)

def ember_svg():
    """Cigarette ember: warm glow that flickers like a real drag (irregular, never perfectly periodic)."""
    x, y = TIP
    flick = ".55;.9;.62;1;.7;.5;.95;.6;.8;.55"
    kt = ";".join(f"{k/9:.3f}" for k in range(10))
    return (f'<circle cx="{x}" cy="{y}" r="9" fill="url(#eg)" opacity=".6">'
            f'<animate attributeName="opacity" values="{flick}" keyTimes="{kt}" dur="3.7s" repeatCount="indefinite"/>'
            f'<animate attributeName="r" values="8;11;8.5;12;9;7.5;11.5;8;10;8" keyTimes="{kt}" dur="3.7s" repeatCount="indefinite"/></circle>'
            f'<circle cx="{x}" cy="{y}" r="1.6" fill="#ffb067">'
            f'<animate attributeName="opacity" values="{flick}" keyTimes="{kt}" dur="3.7s" repeatCount="indefinite"/></circle>')

def dust_svg():
    o = []
    for i in range(26):
        x, y = random.uniform(10, W - 10), random.uniform(40, H)
        rise, T = random.uniform(40, 90), random.uniform(9, 16); b = f'-{random.uniform(0, T):.1f}s'
        o.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{random.uniform(.7, 1.5):.1f}" fill="{INK}" opacity="0">'
                 f'<animateTransform attributeName="transform" type="translate" values="0 0;{random.uniform(-10, 10):.0f} {-rise:.0f}" dur="{T:.1f}s" begin="{b}" repeatCount="indefinite"/>'
                 f'<animate attributeName="opacity" values="0;.4;.4;0" keyTimes="0;.2;.7;1" dur="{T:.1f}s" begin="{b}" repeatCount="indefinite"/></circle>')
    return "".join(o)

# ---------------------------------------------------------------- backgrounds
def rain_bg():
    """Rainy night: falling rain, soft city bokeh, a low skyline with flickering windows."""
    o = ['<g filter="url(#bk)">']
    cols = ["#ffb067", "#6fa8dc", "#ffb067", "#9bb7d4"]
    for i in range(16):
        x = random.choice([random.uniform(10, 330), random.uniform(670, 990)])
        y = random.choice([random.uniform(8, 70), random.uniform(250, 312)])
        T = random.uniform(5, 9)
        o.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{random.uniform(7, 17):.0f}" fill="{cols[i % 4]}" opacity=".12">'
                 f'<animate attributeName="opacity" values=".06;.2;.06" dur="{T:.1f}s" begin="-{random.uniform(0, T):.1f}s" repeatCount="indefinite"/></circle>')
    o.append('</g><g>')
    x = 0
    while x < W:                                              # skyline
        w, h = random.uniform(14, 36), random.uniform(12, 34)
        o.append(f'<rect x="{x:.0f}" y="{H-h:.0f}" width="{w:.0f}" height="{h:.0f}" fill="#0a0f14" opacity=".85"/>')
        for _ in range(int(w * h / 150)):
            wx, wy = x + random.uniform(2, w - 4), H - h + random.uniform(3, h - 5)
            if random.random() < .5:
                o.append(f'<rect x="{wx:.0f}" y="{wy:.0f}" width="2" height="2" fill="#ffd9a8" opacity="0">'
                         f'<animate attributeName="opacity" values="0;.55;.55;0" keyTimes="0;.1;.8;1" dur="{random.uniform(6, 16):.1f}s" begin="-{random.uniform(0, 16):.1f}s" repeatCount="indefinite"/></rect>')
        x += w + random.uniform(0, 4)
    o.append('</g>')
    for _ in range(70):                                       # rain
        x, d = random.uniform(-40, W), random.uniform(1.0, 2.0); L = random.uniform(9, 18)
        o.append(f'<line x1="{x:.0f}" y1="0" x2="{x+L*.21:.1f}" y2="{L:.0f}" stroke="#a9bfd2" stroke-width=".8" stroke-linecap="round" opacity="{random.uniform(.1, .28):.2f}">'
                 f'<animateTransform attributeName="transform" type="translate" values="0 -30;{80} {H+30}" dur="{d:.2f}s" begin="-{random.uniform(0, d):.2f}s" repeatCount="indefinite"/></line>')
    return "".join(o)

def code_bg():
    """Falling code columns (faint), like a terminal that never sleeps."""
    o = []; glyphs = list("01{}</>;=>()$#&*[]/\\|+-_")
    for i in range(36):
        x = 10 + i * 27.6 + random.uniform(-4, 4); n = random.randint(9, 18); d = random.uniform(8, 16)
        rows = "".join(f'<tspan x="{x:.0f}" dy="13" fill="{"#cfe8ff" if k == n - 1 else "#8fb4d0"}" fill-opacity="{(.5 if k == n - 1 else .03 + .26 * k / n):.2f}">{random.choice(glyphs).replace("&", "&amp;").replace("<", "&lt;")}</tspan>' for k in range(n))
        o.append(f'<g><animateTransform attributeName="transform" type="translate" values="0 {-n*13-20};0 {H+30}" dur="{d:.1f}s" begin="-{random.uniform(0, d):.1f}s" repeatCount="indefinite"/>'
                 f'<text y="0" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="11">{rows}</text></g>')
    return "".join(o)

def net_bg():
    """Constellation: drifting network of nodes with data pulses travelling along the links."""
    pts = [(x + 0, y + 0) for x, y in dart(np.ones((H - 20, W - 20)), 54, 78)]
    pts = [(x + 10, y + 10) for x, y in pts]
    edges = set()
    for i, (x, y) in enumerate(pts):
        near = sorted(range(len(pts)), key=lambda j: (pts[j][0] - x) ** 2 + (pts[j][1] - y) ** 2)[1:3]
        for j in near: edges.add((min(i, j), max(i, j)))
    o = ['<g stroke="#8fb0c8" stroke-width=".7" opacity=".16">']
    for i, j in edges: o.append(f'<line x1="{pts[i][0]:.0f}" y1="{pts[i][1]:.0f}" x2="{pts[j][0]:.0f}" y2="{pts[j][1]:.0f}"/>')
    o.append('</g>')
    for x, y in pts:
        T = random.uniform(3, 7)
        o.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{random.uniform(1.2, 2.2):.1f}" fill="#bcd6ea" opacity=".3">'
                 f'<animate attributeName="opacity" values=".15;.6;.15" dur="{T:.1f}s" begin="-{random.uniform(0, T):.1f}s" repeatCount="indefinite"/></circle>')
    for i, j in random.sample(sorted(edges), 16):
        d = random.uniform(2.5, 5)
        o.append(f'<circle r="1.9" fill="#d8ecff" opacity="0"><animateMotion dur="{d:.1f}s" begin="-{random.uniform(0, d):.1f}s" repeatCount="indefinite" '
                 f'path="M{pts[i][0]:.0f} {pts[i][1]:.0f} L{pts[j][0]:.0f} {pts[j][1]:.0f}"/>'
                 f'<animate attributeName="opacity" values="0;.85;.85;0" keyTimes="0;.15;.85;1" dur="{d:.1f}s" begin="-{random.uniform(0, d):.1f}s" repeatCount="indefinite"/></circle>')
    return "".join(o)

def neon_bg():
    """Neon city at night: out-of-focus neon bokeh, flickering tubes at the edges, light streaks of passing traffic."""
    o = ['<g filter="url(#bk)">']
    cols = ["#ff4fa3", "#38d0ff", "#a78bfa", "#ffb067", "#38d0ff", "#ff4fa3"]
    for i in range(18):
        x = random.choice([random.uniform(8, 330), random.uniform(670, 992)]); y = random.uniform(10, 310)
        T = random.uniform(5, 10)
        o.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{random.uniform(9, 22):.0f}" fill="{cols[i % 6]}" opacity=".24">'
                 f'<animate attributeName="opacity" values=".16;.42;.16" dur="{T:.1f}s" begin="-{random.uniform(0, T):.1f}s" repeatCount="indefinite"/></circle>')
    o.append('</g>')
    for x, y, h, c in ((14, 30, 90, "#ff4fa3"), (986, 150, 100, "#38d0ff"), (36, 190, 60, "#38d0ff"), (964, 22, 56, "#ff4fa3")):
        flick = random.choice([".9;.9;.35;.9;.9;1;.45;.9", ".95;.5;.95;.95;.4;.95;.95;.8"])
        kt = ";".join(f"{k/7:.3f}" for k in range(8)); d = random.uniform(5, 9)
        o.append(f'<g opacity=".9"><animate attributeName="opacity" values="{flick}" keyTimes="{kt}" dur="{d:.1f}s" repeatCount="indefinite"/>'
                 f'<rect x="{x-5}" y="{y}" width="10" height="{h}" rx="5" fill="{c}" opacity=".5" filter="url(#bk)"/>'
                 f'<rect x="{x-1.5}" y="{y}" width="3" height="{h}" rx="1.5" fill="{c}"/></g>')
    for i in range(9):                                        # traffic light streaks
        y = random.uniform(298, 314); d = random.uniform(3.5, 8); g = random.choice(["sk1", "sk2"]); L = random.uniform(90, 170)
        o.append(f'<rect y="{y:.0f}" width="{L:.0f}" height="2" rx="1" fill="url(#{g})" opacity=".55">'
                 f'<animateTransform attributeName="transform" type="translate" values="{-L:.0f} 0;{W+20} 0" dur="{d:.1f}s" begin="-{random.uniform(0, d):.1f}s" repeatCount="indefinite"/></rect>')
    return "".join(o)

def aurora_bg():
    """Aurora: slow ribbons of teal / violet / blue light that breathe and drift, plus a few twinkling stars."""
    def ribbon(y0, amp, ph, th):
        top = [(x, y0 + amp * math.sin(x / 150 + ph) + amp * .4 * math.sin(x / 61 + ph * 1.7)) for x in range(-20, W + 41, 40)]
        return "M" + " L".join(f"{x:.0f},{y:.0f}" for x, y in top) + " L" + " L".join(f"{x:.0f},{y + th * (.7 + .3 * math.sin(x / 120 + ph)):.0f}" for x, y in reversed(top)) + "Z"
    o = []
    for i, (y0, amp, th, c1, c2, op) in enumerate(((70, 34, 60, "#2dd4bf", "#38bdf8", .55), (120, 30, 70, "#8b5cf6", "#38bdf8", .42), (30, 26, 48, "#34d399", "#8b5cf6", .36))):
        o.append(f'<linearGradient id="au{i}" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{W}" y2="0"><stop offset="0" stop-color="{c1}" stop-opacity="0"/><stop offset=".3" stop-color="{c1}"/><stop offset=".7" stop-color="{c2}"/><stop offset="1" stop-color="{c2}" stop-opacity="0"/></linearGradient>')
        ph = [random.uniform(0, 6) for _ in range(3)]
        vals = ";".join(ribbon(y0, amp, q, th) for q in (ph[0], ph[1], ph[2], ph[0]))
        o.append(f'<path d="{ribbon(y0, amp, ph[0], th)}" fill="url(#au{i})" opacity="{op}" filter="url(#ab)">'
                 f'<animate attributeName="d" values="{vals}" dur="{random.uniform(18, 26):.0f}s" repeatCount="indefinite" calcMode="spline" keySplines=".45 0 .55 1;.45 0 .55 1;.45 0 .55 1" keyTimes="0;.33;.66;1"/></path>')
    for _ in range(40):
        T = random.uniform(2.5, 6)
        o.append(f'<circle cx="{random.uniform(6, W - 6):.0f}" cy="{random.uniform(6, 250):.0f}" r="{random.uniform(.5, 1.3):.1f}" fill="#dfeaf5" opacity=".2">'
                 f'<animate attributeName="opacity" values=".1;.75;.1" dur="{T:.1f}s" begin="-{random.uniform(0, T):.1f}s" repeatCount="indefinite"/></circle>')
    return "".join(o)

def fireflies_bg():
    """Fireflies drifting in the dark with ground mist rolling slowly: warm light that echoes the ember."""
    o = ['<g filter="url(#bk2)">']
    for i in range(5):
        o.append(f'<ellipse cx="{random.uniform(100, 900):.0f}" cy="{random.uniform(262, 318):.0f}" rx="{random.uniform(140, 230):.0f}" ry="{random.uniform(14, 26):.0f}" fill="#9db4c7" opacity=".1">'
                 f'<animateTransform attributeName="transform" type="translate" values="0 0;{random.uniform(40, 80):.0f} {random.uniform(-4, 4):.0f};0 0" dur="{random.uniform(16, 26):.0f}s" repeatCount="indefinite" calcMode="spline" keySplines=".45 0 .55 1;.45 0 .55 1"/></ellipse>')
    o.append('</g>')
    for _ in range(34):
        x, y = random.choice([random.uniform(10, 330), random.uniform(670, 990), random.uniform(330, 670)]), random.uniform(20, 300)
        walk = ";".join(f"{random.uniform(-45, 45):.0f} {random.uniform(-40, 40):.0f}" for _ in range(5)); walk = "0 0;" + walk + ";0 0"
        T, k = random.uniform(12, 22), 7; kt = ";".join(f"{q/(k):.3f}" for q in range(k + 1))
        B = random.uniform(2.5, 5.5)
        o.append(f'<g><animateTransform attributeName="transform" type="translate" values="{walk}" keyTimes="{kt}" dur="{T:.0f}s" begin="-{random.uniform(0, T):.0f}s" repeatCount="indefinite" calcMode="spline" keySplines="{";".join([".45 0 .55 1"] * k)}"/>'
                 f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{random.uniform(4, 8):.0f}" fill="url(#ff)" opacity="0">'
                 f'<animate attributeName="opacity" values="0;.95;.25;.85;0" keyTimes="0;.25;.5;.75;1" dur="{B:.1f}s" begin="-{random.uniform(0, B):.1f}s" repeatCount="indefinite"/></circle>'
                 f'<circle cx="{x:.0f}" cy="{y:.0f}" r="1.1" fill="#fff4cf" opacity="0">'
                 f'<animate attributeName="opacity" values="0;1;.3;.9;0" keyTimes="0;.25;.5;.75;1" dur="{B:.1f}s" begin="-{random.uniform(0, B):.1f}s" repeatCount="indefinite"/></circle></g>')
    return "".join(o)

def waves_bg():
    """Flowing contour lines: quiet, topographic, drifting like slow water."""
    o = []
    N = 18
    for i in range(N):
        y0 = 24 + i * 16.5; amp = 7 + 7 * math.sin(i * .5)
        def d(ph): return "M" + " L".join(f"{x},{y0 + amp * math.sin(x / 130 + ph + i * .35) + amp * .5 * math.sin(x / 47 + ph * 1.6):.1f}" for x in range(-10, W + 31, 20))
        ph = random.uniform(0, 6)
        o.append(f'<path d="{d(ph)}" fill="none" stroke="#9fc0d8" stroke-width="{.7 + (i % 3) * .25:.2f}" opacity="{.12 + .14 * (i % 4) / 3:.2f}">'
                 f'<animate attributeName="d" values="{d(ph)};{d(ph + 2.1)};{d(ph + 4.2)};{d(ph)}" dur="{random.uniform(20, 30):.0f}s" repeatCount="indefinite" calcMode="spline" keySplines=".45 0 .55 1;.45 0 .55 1;.45 0 .55 1" keyTimes="0;.33;.66;1"/></path>')
    return "".join(o)

def constellation_bg():
    """Scattered faint stars twinkling slowly (the two big figures are drawn separately, around the photo)."""
    o = []
    for _ in range(46):
        T = random.uniform(4, 9)
        o.append(f'<circle cx="{random.uniform(8, W - 8):.0f}" cy="{random.uniform(8, H - 8):.0f}" r="{random.uniform(.5, .95):.1f}" fill="#dbe8f5" opacity=".2">'
                 f'<animate attributeName="opacity" values=".08;.32;.08" dur="{T:.1f}s" begin="-{random.uniform(0, T):.1f}s" repeatCount="indefinite"/></circle>')
    return "".join(o)

# ---- real constellations (positions from the open d3-celestial dataset, bundled in constellations.json)
SKY = json.load(open(os.path.join(HERE, "constellations.json")))

def project(cid, box, mirror=False, rot=0.0):
    """Project one constellation (RA/Dec) onto a banner box: returns (stars[(x, y, mag)], segments[((x1,y1),(x2,y2))]).
    Sky orientation (north up, east left) unless mirror=True; the figure is scaled to fit `box` (x, y, w, h) and centred in it."""
    verts = {}
    for seg in SKY[cid]:
        for ra, dec, m in seg: verts[(ra, dec)] = m
    ras = [v[0] for v in verts]; ra0 = math.degrees(math.atan2(sum(math.sin(math.radians(r)) for r in ras), sum(math.cos(math.radians(r)) for r in ras))) % 360
    dec0 = sum(v[1] for v in verts) / len(verts)
    def xy(ra, dec):
        dx = ((ra - ra0 + 180) % 360 - 180) * math.cos(math.radians(dec0)); dy = dec - dec0
        x, y = (dx if mirror else -dx), -dy                    # screen: y down
        c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        return x * c - y * s, x * s + y * c
    pts = {k: xy(*k) for k in verts}
    xs = [p[0] for p in pts.values()]; ys = [p[1] for p in pts.values()]
    bw, bh = max(xs) - min(xs), max(ys) - min(ys)
    bx, by, bwid, bhei = box
    s = min(bwid / bw, bhei / bh)
    ox = bx + (bwid - bw * s) / 2 - min(xs) * s; oy = by + (bhei - bh * s) / 2 - min(ys) * s
    P = {k: (pts[k][0] * s + ox, pts[k][1] * s + oy) for k in pts}
    stars = [(P[k][0], P[k][1], verts[k]) for k in P]
    segs = [(P[(a[0], a[1])], P[(b[0], b[1])]) for seg in SKY[cid] for a, b in zip(seg, seg[1:])]
    return stars, segs

def draw_constellation(stars, segs, big):
    """Lines stop just short of each star (like a printed chart); big figures get glowing bright stars."""
    gap = 5.5 if big else 3.5; d = random.uniform(11, 16)
    lines = []
    for (x1, y1), (x2, y2) in segs:
        L = math.hypot(x2 - x1, y2 - y1)
        if L < 2 * gap + 1: continue
        ux, uy = (x2 - x1) / L, (y2 - y1) / L
        lines.append(f'<line x1="{x1 + ux * gap:.1f}" y1="{y1 + uy * gap:.1f}" x2="{x2 - ux * gap:.1f}" y2="{y2 - uy * gap:.1f}"/>')
    lo, hi = (.32, .55) if big else (.1, .2)
    o = [f'<g stroke="#b5cbe0" stroke-width="{.9 if big else .6}" stroke-linecap="round" opacity="{(lo + hi) / 2:.2f}">'
         f'<animate attributeName="opacity" values="{lo};{hi};{lo}" dur="{d:.0f}s" begin="-{random.uniform(0, d):.0f}s" repeatCount="indefinite"/>' + "".join(lines) + '</g>']
    for x, y, m in stars:
        T = random.uniform(3.5, 8); bg = f'-{random.uniform(0, T):.1f}s'
        if big:
            r = 2.7 if m < 1.2 else 2.1 if m < 2.4 else 1.5
            if m < 2.4:
                o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * 5.5:.0f}" fill="url(#sg)" opacity=".5"><animate attributeName="opacity" values=".3;.62;.3" dur="{T:.1f}s" begin="{bg}" repeatCount="indefinite"/></circle>')
            o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="#eaf2fa" opacity=".85"><animate attributeName="opacity" values=".6;1;.6" dur="{T:.1f}s" begin="{bg}" repeatCount="indefinite"/></circle>')
        else:
            r = 1.25 if m < 2.5 else .95
            o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="#dbe8f5" opacity=".5"><animate attributeName="opacity" values=".32;.68;.32" dur="{T:.1f}s" begin="{bg}" repeatCount="indefinite"/></circle>')
    return "".join(o)

# (constellation, box x/y/w/h, big?, mirror)
PLACEMENT = [
    ("Col", (242, 108, 120, 110), True, False),     # Columba: between the left icons and the portrait, a touch toward the icons
    ("Tau", (490, 52, 350, 190), True, True),     # Taurus: rises from behind the portrait, horns reaching right
    ("Del", (62, 99, 74, 22), False, False),      # small, very light ones in the bands between icon rows
    ("Cas", (772, 99, 112, 22), False, False),
    ("Lyr", (770, 199, 62, 26), False, False),
]
def constellation_layer():
    return "".join(draw_constellation(*project(cid, box, mirror), big) for cid, box, big, mirror in PLACEMENT)

def grain_bg(): return ""
TONES = {"slate": dict(dark="#0a0e12", r=470, flat=.42), "midnight": dict(dark="#060912", r=440, flat=.38), "ink": dict(dark="#040506", r=400, flat=.34)}
BACKGROUNDS = {"slate": constellation_bg, "midnight": grain_bg, "ink": grain_bg, "rain": rain_bg, "neon": neon_bg, "aurora": aurora_bg, "fireflies": fireflies_bg, "waves": waves_bg, "code": code_bg, "net": net_bg}

# ---------------------------------------------------------------- compose
def build(variant="rain"):
    random.seed(5); np.random.seed(5)                         # same icon dots in every variant
    uri, bg = photo_uri_and_bg(clean_photo())
    tone = TONES.get(variant, TONES["slate"]); DARK = tone["dark"]
    drgb = np.array([int(DARK[i:i + 2], 16) for i in (1, 3, 5)])
    BG = hexc(bg); LINE = hexc(np.clip(bg * 1.2 + 6, 0, 255)); MID = hexc(bg * .42 + drgb * .58)
    px, py, pw, ph = PHOTO
    defs = (f'<clipPath id="k"><rect width="{W}" height="{H}" rx="12"/></clipPath>'
            f'<radialGradient id="bgr" gradientUnits="userSpaceOnUse" cx="500" cy="160" r="{tone["r"]}" gradientTransform="translate(500 160) scale(1 .72) translate(-500 -160)">'
            f'<stop offset="0" stop-color="{BG}"/><stop offset="{tone["flat"]}" stop-color="{BG}"/><stop offset=".72" stop-color="{MID}"/><stop offset="1" stop-color="{DARK}"/></radialGradient>'
            f'<filter id="bk" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="6"/></filter>'
            f'<filter id="gr" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" stitchTiles="stitch" result="n"/><feColorMatrix in="n" type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 .9 -.25"/></filter>'
            f'<linearGradient id="rim" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity=".16"/><stop offset=".25" stop-color="#ffffff" stop-opacity=".04"/><stop offset="1" stop-color="#ffffff" stop-opacity=".02"/></linearGradient>'
            f'<filter id="bk2" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="12"/></filter>'
            f'<filter id="ab" x="-10%" y="-60%" width="120%" height="220%"><feGaussianBlur stdDeviation="12"/></filter>'
            f'<radialGradient id="ff"><stop offset="0" stop-color="#ffe9a8" stop-opacity=".9"/><stop offset=".4" stop-color="#ffc857" stop-opacity=".35"/><stop offset="1" stop-color="#ffc857" stop-opacity="0"/></radialGradient>'
            f'<linearGradient id="sk1"><stop offset="0" stop-color="#9fe7ff" stop-opacity="0"/><stop offset=".5" stop-color="#9fe7ff"/><stop offset="1" stop-color="#9fe7ff" stop-opacity="0"/></linearGradient>'
            f'<linearGradient id="sk2"><stop offset="0" stop-color="#ff7ac0" stop-opacity="0"/><stop offset=".5" stop-color="#ff7ac0"/><stop offset="1" stop-color="#ff7ac0" stop-opacity="0"/></linearGradient>'
            f'<radialGradient id="sg"><stop offset="0" stop-color="#e6f0fa" stop-opacity=".7"/><stop offset="1" stop-color="#e6f0fa" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="pf"><stop offset="0" stop-color="#e6edf3" stop-opacity=".62"/><stop offset=".55" stop-color="#d3dde6" stop-opacity=".26"/><stop offset="1" stop-color="#d3dde6" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="eg"><stop offset="0" stop-color="#ff9a45" stop-opacity=".85"/><stop offset=".45" stop-color="#ff7a2a" stop-opacity=".28"/><stop offset="1" stop-color="#ff7a2a" stop-opacity="0"/></radialGradient>'
            f'<filter id="sm" filterUnits="userSpaceOnUse" x="300" y="0" width="190" height="200">'
            f'<feTurbulence type="fractalNoise" baseFrequency=".018 .03" numOctaves="2" seed="7" result="n">'
            f'<animate attributeName="baseFrequency" values=".018 .03;.024 .026;.018 .03" dur="11s" repeatCount="indefinite"/></feTurbulence>'
            f'<feDisplacementMap in="SourceGraphic" in2="n" scale="30" xChannelSelector="R" yChannelSelector="G" result="d"/>'
            f'<feGaussianBlur in="d" stdDeviation="1.6"/></filter>'
            # soft photo edges: horizontal x vertical fade masks (the photo melts into whatever is behind it)
            f'<linearGradient id="gx" gradientUnits="userSpaceOnUse" x1="{px}" y1="0" x2="{px+pw}" y2="0"><stop offset="0" stop-color="#000"/><stop offset=".2" stop-color="#fff"/><stop offset=".8" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient>'
            f'<linearGradient id="gy" gradientUnits="userSpaceOnUse" x1="0" y1="{py}" x2="0" y2="{py+ph}"><stop offset="0" stop-color="#000"/><stop offset=".14" stop-color="#fff"/><stop offset=".8" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient>'
            f'<mask id="mx" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="url(#gx)"/></mask>'
            f'<mask id="my" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="url(#gy)"/></mask>')
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Vipin Prajapat">'
         f'<defs>{defs}</defs><g clip-path="url(#k)"><rect width="{W}" height="{H}" fill="url(#bgr)"/>',
         BACKGROUNDS[variant](), constellation_layer() if variant in TONES else '']
    o += [icon_group(*i) for i in LEFT + RIGHT]
    o += [f'<g mask="url(#mx)"><g mask="url(#my)"><image href="{uri}" x="{px}" y="{py}" width="{pw}" height="{ph}"/></g></g>',
          ember_svg(), smoke_svg()]
    if variant in TONES:                                      # film grain over everything: the "premium dark" texture
        o.append(f'<rect width="{W}" height="{H}" filter="url(#gr)" opacity=".07"/>')
    o.append(f'</g><rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="12" fill="none" stroke="{"url(#rim)" if variant in TONES else LINE}"/></svg>')
    return "".join(o)

if __name__ == "__main__":
    import sys
    os.makedirs(ASSETS, exist_ok=True)
    wanted = [a for a in sys.argv[1:] if a in BACKGROUNDS] or ["slate"]
    for v in wanted:
        svg = build(v)
        name = "banner.svg" if len(wanted) == 1 else f"banner-{v}.svg"
        open(os.path.join(ASSETS, name), "w").write(svg)
        print("built", name, len(svg) // 1024, "KB")
