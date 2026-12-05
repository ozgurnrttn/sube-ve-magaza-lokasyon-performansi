# -*- coding: utf-8 -*-
"""Cevrimdisi calisan gomulu SVG grafikler. Renkler CSS degiskeninden, yedegi koyu tema."""
import json, pathlib
import pandas as pd, numpy as np

OUT = pathlib.Path("cikti")
H = json.load(open(OUT / "hazirlik.json", encoding="utf-8"))
K = json.load(open(OUT / "kpi.json", encoding="utf-8"))
T = pd.read_pickle(OUT / "sube.pkl")
g = pd.read_pickle(OUT / "gun.pkl")

AC = "var(--ch-a,#8b5cf6)"; AC2 = "var(--ch-b,#22d3ee)"; AC3 = "var(--ch-c,#f472b6)"
WARN = "var(--ch-w,#fbbf24)"; YES = "var(--ch-g,#34d399)"; GRID = "var(--ch-grid,#2a2738)"
TXT = "var(--ch-tx,#b2bed6)"; TXT2 = "var(--ch-tx2,#8793ad)"; NOTR = "#4b5878"
GRUP_R = {1: AC, 2: AC2, 3: AC3}

def svg(w, h, ic, aria):
    return (f'<svg class="grafik" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="{aria}" '
            f'xmlns="http://www.w3.org/2000/svg" font-family="Inter, system-ui, sans-serif">{ic}</svg>')

def yazi(x, y, t, boy=10, renk=None, hiza="start", kalin=False, dondur=None):
    r = renk or TXT2
    d = f' transform="rotate({dondur},{x:.1f},{y:.1f})"' if dondur else ""
    a = ' font-weight="600"' if kalin else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{boy}" fill="{r}" text-anchor="{hiza}"{a}{d}>{t}</text>'

def izgara(x0, x1, y0, y1, n, enb, enk=0, bicim="{:.0f}", birim="", onek=""):
    p = []
    for i in range(n + 1):
        v = enk + (enb - enk) * i / n
        y = y1 - (y1 - y0) * i / n
        p.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1"/>')
        p.append(yazi(x0 - 6, y + 3.2, onek + bicim.format(v).replace(",", "\u00a0") + birim, 9, TXT2, "end"))
    return "".join(p)

def tr(x, ond=0):
    return f"{x:,.{ond}f}".replace(",", "\u00a0").replace(".", ",")

def kutu(x, y, w, h, renk, rx=3, op=None):
    o = f' opacity="{op}"' if op else ""
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,0.1):.1f}" height="{max(h,0.1):.1f}" rx="{rx}" fill="{renk}"{o}/>'

def lejant(ogeler, x, y, bosluk=150):
    p = []
    for i, (ad, renk) in enumerate(ogeler):
        cx = x + i * bosluk
        p.append(kutu(cx, y - 9, 11, 11, renk, 2.5))
        p.append(yazi(cx + 16, y, ad, 10, TXT))
    return "".join(p)

KAT_KISA = {"SCHOOL AND OFFICE SUPPLIES": "SCHOOL/OFFICE", "PLAYERS AND ELECTRONICS": "ELECTRONICS",
            "HOME AND KITCHEN I": "HOME/KITCHEN I", "HOME AND KITCHEN II": "HOME/KITCHEN II",
            "LIQUOR,WINE,BEER": "LIQUOR/WINE/BEER", "BREAD/BAKERY": "BREAD/BAKERY"}
def kk(s): return KAT_KISA.get(s, s)

G = {}

