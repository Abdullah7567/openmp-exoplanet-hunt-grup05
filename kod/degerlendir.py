#!/usr/bin/env python3
"""degerlendir.py — Otomatik değerlendirme.

Üç iş yapar; her biri ayrı seçenekle çağrılır, birlikte de verilebilir:

  1. Doğruluk (seri referansla karşılaştırma):
       python3 degerlendir.py --aday adaylar.csv --ref adaylar_seri.csv
     Referanstaki her yıldız için: periyot göreli farkı < 1e-6 ya da (yakın eşitlik) SR göreli
     farkı < 1e-6, ve |SDE farkı| < 1e-3. Tüm yıldızlar uyumluysa dogru=1. Referans bir alt küme
     olabilir (lcb.py --adim ile örneklenmiş paket): adaydaki fazla yıldızlar denetlenmez.

  2. Geri bulma (enjekte edilen geçişler):
       python3 degerlendir.py --aday adaylar.csv --gercek test_gercek.csv
     Gezegen enjekte edilen yıldızlarda SDE >= esik ve |P/P_gercek - 1| < 0,005 ise "bulundu";
     P/P_gercek ∈ {1/3, 1/2, 2, 3} ise "harmonik". Sinyalsiz yıldızlarda SDE >= esik "yanlış alarm".

  3. Hızlanma (bench.h çıktısından):
       python3 degerlendir.py --olcum sonuc/olcumler.csv
     Her girdi ve yöntem için medyan süre, S = T_seri / T_p, E = S / p ve Karp–Flatt e.

Son satır makinece okunur özet verir: "OZET dogru=1 geri_bulma=0.812 yanlis_alarm=0.040 ..."
"""
import argparse, csv, math, sys
from collections import defaultdict


def oku(yol):
    with open(yol, newline="") as fp:
        return list(csv.DictReader(fp))


def dogruluk(aday, ref):
    a = {r["tic"]: r for r in oku(aday)}
    b = oku(ref)
    hata = 0
    for r in b:
        x = a.get(r["tic"])
        if x is None:
            print(f"  eksik: TIC {r['tic']}")
            hata += 1
            continue
        P, Pr = float(x["periyot_g"]), float(r["periyot_g"])
        sr, srr = float(x["sr"]), float(r["sr"])
        ok = (abs(P - Pr) / Pr < 1e-6 or abs(sr - srr) / srr < 1e-6) and \
             abs(float(x["sde"]) - float(r["sde"])) < 1e-3
        if not ok:
            if hata < 10:
                print(f"  uyumsuz: TIC {r['tic']}  ref P={Pr:.6f} SDE={float(r['sde']):.3f}  "
                      f"aday P={P:.6f} SDE={float(x['sde']):.3f}")
            hata += 1
    print(f"Doğruluk: {len(b) - hata}/{len(b)} yıldız referansla uyumlu"
          + (f" (adayda {len(a)} yıldız; yalnız referanstakiler denetlendi)" if len(a) != len(b) else ""))
    return int(hata == 0)


def oran(P, Pg):
    for k, ad in ((1.0, "esas"), (0.5, "harmonik"), (2.0, "harmonik"), (1 / 3, "harmonik"), (3.0, "harmonik")):
        if abs(P / (Pg * k) - 1) < 0.005:
            return ad
    return None


