#!/usr/bin/env python3
"""csv2lcb.py — CSV ışık eğrilerini .lcb paketine çevirir (ve tersini yapar).

CSV biçimi: başlık `tic,sektor,zaman,aki`; aynı tic'in satırları ardışık, zaman artan sırada.

  python3 csv2lcb.py girdi.csv cikti.lcb          CSV -> paket
  python3 csv2lcb.py --ters paket.lcb cikti.csv   paket -> CSV (inceleme için)
"""
import argparse, csv
import numpy as np
import lcb


def csv_oku(yol):
    yildizlar, cur, t, f = [], None, [], []
    with open(yol, newline="") as fp:
        for r in csv.DictReader(fp):
            anahtar = (int(r["tic"]), int(r["sektor"]))
            if anahtar != cur and cur is not None:
                yildizlar.append((*cur, np.array(t), np.array(f, dtype=np.float32)))
                t, f = [], []
            cur = anahtar
            t.append(float(r["zaman"]))
            f.append(float(r["aki"]))
    if cur is not None:
        yildizlar.append((*cur, np.array(t), np.array(f, dtype=np.float32)))
    for tic, _, tt, _ in yildizlar:
        if np.any(np.diff(tt) <= 0):
            raise ValueError(f"TIC {tic}: zaman artan sırada değil")
    return yildizlar


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("girdi")
    ap.add_argument("cikti")
    ap.add_argument("--ters", action="store_true", help="paketten CSV üret")
    a = ap.parse_args()
    if a.ters:
        with open(a.cikti, "w", newline="") as fp:
            w = csv.writer(fp)
            w.writerow(["tic", "sektor", "zaman", "aki"])
            for tic, sek, t, f in lcb.oku(a.girdi):
                for ti, fi in zip(t, f):
                    w.writerow([tic, sek, f"{ti:.6f}", f"{fi:.7f}"])
    else:
        y = csv_oku(a.girdi)
        lcb.yaz(a.cikti, y)
        print(f"{a.cikti}: {len(y)} yıldız")


if __name__ == "__main__":
    main()