# ---------------------------------------------------------------- 1) sales = miktar kaniti
def g_kanit():
    x0, x1, y0, y1 = 150, 672, 26, 300
    d = H["miktar_kaniti"]["tartili"]
    d = dict(sorted(d.items(), key=lambda kv: -kv[1]))
    n = len(d) + 1
    gw = (y1 - y0) / n
    p = []
    for i in range(0, 101, 25):
        x = x0 + (x1 - x0) * i / 100
        p.append(f'<line x1="{x:.1f}" y1="{y0}" x2="{x:.1f}" y2="{y1}" stroke="{GRID}" stroke-width="1"/>')
        p.append(yazi(x, y1 + 14, f"%{i}", 9, TXT2, "middle"))
    for i, (k, v) in enumerate(d.items()):
        cy = y0 + gw * i + 3
        p.append(kutu(x0, cy, (x1 - x0) * v / 100, gw - 7, WARN, 2.5))
        p.append(yazi(x0 - 8, cy + gw / 2 - 1, kk(k), 9.5, TXT, "end"))
        p.append(yazi(x0 + (x1 - x0) * v / 100 + 6, cy + gw / 2 - 1, f"%{tr(v,1)}", 9, TXT2))
    cy = y0 + gw * len(d) + 3
    p.append(kutu(x0, cy, 2, gw - 7, NOTR, 1))
    p.append(yazi(x0 - 8, cy + gw / 2 - 1, f"diger {H['miktar_kaniti']['paketli_sifir']} paketli kategori", 9.5, TXT2, "end"))
    p.append(yazi(x0 + 10, cy + gw / 2 - 1, "%0,0 — tek bir kusurat yok", 9, WARN))
    return svg(730, 322, "".join(p), "Kesirli deger orani kategori bazinda")
G["kanit"] = g_kanit()

# ---------------------------------------------------------------- 2) acilis + kapanis zaman cizelgesi
def g_acilis():
    x0, x1, y0 = 40, 700, 26
    t0, t1 = pd.Timestamp("2013-01-01"), pd.Timestamp("2017-08-15")
    sb = sorted(T.index) + [52]
    sh = 5.6
    y1 = y0 + len(sb) * sh
    def px(d): return x0 + (x1 - x0) * ((pd.Timestamp(d) - t0).days / (t1 - t0).days)
    p = []
    for y in range(2013, 2018):
        x = px(f"{y}-01-01")
        p.append(f'<line x1="{x:.1f}" y1="{y0-6}" x2="{x:.1f}" y2="{y1+4}" stroke="{GRID}" stroke-width="1"/>')
        p.append(yazi(x, y0 - 10, str(y), 9, TXT2, "middle"))
    ilk = g[g.acik].groupby("store_nbr").date.min()
    kap = {r["sube"]: [] for r in K["kapanis_donemi"]}
    for r in K["kapanis_donemi"]:
        kap[r["sube"]].append((r["bas"], r["son"]))
    for i, s in enumerate(sb):
        cy = y0 + i * sh
        a0 = px(ilk[s])
        gec = ilk[s] > pd.Timestamp("2013-02-01")
        p.append(kutu(x0, cy, a0 - x0, sh - 2, NOTR, 1, 0.22))
        p.append(kutu(a0, cy, x1 - a0, sh - 2, WARN if s == 52 else (AC2 if gec else AC), 1, 0.85))
        for b, e in kap.get(s, []):
            p.append(kutu(px(b), cy - 0.5, max(px(e) - px(b), 1.5), sh - 1, AC3, 0.5))
        if gec or kap.get(s):
            p.append(yazi(x1 + 5, cy + sh - 2.2, str(s), 8, TXT2))
    p.append(yazi(x0, y1 + 20, "mor: bastan beri acik · camgobegi: sonradan acilan · pembe: 5 gunden uzun kapanis · "
                  "sari: sube 52 (118 gun)", 9, TXT2))
    return svg(730, y1 + 32, "".join(p), "Sube acilis ve kapanis zaman cizelgesi")
G["acilis"] = g_acilis()

