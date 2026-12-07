"""Animasyon 1: gezegen geçişi ve eşzamanlı ışık eğrisi (şematik)."""
import sys, numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
OUT = sys.argv[1]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
# yıldız diski: kenar kararması (limb darkening) ile
R = 1.0; rp = 0.22; b = 0.25           # gezegen yarıçapı / yıldız, etki parametresi
N = 400; xs = np.linspace(-1.2, 1.2, N); X, Y = np.meshgrid(xs, xs)
r2 = X**2 + Y**2; mu = np.sqrt(np.clip(1 - r2, 0, 1))
I = np.where(r2 <= 1, 1 - 0.55 * (1 - mu) - 0.2 * (1 - mu)**2, np.nan)
def aki(xp):
    m = (r2 <= 1) & ((X - xp)**2 + (Y - b)**2 > rp**2)
    return np.nansum(np.where(m, I, 0)) / np.nansum(np.where(r2 <= 1, I, 0))
xp_all = np.linspace(-1.75, 1.75, 70)
F = np.array([aki(x) for x in xp_all]); F0 = 1.0
kareler = []
for k, xp in enumerate(xp_all):
    fig = plt.figure(figsize=(6.4, 5.6), dpi=90)
    a = fig.add_axes([0.08, 0.40, 0.84, 0.56]); a.set_facecolor("#111111"); fig.patch.set_facecolor("white")
    cm = matplotlib.colormaps["afmhot"].copy(); cm.set_bad("#111111")
    a.imshow(I, extent=[-1.2, 1.2, -1.2, 1.2], cmap=cm, vmin=-0.4, vmax=1.15, origin="lower")
    a.add_patch(plt.Circle((xp, b), rp, color="#050505", zorder=3))
    a.set_xlim(-1.9, 1.9); a.set_ylim(-1.2, 1.2); a.set_xticks([]); a.set_yticks([]); a.set_aspect("equal")
    a.text(-1.85, 1.05, "büyütülmüş çizim: teleskop yıldızı tek bir ışık noktası olarak görür", color="#DDDDDD", fontsize=10)
    a.text(xp, b + rp + 0.08, "gezegen", color=("#222222" if abs(xp) < 0.95 else "#DDDDDD"), ha="center", fontsize=9, weight="bold")
    c = fig.add_axes([0.12, 0.08, 0.80, 0.26])
    c.plot(xp_all[:k + 1], (F[:k + 1] - 1) * 100, color="#1A1A1A", lw=2)
    c.plot(xp_all[k], (F[k] - 1) * 100, "o", color="#1A1A1A")
    c.set_xlim(xp_all[0], xp_all[-1]); c.set_ylim((F.min() - 1) * 100 * 1.25, 0.6)
    c.set_xticks([]); c.set_xlabel("zaman →"); c.set_ylabel("parlaklık (%)")
    for s in ("top", "right"): c.spines[s].set_visible(False)
    c.axhline(0, color="#BBBBBB", lw=0.8, zorder=0)
    c.set_title(f"Ölçülen toplam ışık: %{(1 - F[k]) * 100:.1f} azalma  (gerçek gezegenlerde %0,01–1)", fontsize=10, loc="left")
    fig.canvas.draw(); kareler.append(Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3])); plt.close(fig)
kareler += [kareler[-1]] * 12
kareler[0].save(OUT, save_all=True, append_images=kareler[1:], duration=70, loop=0, optimize=True)
print(OUT, len(kareler))
