#!/usr/bin/env python3
"""sentetik_uret.py — Enjekte edilmiş geçişli, TESS benzeri sentetik ışık eğrileri.

Her yıldızın parametreleri yalnızca (tohum, yıldız sırası) ikilisinden üretilir. Bu nedenle
aynı komut her makinede aynı paketi verir ve bir grubun dilimi tüm sınıfın kümesinin
tam bir alt kümesidir.

Senaryolar (gerçek verideki durumları taklit eder):
  gezegen        tek gezegen geçişi (yamuk biçimli), hedef S/N 5..25
  sinyalsiz      yalnızca gürültü + yıldız değişkenliği
  aktif_gezegen  gezegen + güçlü yıldız lekesi dönmesi (detrend'i zorlar)
  ortulen_cift   örten çift yıldız: birincil + ikincil tutulma (yanlış pozitif örneği)
  sistematik     uydu momentum boşaltma anlarında kısa çukurlar (bu senaryodaki yıldızlarda ortak
                 periyot ~3,125 g; yanlış pozitif örneği)

Kadans: 2 dk (SPOC hedefleri), 10 dk ve 30 dk (FFI). Sektör sayısı: 1, 2 veya 3.
Bu karışım yıldızların nokta sayısını 1.000 ile 55.000 arasında değiştirir.

Kullanım:
  python3 sentetik_uret.py --yildiz 96 --tohum 2026 -o test.lcb --gercek test_gercek.csv
  python3 sentetik_uret.py --yildiz 1700 --grup 07 --toplam 17 -o grup07.lcb \
          --gercek grup07_gercek.csv --toi toi_sentetik.csv
"""
import argparse, csv, sys
import numpy as np
import lcb

SEKTOR_GUN = 27.4
DUMP_ARALIK = 3.125          # momentum boşaltma aralığı (gün), sentetik
TIC_TABAN = 10_000_000_000   # gerçek TIC aralığının dışında: sentetik olduğu açık

SENARYOLAR = [("gezegen", 0.45), ("sinyalsiz", 0.27), ("aktif_gezegen", 0.10),
              ("ortulen_cift", 0.10), ("sistematik", 0.08)]


def zaman_ekseni(rng, ns, kad_dk):
    dt = kad_dk / 1440.0
    parca = []
    for k in range(ns):
        b = 2000.0 + k * SEKTOR_GUN
        for a, s in ((b, b + 13.2), (b + 14.2, b + SEKTOR_GUN - 0.4)):   # yörünge arası ve sektör arası boşluk
            parca.append(np.arange(a, s, dt))
    t = np.concatenate(parca)
    tut = rng.random(t.size) > 0.02          # kalite bayrağıyla atılmış noktalar
    return t[tut]


def yamuk(t, P, t0, D, derinlik, giris=0.15):
    """Yamuk biçimli geçiş: D toplam süre (gün), giris = giriş süresi / D."""
    ph = np.mod(t - t0 + 0.5 * P, P) - 0.5 * P
    x = np.abs(ph)
    yarim = 0.5 * D
    tg = giris * D
    m = np.zeros_like(t)
    tam = x <= yarim - tg
    kenar = (x > yarim - tg) & (x < yarim)
    m[tam] = derinlik
    m[kenar] = derinlik * (yarim - x[kenar]) / tg
    return m