# ---------------------------------------------------------------- 3) siralama degisimi
def g_normalize():
    x0, x1, y0, y1 = 110, 620, 30, 330
    a = g[g.acik]
    tum = a.groupby("store_nbr").birim.sum()
    s1 = tum.rank(ascending=False)
    s2 = T.gun_islem.rank(ascending=False)
    n = len(tum)
    def yy(r): return y0 + (y1 - y0) * (r - 1) / (n - 1)
    p = [yazi(x0, y0 - 12, "Tum gecmis toplam hacim", 10, TXT, "middle", True),
         yazi(x1, y0 - 12, "Ortak pencere gunluk islem", 10, TXT, "middle", True)]
    fark = (s1[s2.index] - s2).abs()
    vurgu = set(fark.nlargest(6).index) | {52}
    for s in s1.index:
        r1 = s1[s]
        if s == 52:
            p.append(f'<line x1="{x0}" y1="{yy(r1):.1f}" x2="{x1}" y2="{yy(n):.1f}" stroke="{WARN}" '
                     f'stroke-width="1.6" stroke-dasharray="3 3" opacity="0.9"/>')
            p.append(yazi(x1 + 8, yy(n) + 3, "52 · siralanmadi", 9, WARN))
            continue
        r2 = s2[s]
        v = s in vurgu
        p.append(f'<line x1="{x0}" y1="{yy(r1):.1f}" x2="{x1}" y2="{yy(r2):.1f}" '
                 f'stroke="{AC2 if v else NOTR}" stroke-width="{1.8 if v else 0.9}" opacity="{0.95 if v else 0.33}"/>')
        if v:
            p.append(yazi(x0 - 8, yy(r1) + 3, f"{int(r1)}. sube {s}", 9, AC2, "end"))
            p.append(yazi(x1 + 8, yy(r2) + 3, f"{int(r2)}.", 9, AC2))
    return svg(730, 348, "".join(p), "Siralama degisimi: toplam hacim ve gunluk islem")
G["normalize"] = g_normalize()

# ---------------------------------------------------------------- 4) sube gunluk islem
def g_sube():
    x0, x1, y0, y1 = 48, 712, 26, 250
    d = T.sort_values("gun_islem", ascending=False)
    n = len(d); gw = (x1 - x0) / n
    enb = 4600
    p = [izgara(x0, x1, y0, y1, 4, enb)]
    for i, (s, r) in enumerate(d.iterrows()):
        cx = x0 + gw * i
        h = (y1 - y0) * r.gun_islem / enb
        p.append(kutu(cx + 0.6, y1 - h, gw - 1.6, h, GRUP_R[int(r.grup)], 1.5))
        p.append(yazi(cx + gw / 2, y1 + 10, str(s), 7, TXT2, "middle"))
    med = T.gun_islem.median()
    ym = y1 - (y1 - y0) * med / enb
    p.append(f'<line x1="{x0}" y1="{ym:.1f}" x2="{x1}" y2="{ym:.1f}" stroke="{WARN}" stroke-width="1.3" stroke-dasharray="5 4"/>')
    p.append(yazi(x1, ym - 5, f"medyan {tr(med)}", 9, WARN, "end"))
    p.append(lejant([("Grup 1", AC), ("Grup 2", AC2), ("Grup 3", AC3)], x0, y1 + 30, 90))
    return svg(730, y1 + 42, "".join(p), "Sube bazinda gunluk ortalama islem")
G["sube"] = g_sube()

# ---------------------------------------------------------------- 5) eyalet
def g_eyalet():
    x0, x1, y0 = 182, 650, 26
    d = sorted(K["eyalet"], key=lambda r: -r["pay"])
    sh = 19; y1 = y0 + len(d) * sh
    enb = max(r["gun_islem"] for r in d) * 1.05
    p = []
    for i in range(0, 5):
        x = x0 + (x1 - x0) * i / 4
        p.append(f'<line x1="{x:.1f}" y1="{y0}" x2="{x:.1f}" y2="{y1}" stroke="{GRID}" stroke-width="1"/>')
        p.append(yazi(x, y1 + 14, tr(enb * i / 4), 9, TXT2, "middle"))
    for i, r in enumerate(d):
        cy = y0 + sh * i + 2
        w = (x1 - x0) * r["gun_islem"] / enb
        p.append(kutu(x0, cy, w, sh - 6, AC, 2.5))
        ad = r["state"][:22] + ("…" if len(r["state"]) > 22 else "")
        p.append(yazi(x0 - 8, cy + sh / 2, f'{ad} ({r["sube"]})', 9.5, TXT, "end"))
        p.append(yazi(x0 + w + 6, cy + sh / 2, f'{tr(r["gun_islem"])} · %{tr(r["pay"],1)} pay', 9, TXT2))
    p.append(yazi(x0, y1 + 30, "Çubuk: şube başına günlük ortalama işlem · parantez: şube sayısı", 9, TXT2))
    return svg(730, y1 + 42, "".join(p), "Eyalet bazinda gunluk islem ve hacim payi")
