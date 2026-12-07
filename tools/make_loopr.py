#!/usr/bin/env python3
"""LOOPR — montage d'un extrait en 9:16 (écran divisé / plein écran / plan entier), sous-titres mot par mot, anneau de progression (habillage « loop »), charte LOOPR.

Usage : python3 tools/make_loopr.py spec.json out.mp4

spec.json :
{
  "src": "src.mp4", "start": 0.0, "end": 64.0,
  "region": [x, y, w, h],          # optionnel : zone utile de la source
  "hook": "You never *planned* for this",   # optionnel : citation EXACTE ; *mot* = surligné. Absent = pas d'écran d'accroche
  "n": 7,                          # optionnel : numéro du clip du jour, affiché « CLIP 07 »
  "source": "Show / Creator",      # optionnel, affiché sous le logo (crédit)
  "captions": [[0.0, 2.1, "so we're talking *money*"], ...],   # temps relatifs à start
  "hook_secs": 3.0, "end_secs": 3.0, "end_card": true
}
Charte LOOPR : bleu #1654FF en aplat, marine #0B1330, blanc, glace #C9DBFF ; police Montserrat 800 ;
wordmark aux deux O en cercles parfaits ; tout aligné À GAUCHE (jamais centré) ; slogan « Watch it again. »
Si la campagne Content Rewards impose son propre habillage, mettre "end_card": false et "brand": false.
"""
import json, os, subprocess, sys, tempfile
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brand
from brand import BLUE, NAVY, WHITE, ICE, DEEP

W, H = 1080, 1920
PH = H // 2
FPS = 30
SAFE_L, SAFE_R, SAFE_T = 120, 960, 300   # zones de sécurité TikTok


def font(size, weight=800):
    return brand.mont(size, weight)


def tokens(text):
    out, hl = [], False
    for w in text.split():
        starts = w.startswith("*")
        if starts:
            hl = True
        ends = "*" in w[1:] if starts else "*" in w
        out.append((w.replace("*", ""), hl))
        if ends:
            hl = False
    return out


def layout(d, toks, fnt, maxw):
    lines, cur, cw = [], [], 0
    sp = d.textlength(" ", font=fnt)
    for w, h in toks:
        tw = d.textlength(w, font=fnt)
        if cur and cw + sp + tw > maxw:
            lines.append(cur); cur, cw = [], 0
        cw += (sp if cur else 0) + tw
        cur.append((w, h, tw))
    if cur:
        lines.append(cur)
    return lines


def tag_png(spec, path):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    wm = brand.wordmark(120)
    sc = 52 / wm.height
    wm = wm.resize((int(wm.width * sc), 52), Image.LANCZOS)
    d.rectangle([SAFE_L, SAFE_T, SAFE_L + wm.width + 56, SAFE_T + 52 + 40], fill=BLUE + (255,))
    img.alpha_composite(wm, (SAFE_L + 28, SAFE_T + 20))
    if spec.get("source"):
        fs = font(28, 700)
        t = spec["source"].upper()
        sw = d.textlength(t, font=fs)
        d.rectangle([SAFE_L, SAFE_T + 92, SAFE_L + sw + 32, SAFE_T + 92 + 46], fill=NAVY + (215,))
        d.text((SAFE_L + 16, SAFE_T + 92 + 8), t, font=fs, fill=WHITE)
    img.save(path)


def seam_png(path):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(img).rectangle([0, PH - 3, W, PH + 3], fill=BLUE)
    img.save(path)


def box_text(d, lines, fnt, y, lh, x0=150, pad=18):
    for line in lines:
        sp = d.textlength(" ", font=fnt)
        total = sum(t for _, _, t in line) + sp * (len(line) - 1)
        d.rectangle([x0 - pad, y - 8, x0 + total + pad, y + lh - 4], fill=NAVY + (225,))
        x = x0
        for w, hl, tw in line:
            if hl:
                d.rectangle([x - 6, y - 2, x + tw + 6, y + lh - 10], fill=BLUE + (255,))
            d.text((x, y), w, font=fnt, fill=WHITE)
            x += tw + sp
        y += lh
    return y


