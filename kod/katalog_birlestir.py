#!/usr/bin/env python3
"""katalog_birlestir.py — Grupların aday dosyalarını sınıf kataloğunda birleştirir,
yanlış pozitif bayraklarını koyar ve bilinen TOI listesiyle çapraz eşleştirir.

  python3 katalog_birlestir.py teslim/adaylar_grup*.csv --toi toi.csv -o katalog.csv

Güçlü aday:  SDE >= --esik (7) ve S/N >= --snr (7) ve gözlenen geçiş sayısı >= 2.

Bayraklar (yalnız güçlü adaylara; ';' ile ayrılır):
  tek_cift       tek ve çift numaralı geçişlerin derinlik farkı > 3 sigma   -> örten çift olasılığı
  ikincil        faz 0,5'te anlamlı tutulma (> 3 sigma)                      -> örten çift olasılığı
  derin          derinlik > %3                                             -> yıldız boyutlu cisim olasılığı
  ortak_periyot  aynı periyot (±%0,1) katalogda en az --ortak yıldızda var   -> aletsel sistematik olasılığı
  yorunge        periyot TESS yörüngesine (13,7 g) ya da yarısına ±%2 yakın -> sistematik olasılığı
Sigma, geçiş derinliğinin belirsizliğinden yaklaşık alınır: sigma_d ~ derinlik / (S/N).

TOI eşleşmesi (aynı TIC için): periyot oranı {1, 1/2, 2, 1/3, 3} içinde ±%1 ise "periyot" ya da
"harmonik"; aynı TIC'de farklı periyot ise "ayni_yildiz" (bilinen sistemde yeni sinyal olabilir).

durum sütunu: bilinen_toi | yanlis_pozitif_adayi | incelenecek | zayif
"""
import argparse, csv, glob, os, sys
from collections import defaultdict


def sayi(x, yok=float("nan")):
    try:
        return float(x)
    except (TypeError, ValueError):
        return yok


def sutun(satir, adaylar):
    for a in adaylar:
        if a in satir:
            return a
    return None