G["eyalet"] = g_eyalet()

# ---------------------------------------------------------------- 6) magaza tipi
def g_tip():
    x0, x1, y0, y1 = 56, 700, 26, 210
    d = K["tip"]; n = len(d); gw = (x1 - x0) / n
    p = [izgara(x0, x1, y0, y1, 4, 3600)]
    for i, r in enumerate(d):
        cx = x0 + gw * i + gw / 2
        h = (y1 - y0) * r["gun_islem"] / 3600
        p.append(kutu(cx - 36, y1 - h, 72, h, AC, 3))
        p.append(yazi(cx, y1 - h - 7, tr(r["gun_islem"]), 10, TXT, "middle", True))
        p.append(yazi(cx, y1 + 16, f'Tip {r["type"]}', 11, TXT, "middle", True))
        p.append(yazi(cx, y1 + 30, f'{r["sube"]} şube', 9, TXT2, "middle"))
        p.append(yazi(cx, y1 + 43, f'sepet {tr(r["birim_islem"],2)}', 9, TXT2, "middle"))
        p.append(yazi(cx, y1 + 56, f'kategori %{tr(r["kategori"],1)}', 9, TXT2, "middle"))
    return svg(730, y1 + 68, "".join(p), "Magaza tipine gore gunluk islem")
G["tip"] = g_tip()

# ---------------------------------------------------------------- 7) aylik trend
def g_trend():
    x0, x1, y0, y1 = 58, 712, 26, 220
    d = pd.DataFrame(K["ay"])
    n = len(d); enb = d.sube_gun_islem.max() * 1.12
    p = [izgara(x0, x1, y0, y1, 4, enb)]
    def X(i): return x0 + (x1 - x0) * i / (n - 1)
    def Y(v): return y1 - (y1 - y0) * v / enb
    pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(d.sube_gun_islem))
    p.append(f'<polyline points="{pts}" fill="none" stroke="{AC}" stroke-width="2"/>')
    for i, r in d.iterrows():
        if r.ay.endswith("-01"):
            p.append(f'<line x1="{X(i):.1f}" y1="{y0}" x2="{X(i):.1f}" y2="{y1}" stroke="{GRID}" stroke-width="1"/>')
            p.append(yazi(X(i), y1 + 14, r.ay[:4], 9, TXT2, "middle"))
        if r.ay.endswith("-12"):
            p.append(f'<circle cx="{X(i):.1f}" cy="{Y(r.sube_gun_islem):.1f}" r="2.6" fill="{WARN}"/>')
    i16 = d.index[d.ay == "2016-04"][0]
    p.append(f'<line x1="{X(i16):.1f}" y1="{y0}" x2="{X(i16):.1f}" y2="{y1}" stroke="{AC3}" stroke-width="1.2" stroke-dasharray="4 3"/>')
    p.append(yazi(X(i16) + 5, y0 + 12, "Nis 2016 deprem", 9, AC3))
    p.append(yazi(x0, y1 + 32, "Çizgi: açık şube-gün başına ortalama işlem · sarı nokta: Aralık", 9, TXT2))
    return svg(730, y1 + 44, "".join(p), "Aylik islem trendi")
G["trend"] = g_trend()