def hook_png(spec, path):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    toks = tokens("\u201c" + spec["hook"] + "\u201d")
    for size in (80, 72, 64, 58):
        f = font(size)
        lines = layout(d, toks, f, 760)
        if len(lines) <= 4:
            break
    lh = int(size * 1.25)
    top = SAFE_T + 170
    h = len(lines) * lh + 90
    d.rectangle([110, top, 970, top + h], fill=BLUE + (255,))
    sp = d.textlength(" ", font=f)
    y = top + 45
    for line in lines:
        x = 150
        for i, (w, hl, tw) in enumerate(line):
            if hl:
                nxt = i + 1 < len(line) and line[i + 1][1]
                d.rectangle([x - 8, y + 6, x + tw + (sp if nxt else 8), y + lh - 12], fill=WHITE + (255,))
            d.text((x, y), w, font=f, fill=BLUE if hl else WHITE)
            x += tw + sp
        y += lh
    img.save(path)


def caption_png(text, path):
    img = Image.new("RGBA", (W, 320), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = font(48, 800)
    lines = layout(d, tokens(text), f, 740)[:3]
    box_text(d, lines, f, 20, 66)
    img.save(path)


def end_png(path):
    img = Image.new("RGB", (W, H), BLUE)
    # grand anneau coupé qui déborde à droite (même coupe que la bannière)
    ss, D = 2, 1500
    big = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0))
    bd = ImageDraw.Draw(big)
    cx, cy, R = (W + 330) * ss, 1100 * ss, D * ss // 2
    bd.ellipse([cx - R, cy - R, cx + R, cy + R], fill=DEEP + (255,))
    r = int(R * brand.RATIO)
    bd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(0, 0, 0, 0))
    img = img.convert("RGBA"); img.alpha_composite(big.resize((W, H), Image.LANCZOS))
    d = ImageDraw.Draw(img)
    wm = brand.wordmark(260)
    img.alpha_composite(wm, (SAFE_L, 700))
    d.text((SAFE_L, 700 + wm.height + 40), "Watch it again.", font=font(56, 700), fill=ICE)
    fb = font(38, 800)
    bw = d.textlength("FOLLOW", font=fb) + 80
    y = 700 + wm.height + 150
    d.rectangle([SAFE_L, y, SAFE_L + bw, y + 90], outline=WHITE, width=5)
    d.text((SAFE_L + 40, y + 20), "FOLLOW", font=fb, fill=WHITE)
    img.convert("RGB").save(path)


# ---------- recadrage écran divisé ----------
_D = os.path.dirname(__file__)
DET = cv2.FaceDetectorYN.create(os.path.join(_D, "face_detection_yunet_2023mar.onnx"), "", (320, 320), 0.8)
REC = cv2.FaceRecognizerSF.create(os.path.join(_D, "face_recognition_sface_2021dec.onnx"), "")


def faces(frame):
    """Visages (YuNet) : [(cx, cy, w, ligne_brute)], les 2 plus grands."""
    h, w = frame.shape[:2]
    DET.setInputSize((w, h))
    _, fs = DET.detect(frame)
    out = []
    for r in (fs if fs is not None else []):
        if r[2] < h * 0.12:
            continue
        out.append((r[0] + r[2] / 2, r[1] + r[3] / 2, r[2], r))
    return sorted(out, key=lambda f: -f[2])[:2]


def panel_from(frame, cx, cy):
    """Fenêtre au ratio d'un panneau (1080x960) centrée sur (cx, cy)."""
    h, w = frame.shape[:2]
    ch = h
    cw = int(ch * W / PH)
    if cw > w:
        cw, ch = w, int(w * PH / W)
    x = int(min(max(cx - cw / 2, 0), w - cw))
    y = int(min(max(cy - ch * 0.45, 0), h - ch))
    return cv2.resize(frame[y:y + ch, x:x + cw], (W, PH), interpolation=cv2.INTER_CUBIC)


def full_from(frame, cx, cy):
    """Plein écran 9:16 centré sur une personne (quand elle est seule à l'image)."""
    h, w = frame.shape[:2]
    ch = h
    cw = int(ch * W / H)
    if cw > w:
        cw, ch = w, int(w * H / W)
    x = int(min(max(cx - cw / 2, 0), w - cw))
    return cv2.resize(frame[0:ch, x:x + cw], (W, H), interpolation=cv2.INTER_CUBIC)


