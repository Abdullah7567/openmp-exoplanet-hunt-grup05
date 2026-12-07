#!/usr/bin/env python3
"""mast_indir.py — Gerçek TESS verisi hattı: hedef listesi, grup dilimi, indirme, TOI listesi.

Kaynak: MAST'ın her sektör için yayımladığı toplu indirme listesi
(archive.stsci.edu/tess/bulk_downloads) ve SPOC 2 dakikalık ışık eğrisi FITS dosyaları.
Üyelik ya da API anahtarı gerekmez. Aralık 2026'da sektör 61 ile uçtan uca denendi.

Gerekenler:  pip install astropy numpy

Alt komutlar:

  1) Sektördeki 2 dakikalık SPOC hedeflerinin listesi (TIC + dosya adı; öğretim üyesi bir kez):
       python3 mast_indir.py liste --sektor 61 -o tic_s61.txt

  2) Grubun dilimi (deterministik: TIC'ler sayısal sıralanır, sıra % toplam == grup - 1):
       python3 mast_indir.py dilim --liste tic_s61.txt --grup 7 --toplam 17 -o grup07_tic.txt

  3) Dilimdeki ışık eğrilerini indirip .lcb paketine yazma (--sinir N: ilk N yıldız):
       python3 mast_indir.py indir --liste grup07_tic.txt --sektor 61 -o grup07_s61.lcb

  4) Bilinen TOI listesi (ExoFOP; çapraz eşleştirme için):
       python3 mast_indir.py toi -o toi.csv

Notlar:
  * PDCSAP_FLUX (sistematikleri düzeltilmiş akı), QUALITY == 0 noktaları, medyana bölünmüş akı.
    Zaman sütunu BTJD = BJD - 2457000 gündür.
  * Bir FITS dosyası yaklaşık 1,9 MB'tır; sektör 61'de 12.211 hedef, toplam yaklaşık 23 GB.
    .lcb paketi yalnız zaman ve akıyı tuttuğu için yaklaşık 10 kat küçüktür.
  * FITS dosyaları --onbellek dizininde tutulur; yarıda kalan indirme yeniden başlatıldığında
    var olan dosyalar tekrar indirilmez.
  * İndirme tek süreçle ve istekler arasında beklemeyle yapılır. MAST'a paralel yüklenmeyin.
"""
import argparse, os, re, sys, time, urllib.request
import numpy as np


TOPLU = "https://archive.stsci.edu/missions/tess/download_scripts/sector/tesscurl_sector_{s}_lc.sh"
DOSYA = "https://mast.stsci.edu/api/v0.1/Download/file/?uri=mast:TESS/product/{ad}"


def toplu_liste(sektor):
    """MAST'ın sektör başına yayımladığı toplu indirme betiğinden {TIC: dosya adı} sözlüğü."""
    with urllib.request.urlopen(TOPLU.format(s=sektor), timeout=120) as r:
        metin = r.read().decode()
    dosyalar = {}
    for m in re.finditer(r"(tess\d{13}-s\d{4}-(\d{16})-\d{4}-s_lc\.fits)", metin):
        dosyalar[int(m.group(2))] = m.group(1)
    return dosyalar


def liste(a):
    dosyalar = toplu_liste(a.sektor)
    with open(a.cikti, "w") as fp:
        for t in sorted(dosyalar):
            fp.write(f"{t}\t{dosyalar[t]}\n")
    print(f"{a.cikti}: sektör {a.sektor}, SPOC 2 dk, {len(dosyalar)} TIC", file=sys.stderr)


def tic_oku(yol):
    with open(yol) as fp:
        return [int(s.split()[0]) for s in (x.strip() for x in fp) if s and not s.startswith("#")]


def dilim(a):
    satirlar = {}
    with open(a.liste) as fp:
        for x in fp:
            if x.strip() and not x.startswith("#"):
                satirlar[int(x.split()[0])] = x.rstrip("\n")
    tic = sorted(satirlar)
    if not 1 <= a.grup <= a.toplam:
        sys.exit("grup 1..toplam aralığında olmalı")
    secilen = tic[a.grup - 1::a.toplam]
    with open(a.cikti, "w") as fp:
        fp.write(f"# grup {a.grup:02d} / {a.toplam}, kaynak liste {a.liste}, {len(secilen)} TIC\n")
        for t in secilen:
            fp.write(satirlar[t] + "\n")
    print(f"{a.cikti}: {len(secilen)} / {len(tic)} TIC", file=sys.stderr)