# ---------------------------------------------------------------- 8) mevsimsellik
def g_mevsim():
    p = []
    # ay endeksi
    x0, x1, y0, y1 = 52, 350, 36, 200
    d = K["ay_endeks"]; gw = (x1 - x0) / 12
    p.append(yazi(x0, y0 - 12, "Ay endeksi", 10, TXT, "start", True))
    p.append(izgara(x0, x1, y0, y1, 3, 130, 70))
    for i, r in enumerate(d):
        cx = x0 + gw * i
        h = (y1 - y0) * (r["endeks"] - 70) / 60
        p.append(kutu(cx + 1.2, y1 - h, gw - 2.8, h, AC if r["endeks"] >= 100 else NOTR, 1.5))
        p.append(yazi(cx + gw / 2, y1 + 11, r["ay"][:1] if r["ay"] != "Mart" else "Mr", 8, TXT2, "middle"))
    # hafta gunu
    x0b, x1b = 418, 712
    d2 = K["hafta_gunu"]; gw2 = (x1b - x0b) / 7
    p.append(yazi(x0b, y0 - 12, "Hafta günü endeksi", 10, TXT, "start", True))
    p.append(izgara(x0b, x1b, y0, y1, 3, 130, 70))
    for i, r in enumerate(d2):
        cx = x0b + gw2 * i
        h = (y1 - y0) * (r["endeks"] - 70) / 60
        p.append(kutu(cx + 2, y1 - h, gw2 - 5, h, AC2 if i >= 5 else AC, 1.5))
        p.append(yazi(cx + gw2 / 2, y1 + 11, r["gun"][:3], 8, TXT2, "middle"))
        p.append(yazi(cx + gw2 / 2, y1 - h - 5, tr(r["endeks"], 0), 8.5, TXT, "middle"))
    return svg(730, y1 + 26, "".join(p), "Ay ve hafta gunu endeksleri")
G["mevsim"] = g_mevsim()

# ---------------------------------------------------------------- 9) davranis gruplari
def g_grup():
    x0, x1, y0, y1 = 62, 700, 28, 290
    xs, ys = np.log(T.gun_islem), T.hafta_sonu
    xa, xb = xs.min() * 0.985, xs.max() * 1.012
    ya, yb = 45, 140
    p = [izgara(x0, x1, y0, y1, 4, yb, ya)]
    for v in [600, 1000, 2000, 3000, 4500]:
        x = x0 + (x1 - x0) * (np.log(v) - xa) / (xb - xa)
        p.append(f'<line x1="{x:.1f}" y1="{y0}" x2="{x:.1f}" y2="{y1}" stroke="{GRID}" stroke-width="1"/>')
        p.append(yazi(x, y1 + 14, tr(v), 9, TXT2, "middle"))
    y100 = y1 - (y1 - y0) * (100 - ya) / (yb - ya)
    p.append(f'<line x1="{x0}" y1="{y100:.1f}" x2="{x1}" y2="{y100:.1f}" stroke="{WARN}" stroke-width="1.2" stroke-dasharray="5 4"/>')
    p.append(yazi(x1 - 2, y100 - 5, "hafta sonu = hafta içi", 9, WARN, "end"))
    kon = []
    for s, r in T.iterrows():
        cx = x0 + (x1 - x0) * (np.log(r.gun_islem) - xa) / (xb - xa)
        cy = y1 - (y1 - y0) * (min(max(r.hafta_sonu, ya), yb) - ya) / (yb - ya)
        rad = 3 + (r.birim_islem - 6.5) * 1.05
        p.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{max(rad,2.6):.1f}" fill="{GRUP_R[int(r.grup)]}" opacity="0.8"/>')
        if r.hafta_sonu < 100 or r.gun_islem > 3200:
            ey = cy - rad - 5
            while any(abs(ey - oy) < 10 and abs(cx - ox) < 46 for ox, oy in kon):
                ey -= 10
            kon.append((cx, ey))
            p.append(yazi(cx, ey, str(s), 8.5, TXT, "middle", True))
    p.append(yazi(x0, y1 + 32, "Yatay: günlük işlem (log) · dikey: hafta sonu endeksi · daire çapı: işlem başına birim", 9, TXT2))
    p.append(lejant([("Grup 1 (29)", AC), ("Grup 2 (7)", AC2), ("Grup 3 (17)", AC3)], x0, y1 + 50, 110))
    return svg(730, y1 + 62, "".join(p), "Davranis gruplari dagilimi")
G["grup"] = g_grup()