def wide_panel(frame):
    h, w = frame.shape[:2]
    bg = cv2.GaussianBlur(cv2.resize(frame, (W, PH)), (0, 0), 25)
    fh = int(W * h / w)
    fg = cv2.resize(frame, (W, fh), interpolation=cv2.INTER_CUBIC)
    y = (PH - fh) // 2
    bg[y:y + fh] = fg
    return bg


def feat(frame, f):
    """Empreinte du visage (SFace), normalisée."""
    e = REC.feature(REC.alignCrop(frame, f[3])).flatten()
    return e / (np.linalg.norm(e) + 1e-9)


def scene_cuts(spec, rx, ry, rw, rh):
    """Coupures de plan exactes (détection de scène ffmpeg), en secondes relatives au début."""
    t0, t1 = spec["start"], spec["end"]
    r = subprocess.run(["ffmpeg", "-v", "info", "-ss", str(t0), "-t", str(t1 - t0), "-i", spec["src"], "-an",
                        "-vf", f"crop={rw}:{rh}:{rx}:{ry},scale=320:-2,select='gt(scene,0.3)',showinfo",
                        "-f", "null", "-"], capture_output=True, text=True)
    cuts = [float(m) for m in __import__("re").findall(r"pts_time:([0-9.]+)", r.stderr)]
    return [0.0] + [c for c in cuts if c > 0.3] + [t1 - t0]


def render_base(spec, out, compose=None):
    """Décision PAR PLAN (entre deux coupures) pour une image stable, sans saut ni image figée :
    - 2 visages dans le plan : écran divisé (gauche en haut, droite en bas) ;
    - 1 visage : plein écran sur la personne ;
    - aucun visage (plateau, public, plan large) : le plan entier, sans le couper.
    Le cadrage suit doucement la personne à l'intérieur d'un plan (images clés toutes les 1,5 s)."""
    cap = cv2.VideoCapture(spec["src"])
    rx, ry, rw, rh = spec.get("region") or [0, 0, int(cap.get(3)), int(cap.get(4))]
    t0, t1 = spec["start"], spec["end"]
    n = int((t1 - t0) * FPS)
    bounds = scene_cuts(spec, rx, ry, rw, rh)
    shots = []
    for a, b in zip(bounds[:-1], bounds[1:]):
        if b - a < 0.05:
            continue
        times = list(np.arange(a + 0.15, b - 0.1, 1.5)) or [(a + b) / 2]
        keys = []
        for tt in times:
            cap.set(cv2.CAP_PROP_POS_MSEC, (t0 + tt) * 1000)
            ok, fr = cap.read()
            if not ok:
                continue
            fr = fr[ry:ry + rh, rx:rx + rw]
            fs = [f for f in faces(fr) if f[2] > rh * 0.09]
            keys.append((tt, sorted(fs, key=lambda f: f[0])))
        counts = [min(len(k[1]), 2) for k in keys]
        mode = max(set(counts), key=counts.count) if counts else 0
        pts = [(tt, [(f[0], f[1]) for f in fs]) for tt, fs in keys if len(fs) >= mode and mode > 0]
        if mode == 2:
            pts = [(tt, c[:1] + c[-1:]) for tt, c in pts]      # la plus à gauche, la plus à droite
        elif mode == 1:
            pts = [(tt, [max(c, key=lambda p: 0)]) for tt, c in pts]
        shots.append((a, b, mode, pts))

    def centers(shot, t):
        a, b, mode, pts = shot
        if not pts:
            return None
        if t <= pts[0][0]:
            return pts[0][1]
        if t >= pts[-1][0]:
            return pts[-1][1]
        for (ta, ca), (tb, cb) in zip(pts[:-1], pts[1:]):
            if ta <= t <= tb:
                k = (t - ta) / (tb - ta)
                return [(xa + k * (xb - xa), ya + k * (yb - ya)) for (xa, ya), (xb, yb) in zip(ca, cb)]
        return pts[-1][1]

    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-ss", str(t0), "-t", str(t1 - t0), "-i", spec["src"],
                           "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-ac", "2", "-shortest", out],
                          stdin=subprocess.PIPE)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(t0), "-t", str(t1 - t0), "-i", spec["src"],
                            "-vf", f"crop={rw}:{rh}:{rx}:{ry},fps={FPS}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                           stdout=subprocess.PIPE)
    fsize = rw * rh * 3
    _sp = os.path.join(tempfile.mkdtemp(), "seam.png"); seam_png(_sp)
    seam = cv2.cvtColor(np.array(Image.open(_sp)), cv2.COLOR_RGBA2BGRA).astype(np.float32)
    a_ = seam[:, :, 3:4] / 255.0
    fr, si = None, 0
    for i in range(n):
        t = i / FPS
        buf = dec.stdout.read(fsize)
        if len(buf) == fsize:
            fr = np.frombuffer(buf, np.uint8).reshape(rh, rw, 3)
        if fr is None:
            break
        while si + 1 < len(shots) and t >= shots[si][1]:
            si += 1
        shot = shots[si] if shots else (0, 0, 0, [])
        c = centers(shot, t)
        if shot[2] == 2 and c:
            out_f = np.vstack([panel_from(fr, *c[0]), panel_from(fr, *c[1])])
            out_f = (out_f * (1 - a_) + seam[:, :, :3] * a_).astype(np.uint8)
        elif shot[2] == 1 and c:
            out_f = full_from(fr, *c[0])
        else:
            out_f = wide_full(fr)
        if compose:
            out_f = compose(out_f, t)
        ff.stdin.write(out_f.tobytes())
    dec.stdout.close(); ff.stdin.close(); ff.wait()


