#!/usr/bin/env python3
"""inceleme_formu.py — Güçlü ve bilinen TOI ile eşleşmeyen adaylar için gözle inceleme formu.

Her aday için `inceleme/TIC_<tic>.md` (doldurulacak form) ve, matplotlib kuruluysa,
`inceleme/TIC_<tic>.png` (4 panelli tanı şekli) üretir:
  (a) detrend edilmiş ışık eğrisi, bulunan geçiş anları işaretli
  (b) periyotla katlanmış eğri, geçiş çevresi
  (c) tek ve çift numaralı geçişler ayrı ayrı
  (d) faz 0,5 çevresi (ikincil tutulma)

  python3 inceleme_formu.py --katalog katalog.csv --paket teslim/*.lcb [--durum incelenecek] [--en-cok 40]
  python3 inceleme_formu.py --katalog katalog.csv --paket grup07.lcb --tic 10000000002

Gerekenler: numpy, scipy; şekil için matplotlib (yoksa yalnızca form yazılır).
"""
import argparse, csv, glob, os, sys
import numpy as np
from scipy.ndimage import median_filter
import lcb

FORM = """# Aday inceleme formu: TIC {tic}

İnceleyen grup: ____   İnceleyen öğrenciler: ____   Tarih: ____

![tanı şekli](TIC_{tic}.png)

## Otomatik ölçümler

| Alan | Değer |
|---|---|
| Kaynak dosya / sektör | {kaynak} / {sektor} |
| Periyot (g) | {periyot_g} |
| Geçiş ortası t0 (BTJD) | {t0_btjd} |
| Süre (saat, ızgaradan) | {sure_saat} |
| Derinlik (ppm) | {derinlik_ppm} |
| S/N, SDE | {snr}, {sde} |
| Gözlenen geçiş sayısı | {n_gecis} |
| Tek / çift derinlik (ppm) | {derinlik_tek_ppm} / {derinlik_cift_ppm} |
| Faz 0,5 derinliği (ppm) | {ikincil_ppm} |
| Otomatik bayraklar | {bayraklar} |
| TOI eşleşmesi | {eslesme} {toi} |
| Güneş benzeri yıldız için beklenen süre (saat) | {beklenen_sure:.1f} |

## Kontrol listesi (her maddeye E / H / ? yazın, kısa not düşün)

| # | Soru | Yanıt | Not |
|---|---|---|---|
| 1 | (a) panelinde geçişler tek tek görülüyor mu, en az iki ayrı geçiş var mı? | | |
| 2 | Geçiş anları veri boşluğunun, yörünge başı rampasının ya da tek bir aykırı noktanın hemen yanında mı? | | |
| 3 | (b) panelinde biçim düz tabanlı (U) mu, sivri (V) mi? V biçimi örten çift ya da sıyırma geçişi olabilir. | | |
| 4 | (c) panelinde tek ve çift geçişlerin derinliği aynı mı? Farklıysa gerçek periyot iki katı olan bir örten çift olabilir. | | |
| 5 | (d) panelinde faz 0,5'te ikincil tutulma var mı? Varsa örten çift olasılığı yüksektir. | | |
| 6 | Derinlik %3'ten büyük mü? Büyükse cisim gezegen için fazla büyük olabilir. | | |
| 7 | Süre, periyotla tutarlı mı (yukarıdaki beklenen süreyle aynı mertebede mi)? | | |
| 8 | Aynı periyot katalogda başka yıldızlarda da var mı (ortak_periyot bayrağı)? Varsa aletsel sistematik olasılığı yüksektir. | | |
| 9 | Periyot TESS yörüngesine (13,7 g), yarısına ya da 1 güne yakın mı? | | |
| 10 | ExoFOP'taki TIC sayfasında yakında parlak bir komşu yıldız var mı (kirlenme)? | | |

Not: Merkez kayması (centroid) testi hedef piksel dosyası gerektirir ve bu ödevin kapsamı dışındadır.
Bildirim öncesinde öğretim üyesi tarafından yapılır.

## Karar

- [ ] Gezegen adayı (öğretim üyesine bildirim için öner)
- [ ] Örten çift yıldız
- [ ] Aletsel sistematik / yıldız değişkenliği
- [ ] Belirsiz (gerekçe yazın)

Gerekçe (2–3 cümle):
"""