def toi_oku(yol):
    """ExoFOP (TIC ID, Period (days), TOI, TFOPWG Disposition) ya da NASA Exoplanet Archive
    (tid, pl_orbper, toi, tfopwg_disp) sütun adlarını kabul eder."""
    toi = defaultdict(list)
    with open(yol, newline="", encoding="utf-8-sig") as fp:
        satirlar = [s for s in fp if not s.startswith("#")]
    r = list(csv.DictReader(satirlar))
    if not r:
        return toi
    c_tic = sutun(r[0], ["TIC ID", "tid", "TIC"])
    c_per = sutun(r[0], ["Period (days)", "pl_orbper", "Period"])
    c_toi = sutun(r[0], ["TOI", "toi"])
    c_dis = sutun(r[0], ["TFOPWG Disposition", "tfopwg_disp"])
    if c_tic is None or c_per is None:
        sys.exit(f"{yol}: TIC ya da periyot sütunu bulunamadı")
    for s in r:
        try:
            tic = int(float(s[c_tic]))
        except ValueError:
            continue
        toi[tic].append((sayi(s[c_per]), s.get(c_toi, ""), s.get(c_dis, "") if c_dis else ""))
    return toi


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("adaylar", nargs="+", help="grupların adaylar CSV dosyaları (glob olabilir)")
    ap.add_argument("--toi", help="TOI listesi CSV (mast_indir.py toi)")
    ap.add_argument("--esik", type=float, default=7.0)
    ap.add_argument("--snr", type=float, default=7.0)
    ap.add_argument("--ortak", type=int, default=3, help="ortak_periyot için en az yıldız sayısı")
    ap.add_argument("-o", "--cikti", default="katalog.csv")
    a = ap.parse_args()

    dosyalar = sorted({d for g in a.adaylar for d in glob.glob(g)})
    kat = {}
    for d in dosyalar:
        with open(d, newline="") as fp:
            for r in csv.DictReader(fp):
                r["kaynak"] = os.path.basename(d)
                anahtar = (r["tic"], r["sektor"])
                if anahtar not in kat or sayi(r["sde"]) > sayi(kat[anahtar]["sde"]):
                    kat[anahtar] = r
    satirlar = list(kat.values())
    print(f"{len(dosyalar)} dosya, {len(satirlar)} yıldız", file=sys.stderr)

    for r in satirlar:
        r["guclu"] = int(sayi(r["sde"]) >= a.esik and sayi(r["snr"]) >= a.snr and int(r["n_gecis"]) >= 2)

    # ortak periyot: güçlü adayların periyotları sıralanır, ±%0,1 penceresindeki yıldızlar sayılır
    guclu = sorted((sayi(r["periyot_g"]), i) for i, r in enumerate(satirlar) if r["guclu"])
    ortak = set()
    lo = 0
    for hi in range(len(guclu)):
        while guclu[hi][0] > guclu[lo][0] * 1.002:
            lo += 1
        if hi - lo + 1 >= a.ortak:
            ortak.update(i for _, i in guclu[lo:hi + 1])

    toi = toi_oku(a.toi) if a.toi else {}
    for i, r in enumerate(satirlar):
        bay = []
        d, snr = sayi(r["derinlik_ppm"]), max(sayi(r["snr"]), 1e-9)
        sig = d / snr
        P = sayi(r["periyot_g"])
        if r["guclu"]:
            if abs(sayi(r["derinlik_tek_ppm"]) - sayi(r["derinlik_cift_ppm"])) > 3 * 2 * sig:
                bay.append("tek_cift")
            if sayi(r["ikincil_ppm"]) > 3 * sig:
                bay.append("ikincil")
            if d > 30000:
                bay.append("derin")
            if i in ortak:
                bay.append("ortak_periyot")
            if any(abs(P / q - 1) < 0.02 for q in (13.7, 6.85)):
                bay.append("yorunge")
        r["bayraklar"] = ";".join(bay)

        r["toi"], r["toi_durum"], r["eslesme"] = "", "", "yok"
        for Pt, no, dis in toi.get(int(r["tic"]), []):
            r["toi"], r["toi_durum"], r["eslesme"] = no, dis, "ayni_yildiz"
            for k, ad in ((1, "periyot"), (0.5, "harmonik"), (2, "harmonik"), (1 / 3, "harmonik"), (3, "harmonik")):
                if Pt == Pt and Pt > 0 and abs(P / (Pt * k) - 1) < 0.01:
                    r["eslesme"] = ad
                    break
            if r["eslesme"] != "ayni_yildiz":
                break

        if r["eslesme"] in ("periyot", "harmonik"):
            r["durum"] = "bilinen_toi"
        elif not r["guclu"]:
            r["durum"] = "zayif"
        elif bay:
            r["durum"] = "yanlis_pozitif_adayi"
        else:
            r["durum"] = "incelenecek"

    satirlar.sort(key=lambda r: (-r["guclu"], -sayi(r["sde"])))
    alanlar = list(satirlar[0].keys())
    with open(a.cikti, "w", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=alanlar)
        w.writeheader()
        w.writerows(satirlar)

    # Gerçek veride doğrulama: periyodu arama aralığında (0,5-13 g) olan TOI'lerin kaçı geri bulundu?
    if toi:
        aralikta = [r for r in satirlar for Pt, _, _ in toi.get(int(r["tic"]), [])[:1] if 0.5 <= Pt <= 13]
        bulunan = sum(r["eslesme"] in ("periyot", "harmonik") for r in aralikta)
        print(f"TOI geri bulma: {bulunan}/{len(aralikta)} (katalogdaki, periyodu 0,5-13 g olan TOI yıldızları)",
              file=sys.stderr)
    say = defaultdict(int)
    for r in satirlar:
        say[r["durum"]] += 1
    print(f"{a.cikti}: " + ", ".join(f"{k}={v}" for k, v in sorted(say.items())), file=sys.stderr)


if __name__ == "__main__":
    main()