def fits_oku(yol):
    """SPOC ışık eğrisi: PDCSAP akısı, QUALITY == 0, medyana bölünmüş. Zaman BTJD (gün)."""
    from astropy.io import fits
    with fits.open(yol, memmap=False) as h:
        d = h[1].data
        zt = np.asarray(d["TIME"], dtype=np.float64)
        fl = np.asarray(d["PDCSAP_FLUX"], dtype=np.float64)
        q = np.asarray(d["QUALITY"])
    iyi = np.isfinite(zt) & np.isfinite(fl) & (q == 0)
    zt, fl = zt[iyi], fl[iyi]
    if zt.size:
        fl = fl / np.median(fl)
    sira = np.argsort(zt, kind="stable")
    return zt[sira], fl[sira].astype(np.float32)


def indir(a):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import lcb
    satirlar = []
    with open(a.liste) as fp:
        for x in fp:
            p = x.split()
            if p and not p[0].startswith("#"):
                satirlar.append((int(p[0]), p[1] if len(p) > 1 else None))
    if any(ad is None for _, ad in satirlar):        # yalnız TIC verilmişse dosya adlarını bul
        dosyalar = toplu_liste(a.sektor)
        satirlar = [(t, ad or dosyalar.get(t)) for t, ad in satirlar]
    if a.sinir:
        satirlar = satirlar[:a.sinir]
    os.makedirs(a.onbellek, exist_ok=True)
    yildizlar, atlanan = [], []
    for i, (t, ad) in enumerate(satirlar):
        try:
            if ad is None:
                atlanan.append((t, "sektörde 2 dk ışık eğrisi yok")); continue
            yol = os.path.join(a.onbellek, ad)
            if not os.path.exists(yol):                  # yarıda kalan indirme kaldığı yerden sürer
                with urllib.request.urlopen(DOSYA.format(ad=ad), timeout=120) as r, \
                        open(yol + ".part", "wb") as fp:
                    fp.write(r.read())
                os.replace(yol + ".part", yol)
                time.sleep(a.bekle)
            zt, fl = fits_oku(yol)
            if zt.size < 500:
                atlanan.append((t, f"az nokta ({zt.size})")); continue
            yildizlar.append((t, a.sektor, zt, fl))
        except Exception as e:                       # ağ hatası, bozuk dosya vb.
            atlanan.append((t, f"hata: {e}"))
        if (i + 1) % 50 == 0:
            print(f"  {i + 1}/{len(satirlar)} yıldız işlendi", file=sys.stderr)
    lcb.yaz(a.cikti, yildizlar)
    print(f"{a.cikti}: {len(yildizlar)} yıldız yazıldı, {len(atlanan)} atlandı", file=sys.stderr)
    if atlanan:
        with open(a.cikti + ".atlanan.txt", "w") as fp:
            for t, neden in atlanan:
                fp.write(f"{t}\t{neden}\n")


def toi(a):
    url = "https://exofop.ipac.caltech.edu/tess/download_toi.php?sort=toi&output=csv"
    with urllib.request.urlopen(url, timeout=120) as r, open(a.cikti, "wb") as fp:
        fp.write(r.read())
    print(f"{a.cikti}: ExoFOP TOI listesi indirildi ({url})", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    alt = ap.add_subparsers(dest="komut", required=True)

    p = alt.add_parser("liste", help="sektördeki hedeflerin TIC listesi")
    p.add_argument("--sektor", type=int, required=True)
    p.add_argument("-o", "--cikti", required=True)
    p.set_defaults(f=liste)

    p = alt.add_parser("dilim", help="grubun TIC dilimi")
    p.add_argument("--liste", required=True)
    p.add_argument("--grup", type=int, required=True)
    p.add_argument("--toplam", type=int, required=True)
    p.add_argument("-o", "--cikti", required=True)
    p.set_defaults(f=dilim)

    p = alt.add_parser("indir", help="ışık eğrilerini indir, .lcb paketine yaz")
    p.add_argument("--liste", required=True)
    p.add_argument("--sektor", type=int, required=True)
    p.add_argument("--onbellek", default="mast_onbellek")
    p.add_argument("--sinir", type=int, default=0, help="yalnızca ilk N yıldız (deneme için)")
    p.add_argument("--bekle", type=float, default=0.2, help="istekler arası bekleme (s)")
    p.add_argument("-o", "--cikti", required=True)
    p.set_defaults(f=indir)

    p = alt.add_parser("toi", help="ExoFOP TOI listesini indir")
    p.add_argument("-o", "--cikti", default="toi.csv")
    p.set_defaults(f=toi)

    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