def sayi(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return float("nan")


def detrend(t, f, pencere_gun=0.75):
    dt = np.median(np.diff(t))
    n = max(3, int(round(pencere_gun / dt)) | 1)
    return f / median_filter(f, size=n, mode="nearest") - 1.0


def sekil(yol, t, x, P, t0, D):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return False
    ph = np.mod(t - t0 + 0.5 * P, P) - 0.5 * P
    ep = np.floor((t - t0 + 0.5 * P) / P).astype(int)
    ppm = 1e6 * x
    w = 3 * D
    fig, ax = plt.subplots(2, 2, figsize=(10, 6))
    ax[0, 0].plot(t, ppm, ".", ms=1, color="0.35")
    for tc in t0 + P * np.arange(np.floor((t[0] - t0) / P), np.ceil((t[-1] - t0) / P) + 1):
        ax[0, 0].axvline(tc, color="0.1", lw=0.6, ls=":")
    lo, hi = np.percentile(ppm, [0.2, 99.8])
    ax[0, 0].set(xlabel="BTJD (g)", ylabel="akı (ppm)", title="(a) detrend edilmiş ışık eğrisi",
                 ylim=(lo - 0.2 * (hi - lo), hi + 0.2 * (hi - lo)))
    m = np.abs(ph) < w
    ax[0, 1].plot(24 * ph[m], ppm[m], ".", ms=2, color="0.45")
    ax[0, 1].set(xlabel="geçiş ortasından uzaklık (saat)", ylabel="akı (ppm)", title="(b) katlanmış")
    for par, mk, lb in ((0, "o", "çift"), (1, "s", "tek")):
        mm = m & (ep % 2 == par)
        ax[1, 0].plot(24 * ph[mm], ppm[mm], mk, ms=2, mfc="none" if par else "0.3", mec="0.3", ls="", label=lb)
    ax[1, 0].legend(frameon=False)
    ax[1, 0].set(xlabel="saat", ylabel="akı (ppm)", title="(c) tek / çift geçişler")
    ph2 = np.mod(t - t0, P) - 0.5 * P
    m2 = np.abs(ph2) < w
    ax[1, 1].plot(24 * ph2[m2], ppm[m2], ".", ms=2, color="0.45")
    ax[1, 1].set(xlabel="faz 0,5'ten uzaklık (saat)", ylabel="akı (ppm)", title="(d) ikincil tutulma")
    for a in ax.flat:
        a.grid(color="0.9", lw=0.5)
    fig.tight_layout()
    fig.savefig(yol, dpi=110)
    plt.close(fig)
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--katalog", required=True)
    ap.add_argument("--paket", nargs="+", required=True, help=".lcb dosyaları (glob olabilir)")
    ap.add_argument("--durum", default="incelenecek")
    ap.add_argument("--tic", nargs="*", type=int, help="yalnızca bu TIC'ler (durumdan bağımsız)")
    ap.add_argument("--en-cok", type=int, default=40)
    ap.add_argument("-o", "--dizin", default="inceleme")
    a = ap.parse_args()

    with open(a.katalog, newline="") as fp:
        kat = list(csv.DictReader(fp))
    if a.tic:
        sec = [r for r in kat if int(r["tic"]) in set(a.tic)]
    else:
        sec = [r for r in kat if r.get("durum") == a.durum][:a.en_cok]
    if not sec:
        print("seçilen aday yok", file=sys.stderr)
        return
    istenen = {int(r["tic"]) for r in sec}
    egri = {}
    for d in sorted({d for g in a.paket for d in glob.glob(g)}):
        for tic, sek, t, f in lcb.oku(d):
            if tic in istenen:
                egri[tic] = (t, f.astype(np.float64))
    os.makedirs(a.dizin, exist_ok=True)
    for r in sec:
        tic = int(r["tic"])
        P, t0, D = sayi(r["periyot_g"]), sayi(r["t0_btjd"]), sayi(r["sure_saat"]) / 24
        alan = {k: r.get(k, "") for k in ("kaynak", "sektor", "periyot_g", "t0_btjd", "sure_saat",
                                          "derinlik_ppm", "snr", "sde", "n_gecis", "derinlik_tek_ppm",
                                          "derinlik_cift_ppm", "ikincil_ppm", "bayraklar", "eslesme", "toi")}
        alan["bayraklar"] = alan["bayraklar"] or "yok"
        alan["beklenen_sure"] = 13.0 * (P / 365.25) ** (1 / 3)
        with open(os.path.join(a.dizin, f"TIC_{tic}.md"), "w") as fp:
            fp.write(FORM.format(tic=tic, **alan))
        if tic in egri:
            t, f = egri[tic]
            sekil(os.path.join(a.dizin, f"TIC_{tic}.png"), t, detrend(t, f), P, t0, D)
        else:
            print(f"TIC {tic}: ışık eğrisi paketlerde yok, yalnızca form yazıldı", file=sys.stderr)
    print(f"{a.dizin}/: {len(sec)} form", file=sys.stderr)


if __name__ == "__main__":
    main()