def geri_bulma(aday, gercek, esik):
    a = {r["tic"]: r for r in oku(aday)}
    g = oku(gercek)
    kutular = [(5, 10), (10, 15), (15, 25.01)]
    say = defaultdict(lambda: [0, 0, 0])      # (bulundu, harmonik, toplam)
    yanlis, sinyalsiz = 0, 0
    eb_say, eb_bayrak = 0, 0
    sis_say, sis_bulunan = 0, 0
    for r in g:
        x = a.get(r["tic"])
        if x is None:
            continue
        sde, P = float(x["sde"]), float(x["periyot_g"])
        sen = r["senaryo"]
        if sen in ("gezegen", "aktif_gezegen"):
            snr = float(r["snr_hedef"])
            kut = next(k for k in kutular if k[0] <= snr < k[1])
            for anahtar in ((sen, kut), ("hepsi", kut), (sen, None), ("hepsi", None)):
                say[anahtar][2] += 1
                if sde >= esik:
                    o = oran(P, float(r["periyot"]))
                    if o == "esas":
                        say[anahtar][0] += 1
                    elif o == "harmonik":
                        say[anahtar][1] += 1
        elif sen == "sinyalsiz":
            sinyalsiz += 1
            yanlis += sde >= esik
        elif sen == "ortulen_cift":
            eb_say += 1
            d = float(x["derinlik_ppm"])
            snr = max(float(x["snr"]), 1e-9)
            sig = d / snr
            fark = abs(float(x["derinlik_tek_ppm"]) - float(x["derinlik_cift_ppm"]))
            eb_bayrak += (fark > 6 * sig) or (float(x["ikincil_ppm"]) > 3 * sig) or d > 30000
        elif sen == "sistematik":
            sis_say += 1
            sis_bulunan += sde >= esik and oran(P, float(r["periyot"])) is not None

    print(f"Geri bulma (SDE >= {esik}, |P/P_g - 1| < 0,005):")
    print(f"  {'senaryo':<14} {'S/N':<8} {'bulundu':>8} {'harmonik':>9} {'toplam':>7} {'oran':>6}")
    for sen in ("gezegen", "aktif_gezegen", "hepsi"):
        for kut in kutular + [None]:
            b, h, t = say[(sen, kut)]
            if t:
                ks = "tümü" if kut is None else f"{kut[0]:g}-{min(kut[1], 25):g}"
                print(f"  {sen:<14} {ks:<8} {b:>8} {h:>9} {t:>7} {b / t:>6.2f}")
    b, h, t = say[("hepsi", None)]
    gb = b / t if t else float("nan")
    ya = yanlis / sinyalsiz if sinyalsiz else float("nan")
    print(f"  Yanlış alarm (sinyalsiz yıldızda SDE >= {esik}): {yanlis}/{sinyalsiz}")
    if eb_say:
        print(f"  Örten çift: {eb_bayrak}/{eb_say} tanesi tek/çift, ikincil ya da derinlik ölçütüyle işaretlendi")
    if sis_say:
        print(f"  Sistematik: {sis_bulunan}/{sis_say} tanesinde momentum boşaltma periyodu (veya harmoniği) bulundu")
    return gb, ya


def olcum(yol):
    sat = [r for r in oku(yol) if r.get("dogru", "1") == "1"]
    grup = defaultdict(list)
    for r in sat:
        grup[(r["girdi"], r["yontem"], int(r["p"]))].append(float(r["sure_s"]))
    med = {k: sorted(v)[len(v) // 2] for k, v in grup.items()}
    girdiler = sorted({k[0] for k in med})
    for gd in girdiler:
        tser = [v for k, v in med.items() if k[0] == gd and k[1] == "seri"]
        print(f"\nGirdi {gd}" + (f"  T_seri = {tser[0]:.3f} s" if tser else "  (seri ölçüm yok)"))
        print(f"  {'yöntem':<22} {'p':>3} {'süre (s)':>9} {'S':>6} {'E':>6} {'e (K-F)':>8}")
        for (g2, y, p), t in sorted(med.items()):
            if g2 != gd:
                continue
            if tser:
                S = tser[0] / t
                E = S / p
                kf = (1 / S - 1 / p) / (1 - 1 / p) if p > 1 else float("nan")
                print(f"  {y:<22} {p:>3} {t:>9.3f} {S:>6.2f} {E:>6.2f} {kf:>8.3f}")
            else:
                print(f"  {y:<22} {p:>3} {t:>9.3f}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--aday", help="bls çıktısı (adaylar.csv)")
    ap.add_argument("--ref", help="seri referans çıktısı")
    ap.add_argument("--gercek", help="sentetik_uret.py --gercek çıktısı")
    ap.add_argument("--esik", type=float, default=7.0, help="SDE eşiği (7)")
    ap.add_argument("--olcum", help="bench.h CSV dosyası")
    a = ap.parse_args()
    ozet = []
    if a.aday and a.ref:
        ozet.append(f"dogru={dogruluk(a.aday, a.ref)}")
    if a.aday and a.gercek:
        gb, ya = geri_bulma(a.aday, a.gercek, a.esik)
        ozet += [f"geri_bulma={gb:.3f}", f"yanlis_alarm={ya:.3f}"]
    if a.olcum:
        olcum(a.olcum)
    if not ozet and not a.olcum:
        ap.print_help()
        sys.exit(1)
    if ozet:
        print("OZET " + " ".join(ozet))


if __name__ == "__main__":
    main()