def wide_full(frame):
    """Plan entier (rien n'est coupé) centré sur un fond flouté plein écran."""
    h, w = frame.shape[:2]
    bg = cv2.GaussianBlur(cv2.resize(frame, (int(H * w / h), H))[:, :W] if int(H * w / h) >= W else cv2.resize(frame, (W, H)), (0, 0), 30)
    bg = cv2.resize(bg, (W, H))
    fh = int(W * h / w)
    fg = cv2.resize(frame, (W, fh), interpolation=cv2.INTER_CUBIC)
    y = (H - fh) // 2
    bg = (bg * 0.55).astype(np.uint8)
    bg[y:y + fh] = fg
    return bg


def run(cmd):
    subprocess.run(cmd, check=True)


# ---------- habillage « loop » (option 3 validée le 07/12) ----------
def _np(img):
    a = np.array(img.convert("RGBA"))
    return a[:, :, [2, 1, 0, 3]].astype(np.float32)      # BGRA


def _blend(frame, layer, x, y):
    h, w = layer.shape[:2]
    h = min(h, frame.shape[0] - y); w = min(w, frame.shape[1] - x)
    if h <= 0 or w <= 0:
        return
    al = layer[:h, :w, 3:4] / 255.0
    reg = frame[y:y + h, x:x + w].astype(np.float32)
    frame[y:y + h, x:x + w] = (reg * (1 - al) + layer[:h, :w, :3] * al).astype(np.uint8)


def ring_layer(p, size=150, ss=3):
    """Anneau LOOPR qui se remplit (p de 0 à 1) : le O devient un compteur."""
    S = size * ss; img = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    m, wd = 12 * ss, 17 * ss
    d.ellipse([m - 3 * ss, m - 3 * ss, S - m + 3 * ss, S - m + 3 * ss], outline=NAVY + (150,), width=wd + 6 * ss)   # halo marine : lisible sur tout fond
    d.ellipse([m, m, S - m, S - m], outline=(255, 255, 255, 235), width=wd)                                        # piste blanche
    if p > 0.004:
        d.arc([m, m, S - m, S - m], -90, -90 + 360 * p, fill=BLUE + (255,), width=wd)                             # progression bleue
    return img.resize((size, size), Image.LANCZOS)