# ---------------------------------------------------------------- 10) kategori paylari
def g_kategori():
    x0, x1, y0 = 158, 660, 24
    d = K["kategori"][:18]
    sh = 15.5; y1 = y0 + len(d) * sh
    enb = d[0]["pay"] * 1.06
    p = []
    for i in range(0, 5):
        x = x0 + (x1 - x0) * i / 4
        p.append(f'<line x1="{x:.1f}" y1="{y0}" x2="{x:.1f}" y2="{y1}" stroke="{GRID}" stroke-width="1"/>')
        p.append(yazi(x, y1 + 13, f"%{tr(enb*i/4,0)}", 9, TXT2, "middle"))
    for i, r in enumerate(d):
        cy = y0 + sh * i + 1.5
        w = (x1 - x0) * r["pay"] / enb
        p.append(kutu(x0, cy, w, sh - 5, AC if i < 5 else NOTR, 2))
        p.append(yazi(x0 - 7, cy + sh / 2 - 1, kk(r["kategori"]), 9, TXT, "end"))
        p.append(yazi(x0 + w + 6, cy + sh / 2 - 1, f'%{tr(r["pay"],2)}', 9, TXT2))
    p.append(yazi(x0, y1 + 29, f'İlk 18 kategori gösteriliyor; toplam {len(K["kategori"])} kategori var.', 9, TXT2))
    return svg(730, y1 + 40, "".join(p), "Kategori paylari")
G["kategori"] = g_kategori()

# ---------------------------------------------------------------- 11) uzmanlasma isi haritasi
def g_sapma():
    kat = pd.read_pickle(OUT / "kategori.pkl")
    kp = kat[(kat.ay >= "2015-11") & (kat.store_nbr != 52)]
    pv = kp.pivot_table(index="store_nbr", columns="family", values="birim", aggfunc="sum").fillna(0)
    pay = pv.div(pv.sum(axis=1), axis=0) * 100
    kols = [r["kategori"] for r in K["kategori"][:8]]
    ulke = pd.Series({k: r["pay"] for k, r in zip([x["kategori"] for x in K["kategori"]], K["kategori"])})
    sap = pay[kols].sub(ulke[kols], axis=1)
    sira = sap.abs().max(axis=1).nlargest(20).index
    sap = sap.loc[sira]
    x0, y0 = 196, 54; cw, chh = 60, 15.5
    p = [yazi(x0 - 8, y0 - 26, "ülke payından sapma (puan)", 9, TXT2, "end")]
    for j, k in enumerate(kols):
        p.append(yazi(x0 + cw * j + cw / 2, y0 - 8, kk(k)[:11], 8, TXT2, "middle", dondur=-18))
    enb = 15
    for i, s in enumerate(sira):
        cy = y0 + chh * i
        p.append(yazi(x0 - 8, cy + chh / 2 + 2.5, f"şube {s} · {T.city[s][:11]}", 8.5, TXT, "end"))
        for j, k in enumerate(kols):
            v = sap.loc[s, k]
            o = min(abs(v) / enb, 1) * 0.88 + 0.06
            p.append(kutu(x0 + cw * j + 1, cy + 1, cw - 2, chh - 2.5, YES if v > 0 else AC3, 1.5, round(o, 2)))
            if abs(v) >= 4:
                p.append(yazi(x0 + cw * j + cw / 2, cy + chh / 2 + 2.5, f"{v:+.0f}".replace("-", "−"), 8, "#0b0a12", "middle", True))
    y1 = y0 + chh * len(sira)
    p.append(yazi(x0 - 8, y1 + 18, "yeşil: ülke ortalamasının üstünde", 9, YES, "end"))
    p.append(yazi(x0 + 4, y1 + 18, "pembe: altında", 9, AC3))
    return svg(730, y1 + 30, "".join(p), "Sube kategori sapma isi haritasi")
G["sapma"] = g_sapma()