def yildiz_uret(tohum, i, kadans=None, sektor=None):
    rng = np.random.default_rng([tohum, i])
    adlar = [s for s, _ in SENARYOLAR]
    senaryo = adlar[rng.choice(len(adlar), p=[p for _, p in SENARYOLAR])]
    kad = float(rng.choice([2.0, 10.0, 30.0], p=[0.6, 0.25, 0.15]))
    ns = int(rng.choice([1, 2, 3], p=[0.75, 0.18, 0.07]))
    kad = kadans or kad
    ns = sektor or ns
    t = zaman_ekseni(rng, ns, kad)
    taban = t[-1] - t[0]

    sig2 = 10 ** rng.uniform(np.log10(300), np.log10(3000)) * 1e-6
    sig = sig2 * np.sqrt(2.0 / kad)
    f = 1.0 + sig * rng.standard_normal(t.size)

    # Yıldız değişkenliği: dönme (leke) sinüsü + yörünge başı saçılan ışık rampası
    aktif = senaryo == "aktif_gezegen"
    Prot = rng.uniform(1.0, 8.0) if aktif else rng.uniform(2.0, 15.0)
    Arot = 10 ** (rng.uniform(-2.7, -2.0) if aktif else rng.uniform(-4.0, -2.5))
    f += Arot * np.sin(2 * np.pi * t / Prot + rng.uniform(0, 2 * np.pi))
    f += 0.3 * Arot * np.sin(4 * np.pi * t / Prot + rng.uniform(0, 2 * np.pi))
    for k in range(ns):
        for a in (2000.0 + k * SEKTOR_GUN, 2000.0 + k * SEKTOR_GUN + 14.2):
            m = t >= a
            f[m] += rng.uniform(0, 2e-3) * np.exp(-(t[m] - a) / rng.uniform(0.3, 1.5))

    # Parlamalar (flare): kısa, pozitif sıçramalar
    for _ in range(rng.poisson(1.5 if aktif else 0.5)):
        tf = rng.uniform(t[0], t[-1])
        m = t >= tf
        f[m] += rng.uniform(5e-3, 3e-2) * np.exp(-(t[m] - tf) / (20 / 1440))

    gercek = dict(senaryo=senaryo, periyot=0.0, t0=0.0, sure_saat=0.0, derinlik_ppm=0.0,
                  snr_hedef=0.0, kadans_dk=kad, sektor_sayisi=ns, n=t.size)

    if senaryo in ("gezegen", "aktif_gezegen"):
        P = 10 ** rng.uniform(np.log10(0.6), np.log10(12.0))
        D = (13.0 / 24) * (P / 365.25) ** (1 / 3) * rng.uniform(0.6, 1.2)
        t0 = t[0] + rng.uniform(0, P)
        n_ic = max(1.0, (D / (kad / 1440)) * (taban / P) * 0.93)
        snr = rng.uniform(5.0, 25.0)
        d = float(np.clip(snr * sig / np.sqrt(n_ic), 2e-4, 3e-2))
        f -= yamuk(t, P, t0, D, d)
        gercek.update(periyot=P, t0=t0, sure_saat=D * 24, derinlik_ppm=d * 1e6, snr_hedef=snr)
    elif senaryo == "ortulen_cift":
        P = 10 ** rng.uniform(np.log10(0.6), np.log10(8.0))
        D = 1.5 * (13.0 / 24) * (P / 365.25) ** (1 / 3) * rng.uniform(0.8, 1.3)
        t0 = t[0] + rng.uniform(0, P)
        d1 = rng.uniform(0.02, 0.2)
        d2 = d1 * rng.uniform(0.0, 0.9)
        f -= yamuk(t, P, t0, D, d1, giris=0.5)
        f -= yamuk(t, P, t0 + 0.5 * P, D, d2, giris=0.5)
        gercek.update(periyot=P, t0=t0, sure_saat=D * 24, derinlik_ppm=d1 * 1e6)
    elif senaryo == "sistematik":
        d = rng.uniform(3e-3, 1e-2)
        for k in range(ns):
            for td in 2000.0 + k * SEKTOR_GUN + 1.0 + DUMP_ARALIK * np.arange(9):
                m = np.abs(t - td) < 1.0 / 24
                f[m] -= d
        gercek.update(periyot=DUMP_ARALIK, t0=2001.0, sure_saat=2.0, derinlik_ppm=d * 1e6)

    f /= np.median(f)
    return t, f.astype(np.float32), gercek


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--yildiz", type=int, default=96, help="kümedeki toplam yıldız sayısı")
    ap.add_argument("--tohum", type=int, default=2026)
    ap.add_argument("--grup", type=int, default=0, help="1..toplam; 0 = tüm küme")
    ap.add_argument("--toplam", type=int, default=1, help="grup sayısı")
    ap.add_argument("-o", "--cikti", required=True, help=".lcb paket dosyası")
    ap.add_argument("--gercek", help="enjekte edilen parametrelerin CSV dosyası")
    ap.add_argument("--kadans", type=float, choices=[2.0, 10.0, 30.0],
                    help="tüm yıldızlar için kadans (dk); verilmezse karışık")
    ap.add_argument("--sektor", type=int, choices=[1, 2, 3],
                    help="tüm yıldızlar için sektör sayısı; verilmezse karışık")
    ap.add_argument("--toi", help="sentetik 'bilinen aday' listesi (ExoFOP sütun adlarıyla)")
    a = ap.parse_args()

    sira = range(a.yildiz) if a.grup == 0 else range(a.grup - 1, a.yildiz, a.toplam)
    yildizlar, kayit = [], []
    for i in sira:
        t, f, g = yildiz_uret(a.tohum, i, a.kadans, a.sektor)
        tic = TIC_TABAN + i
        yildizlar.append((tic, 0, t, f))
        kayit.append(dict(tic=tic, **g))
    lcb.yaz(a.cikti, yildizlar)
    npt = sum(y[2].size for y in yildizlar)
    print(f"{a.cikti}: {len(yildizlar)} yıldız, {npt} nokta, {npt * 12 / 1e6:.1f} MB", file=sys.stderr)

    if a.gercek:
        with open(a.gercek, "w", newline="") as fp:
            w = csv.DictWriter(fp, fieldnames=list(kayit[0].keys()))
            w.writeheader()
            for k in kayit:
                w.writerow({x: (f"{v:.6f}" if isinstance(v, float) else v) for x, v in k.items()})

    if a.toi:
        # Tüm kümedeki gezegenlerin yaklaşık %60'ı "bilinen" sayılır (dilimden bağımsız).
        with open(a.toi, "w", newline="") as fp:
            w = csv.writer(fp)
            w.writerow(["TOI", "TIC ID", "TFOPWG Disposition", "Period (days)",
                        "Epoch (BTJD)", "Duration (hours)", "Depth (ppm)"])
            no = 9001
            for i in range(a.yildiz):
                rng = np.random.default_rng([a.tohum, i, 7])
                t, f, g = yildiz_uret(a.tohum, i, a.kadans, a.sektor)
                if g["senaryo"] in ("gezegen", "aktif_gezegen", "ortulen_cift") and rng.random() < 0.6:
                    disp = "FP" if g["senaryo"] == "ortulen_cift" else "PC"
                    w.writerow([f"{no}.01", TIC_TABAN + i, disp, f"{g['periyot']:.6f}",
                                f"{g['t0']:.5f}", f"{g['sure_saat']:.3f}", f"{g['derinlik_ppm']:.0f}"])
                    no += 1


if __name__ == "__main__":
    main()
