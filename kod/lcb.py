"""lcb.py — Işık eğrisi paketi (.lcb) okuma/yazma.

Biçim (little-endian), bls_seri.c ile aynı:

    char[8]  sihir = b"TESSLCB1"
    uint32   yildiz_sayisi
    uint32   ayrilmis (0)
    her yıldız için:
        int64    tic          TIC kimliği (sentetik veride 10_000_000_000 + sıra)
        int32    sektor       ilk sektör numarası (sentetik veride 0)
        int32    n            nokta sayısı
        float64  t[n]         zaman, BTJD (gün), artan sırada
        float32  f[n]         normalize akı (medyan ~ 1)

CSV biçimi (csv2lcb.py ile pakete çevrilir): başlık satırı `tic,sektor,zaman,aki`,
her satır bir ölçüm; aynı tic'in satırları ardışık olmalıdır.
"""
import struct
import numpy as np

SIHIR = b"TESSLCB1"


def yaz(yol, yildizlar):
    """yildizlar: [(tic, sektor, t: ndarray float64, f: ndarray float32), ...]"""
    with open(yol, "wb") as fp:
        fp.write(SIHIR)
        fp.write(struct.pack("<II", len(yildizlar), 0))
        for tic, sektor, t, f in yildizlar:
            t = np.ascontiguousarray(t, dtype="<f8")
            f = np.ascontiguousarray(f, dtype="<f4")
            assert t.shape == f.shape
            fp.write(struct.pack("<qii", int(tic), int(sektor), t.size))
            fp.write(t.tobytes())
            fp.write(f.tobytes())


def oku(yol):
    """Paketteki tüm yıldızları [(tic, sektor, t, f), ...] olarak döndürür."""
    out = []
    with open(yol, "rb") as fp:
        if fp.read(8) != SIHIR:
            raise ValueError(f"{yol}: TESSLCB1 paketi değil")
        m, _ = struct.unpack("<II", fp.read(8))
        for _ in range(m):
            tic, sektor, n = struct.unpack("<qii", fp.read(16))
            t = np.frombuffer(fp.read(8 * n), dtype="<f8")
            f = np.frombuffer(fp.read(4 * n), dtype="<f4")
            out.append((tic, sektor, t, f))
    return out


if __name__ == "__main__":
    # Alt küme çıkarma (seri referansla örneklem denetimi için):
    #   python3 lcb.py paket.lcb --adim 20 -o ornek.lcb    (her 20. yıldız)
    import argparse
    ap = argparse.ArgumentParser(description="Paket bilgisi ve alt küme çıkarma")
    ap.add_argument("paket")
    ap.add_argument("--adim", type=int, default=0, help="her ADIM. yıldızı al")
    ap.add_argument("-o", "--cikti")
    a = ap.parse_args()
    y = oku(a.paket)
    n = np.array([t.size for _, _, t, _ in y])
    print(f"{a.paket}: {len(y)} yıldız, toplam {n.sum()} nokta, en az {n.min()}, en çok {n.max()}")
    if a.adim and a.cikti:
        yaz(a.cikti, y[::a.adim])
        print(f"{a.cikti}: {len(y[::a.adim])} yıldız")