# ---------------------------------------------------------------- 12) buyume
def g_buyume():
    x0, x1, y0, y1 = 48, 712, 30, 220
    a = g[g.acik]
    son = a[a.date > "2016-08-15"]; onc = a[(a.date > "2015-08-15") & (a.date <= "2016-08-15")]
    ort = sorted(set(son.store_nbr) & set(onc.store_nbr))
    b = ((son[son.store_nbr.isin(ort)].groupby("store_nbr").transactions.mean() /
          onc[onc.store_nbr.isin(ort)].groupby("store_nbr").transactions.mean() - 1) * 100).sort_values()
    n = len(b); gw = (x1 - x0) / n
    lo, hi = -22, 26
    p = [izgara(x0, x1, y0, y1, 4, hi, lo, "{:+.0f}", "%")]
    y_0 = y1 - (y1 - y0) * (0 - lo) / (hi - lo)
    p.append(f'<line x1="{x0}" y1="{y_0:.1f}" x2="{x1}" y2="{y_0:.1f}" stroke="{TXT2}" stroke-width="1.3"/>')
    for i, (s, v) in enumerate(b.items()):
        cx = x0 + gw * i
        yv = y1 - (y1 - y0) * (min(max(v, lo), hi) - lo) / (hi - lo)
        p.append(kutu(cx + 0.7, min(yv, y_0), gw - 1.8, abs(yv - y_0), YES if v > 0 else AC3, 1.5))
        p.append(yazi(cx + gw / 2, y1 + 11, str(s), 7, TXT2, "middle"))
    med = b.median(); ym = y1 - (y1 - y0) * (med - lo) / (hi - lo)
    p.append(f'<line x1="{x0}" y1="{ym:.1f}" x2="{x1}" y2="{ym:.1f}" stroke="{WARN}" stroke-width="1.2" stroke-dasharray="5 4"/>')
    p.append(yazi(x1, ym - 5, f"medyan %{tr(med,1)}", 9, WARN, "end"))
    p.append(yazi(x0, y1 + 30, "Aynı şubelerin 12 aylık işlem ortalaması: 2016-08→2017-08 / 2015-08→2016-08", 9, TXT2))
    return svg(730, y1 + 42, "".join(p), "Like-for-like buyume")
G["buyume"] = g_buyume()

# ---------------------------------------------------------------- 13) bulgu matrisi
def g_firsat():
    B = K["bulgu"]
    turler = sorted({b["tur"] for b in B})
    subeler = sorted({b["sube"] for b in B}, key=lambda s: -sum(1 for b in B if b["sube"] == s))
    x0, y0 = 150, 64; cw = (690 - x0) / len(subeler); chh = 26
    p = []
    for j, s in enumerate(subeler):
        p.append(yazi(x0 + cw * j + cw / 2, y0 - 10, str(s), 9, TXT, "middle", True))
    p.append(yazi(x0 - 8, y0 - 10, "şube", 9, TXT2, "end"))
    for i, t in enumerate(turler):
        cy = y0 + chh * i
        p.append(yazi(x0 - 8, cy + chh / 2 + 3, t, 9.5, TXT, "end"))
        for j, s in enumerate(subeler):
            hit = [b for b in B if b["sube"] == s and b["tur"] == t]
            if hit:
                f = abs(hit[0]["fark"])
                o = min(f / 30, 1) * 0.78 + 0.22
                p.append(kutu(x0 + cw * j + 1.5, cy + 2, cw - 3, chh - 5, AC3, 2, round(o, 2)))
                p.append(yazi(x0 + cw * j + cw / 2, cy + chh / 2 + 3, f"−{f:.0f}", 8, "#0b0a12", "middle", True))
            else:
                p.append(kutu(x0 + cw * j + 1.5, cy + 2, cw - 3, chh - 5, GRID, 2, 0.4))
    y1 = y0 + chh * len(turler)
    p.append(yazi(0, y1 + 20, "Sayı: kendi davranış grubunun medyanından yüzde farkı", 9, TXT2))
    return svg(730, y1 + 32, "".join(p), "Bulgu matrisi")
G["firsat"] = g_firsat()

json.dump(G, open(OUT / "grafik.json", "w", encoding="utf-8"), ensure_ascii=False)
print(f"{len(G)} grafik: {', '.join(G)}")
print("toplam", sum(len(v) for v in G.values()), "karakter")
