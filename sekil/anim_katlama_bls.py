"""Animasyon 2 (katlama) ve 3 (BLS taraması): gerçek TESS verisi, π Mensae c (TIC 261136679), sektör 61."""
import sys, glob, numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
from astropy.io import fits
from scipy.ndimage import median_filter
from astropy.timeseries import BoxLeastSquares
FITS, OUT2, OUT3 = sys.argv[1], sys.argv[2], sys.argv[3]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                     "axes.spines.top": False, "axes.spines.right": False})
d = fits.open(FITS)[1].data
ok = (d["QUALITY"] == 0) & np.isfinite(d["PDCSAP_FLUX"]) & np.isfinite(d["TIME"])
t = d["TIME"][ok]; f = d["PDCSAP_FLUX"][ok]; f = f / np.median(f)
x = f / median_filter(f, 541, mode="nearest") - 1          # 0,75 g kayan medyan ile detrend
y = x * 1e3                                                   # binde bir
P0, T0 = 6.2678, 2967.6729                                    # katalog periyodu, bir geçiş ortası
G, K = "#A8A8A8", "#1A1A1A"

def kaydet(kareler, yol, ms):
    kareler[0].save(yol, save_all=True, append_images=kareler[1:], duration=ms, loop=0, optimize=True)
def kare(fig):
    fig.canvas.draw(); im = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3]); plt.close(fig); return im

def bin_ort(ph, v, kenar):
    i = np.digitize(ph, kenar); m = np.full(len(kenar) - 1, np.nan)
    for j in range(1, len(kenar)):
        s = i == j
        if s.sum() > 3: m[j - 1] = v[s].mean()
    return 0.5 * (kenar[1:] + kenar[:-1]), m

# ---------------- Animasyon 2: katlama ----------------
bas = T0 - 0.5 * P0 - np.ceil((T0 - 0.5 * P0 - t.min()) / P0) * P0
parca = [(bas + i * P0, bas + (i + 1) * P0) for i in range(6)]
parca = [(a, b) for a, b in parca if ((t >= a) & (t < b)).sum() > 500]
kenar = np.linspace(-12, 12, 73)
kareler = []
ylim = (-0.75, 0.55)
for adim in range(len(parca) + 1):
    for alt in range(8 if adim < len(parca) else 20):
        fig, (a, b) = plt.subplots(2, 1, figsize=(7.2, 5.4), dpi=90, gridspec_kw={"height_ratios": [1, 1.15]})
        a.plot(t, y, ".", ms=1, color=G)
        for i, (p, q) in enumerate(parca):
            if i < adim: a.axvspan(p, q, color="#E6E6E6", zorder=0)
            elif i == adim and adim < len(parca): a.axvspan(p, q, color="#C8C8C8", zorder=0)
            a.axvline(p, color="#777777", lw=0.6, ls="--")
        a.set_ylim(ylim); a.set_ylabel("‰"); a.set_xlabel("zaman (gün)")
        a.set_title(f"1) Işık eğrisi {P0:.2f} günlük parçalara kesilir", loc="left", fontsize=10)
        hepsi = []
        for i, (p, q) in enumerate(parca[:adim]):
            s = (t >= p) & (t < q); ph = (t[s] - (p + 0.5 * P0)) * 24
            b.plot(ph, y[s], ".", ms=1.4, color=G, alpha=0.8); hepsi.append((ph, y[s]))
        if adim < len(parca) and alt > 0:      # yeni parça kayarak gelir
            p, q = parca[adim]; s = (t >= p) & (t < q); ph = (t[s] - (p + 0.5 * P0)) * 24
            off = (1 - alt / 7) * 0.9
            b.plot(ph, y[s] + off, ".", ms=1.4, color="#555555")
        if hepsi:
            ph = np.concatenate([h[0] for h in hepsi]); v = np.concatenate([h[1] for h in hepsi])
            c, m = bin_ort(ph, v, kenar); b.plot(c, m, "-", color=K, lw=2)
        b.set_xlim(-12, 12); b.set_ylim(ylim[0], ylim[1] + 0.9); b.set_ylabel("‰")
        b.set_xlabel("parçanın ortasına göre zaman (saat)")
        b.set_title(f"2) Parçalar üst üste konur: {adim} parça. Geçişler aynı yere düşer, gürültü söner",
                    loc="left", fontsize=10)
        fig.suptitle("Katlama: gerçek TESS verisi, π Mensae c (düşüş binde 0,3)", x=0.01, ha="left", weight="bold")
        fig.tight_layout(); kareler.append(kare(fig))
kaydet(kareler, OUT2, 90); print(OUT2, len(kareler))

# ---------------- Animasyon 3: BLS taraması ----------------
tb = np.arange(t.min(), t.max(), 10 / 1440); ib = np.digitize(t, tb)
T = np.array([t[ib == k].mean() for k in np.unique(ib)]); Y = np.array([y[ib == k].mean() for k in np.unique(ib)])
bls = BoxLeastSquares(T, Y)
Pg = np.exp(np.linspace(np.log(1.0), np.log(10.0), 4000))
res = bls.power(Pg, [0.06, 0.09, 0.12, 0.16])
guc = res.power
# tarama yolu: yavaşça artan deneme periyotları, doğru periyotta yavaşla
yol = list(np.exp(np.linspace(np.log(1.0), np.log(P0 * 0.97), 48))) + \
      list(np.linspace(P0 * 0.97, P0, 14)) + [P0] * 18 + list(np.linspace(P0, 10.0, 18))
kareler = []
kenar = np.linspace(-0.5, 0.5, 121)
for Pd in yol:
    t0 = T0
    ph = ((T - t0) / Pd + 0.5) % 1 - 0.5
    fig, (a, b) = plt.subplots(2, 1, figsize=(7.2, 5.4), dpi=90)
    a.plot(ph, Y, ".", ms=1.4, color=G)
    c, m = bin_ort(ph, Y, kenar); a.plot(c, m, "-", color=K, lw=1.6)
    a.set_xlim(-0.5, 0.5); a.set_ylim(-0.6, 0.45); a.set_ylabel("‰"); a.set_xlabel("faz (bir tam tur = 1)")
    dogru = abs(Pd - P0) < 0.01
    a.set_title(f"Deneme periyodu {Pd:5.2f} gün ile katlanmış eğri" + ("  ← çukur belirdi" if dogru else ""),
                loc="left", fontsize=10, weight="bold" if dogru else "normal")
    s = Pg <= Pd
    b.plot(Pg[s], guc[s], color=K, lw=1); b.set_xlim(1, 10); b.set_ylim(0, guc.max() * 1.12)
    b.axvline(Pd, color="#777777", lw=0.8, ls="--")
    b.set_xlabel("deneme periyodu (gün)"); b.set_ylabel("BLS puanı")
    b.set_title("Her deneme periyodunun puanı: en yüksek tepe = aday", loc="left", fontsize=10)
    if Pd >= P0: b.annotate("6,27 gün: π Mensae c", (P0, guc[np.argmin(np.abs(Pg - P0))]),
                            xytext=(7.3, guc.max() * 1.02), arrowprops=dict(arrowstyle="->", lw=0.8), fontsize=9)
    fig.suptitle("BLS: tüm periyotlar denenir (gerçek TESS verisi)", x=0.01, ha="left", weight="bold")
    fig.tight_layout(); kareler.append(kare(fig))
kareler += [kareler[-1]] * 10
kaydet(kareler, OUT3, 110); print(OUT3, len(kareler))