def tag_static(spec):
    img = Image.new("RGBA", (700, 170), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    wm = brand.wordmark(120); sc = 46 / wm.height
    wm = wm.resize((int(wm.width * sc), 46), Image.LANCZOS)
    img.alpha_composite(wm, (170, 28))
    label = ("CLIP %02d · " % spec["n"] if spec.get("n") else "") + "WATCH IT AGAIN"
    d.text((172, 88), label, font=font(26, 700), fill=ICE, stroke_width=3, stroke_fill=NAVY)
    if spec.get("source"):
        d.text((172, 124), spec["source"].upper(), font=font(24, 700), fill=WHITE, stroke_width=3, stroke_fill=NAVY)
    return img


def make_composer(spec, dur, hook_s):
    CX, CY = SAFE_L, SAFE_T
    tag = _np(tag_static(spec)); rings = {}
    hook = None
    if spec.get("hook"):
        hp = tempfile.mktemp(suffix=".png"); hook_png(spec, hp)
        full = np.array(Image.open(hp).convert("RGBA"))
        ys = np.where(full[:, :, 3].max(axis=1) > 0)[0]
        hook = (ys[0], _np(Image.fromarray(full[ys[0]:ys[-1] + 1])))
    caps = sorted(spec.get("captions", []))
    ends = [min(b, caps[i + 1][0] - 0.02) if i + 1 < len(caps) else b for i, (a, b, _) in enumerate(caps)]
    words = []
    for (a, b, text), e in zip(caps, ends):
        toks = tokens(text); wts = [len(w) + 2 for w, _ in toks]; tot = sum(wts); t0 = max(a, hook_s); acc = 0; sl = []
        for (w, hl), wt in zip(toks, wts):
            sl.append((t0 + (e - t0) * acc / tot, t0 + (e - t0) * (acc + wt) / tot)); acc += wt
        words.append((t0, e, toks, sl))
    cache = {}
    fnt = font(92)
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))

    def cap_layer(ci, wi):
        key = (ci, wi)
        if key in cache:
            return cache[key]
        toks = words[ci][2]
        up = [(w.upper(), hl) for w, hl in toks]
        lines = layout(tmp, up, fnt, 780)[:3]
        lh = 118
        img = Image.new("RGBA", (W, len(lines) * lh + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        sp = d.textlength(" ", font=fnt); idx = 0; y = 10
        for line in lines:
            x = 130
            for w, hl, tw in line:
                if idx == wi:
                    d.rectangle([x - 14, y + 8, x + tw + 14, y + lh - 6], fill=BLUE + (255,))
                d.text((x, y), w, font=fnt, fill=ICE if hl else WHITE, stroke_width=11, stroke_fill=NAVY)
                x += tw + sp; idx += 1
            y += lh
        cache[key] = _np(img)
        return cache[key]

    def compose(frame, t):
        if spec.get("brand", True):
            q = min(int(t / dur * 60), 60)
            if q not in rings:
                rings[q] = _np(ring_layer(q / 60))
            _blend(frame, rings[q], CX, CY)
            _blend(frame, tag, CX, CY - 10)
            if hook is not None and t < hook_s:
                _blend(frame, hook[1], 0, int(hook[0]))
            bar = frame[1892:1912]
            bar[:] = (bar * 0.72 + 255 * 0.28).astype(np.uint8)
            bar[:, :int(W * t / dur)] = (BLUE[2], BLUE[1], BLUE[0])
        for ci, (a, e, toks, sl) in enumerate(words):
            if a <= t < e:
                wi = max(i for i, (s0, s1) in enumerate(sl) if s0 <= t or i == 0)
                _blend(frame, cap_layer(ci, wi), 0, 1130)
                break
        return frame
    return compose


def main(spec_path, out):
    global FPS
    spec = json.load(open(spec_path))
    _fps = cv2.VideoCapture(spec["src"]).get(cv2.CAP_PROP_FPS) or 30
    FPS = 25 if abs(_fps - 25) < 1 else (24 if abs(_fps - 24) < 0.5 else 30)
    tmp = tempfile.mkdtemp(prefix="loopr_")
    hook_s, end_s = (spec.get("hook_secs", 3.0) if spec.get("hook") else 0.0), spec.get("end_secs", 3.0)
    dur = spec["end"] - spec["start"]
    clip = os.path.join(tmp, "clip.mp4")
    render_base(spec, clip, make_composer(spec, dur, hook_s))
    if not spec.get("end_card", True):
        os.replace(clip, out); print("OK", out); return
    end_png(os.path.join(tmp, "end.png"))
    endv = os.path.join(tmp, "end.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-t", str(end_s), "-i", os.path.join(tmp, "end.png"),
         "-f", "lavfi", "-t", str(end_s), "-i", "anullsrc=r=48000:cl=stereo",
         "-vf", f"fps={FPS},format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac", "-shortest", endv])
    run(["ffmpeg", "-v", "error", "-y", "-i", clip, "-i", endv, "-filter_complex",
         "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]", "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac",
         "-movflags", "+faststart", out])
    print("OK", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
