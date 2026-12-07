# Deney Sonu Ödevi Veri Setleri: TESS Sektör 61 (Ötegezegen Avı)

Bu belge, ödevin Drive klasöründe yer alan ve "Ötegezegen avı" ödevi için hazırlanmış, türetilmiş (süzülmüş) veriyi tanımlamaktadır. Drive bağlantısı: README, "Gerçek TESS verisi" bölümü.

## İçerik

| Dosya | Açıklama |
|---|---|
| `grup01.lcb` … `grup17.lcb` | Grup dilimleri (bkz. aşağıdaki tablo). Her yıldız için zaman (BTJD, gün) ve medyana bölünmüş PDCSAP akısı. Biçim: depodaki `kod/lcb.py` |
| `grupNN_tic.txt` | Grubun dilimindeki TIC numaraları ve kaynak FITS dosya adları |
| `tic_s61.txt` | Sektör 61'in tüm 2 dakikalık SPOC hedefleri (12.211 TIC) |
| `toi.csv` | ExoFOP-TESS TOI listesinin kopyası (indirme: 2026-12-07) |

Dilim kuralı: TIC numaraları sayısal olarak sıralanır; grup `g`, `sıra mod 17 = g − 1` olan yıldızları alır.

## Hangi dosya hangi gruba ait?

Grup numarası öğretim üyesi tarafından duyurulur. Her grup tarafından **yalnızca kendi numarasını taşıyan iki dosya** indirilir; klasörün tamamının indirilmesi gerekmemektedir. Örneğin 7 numaralı grup `grup07.lcb` ve `grup07_tic.txt` dosyalarını kullanır.

| Grup | Işık eğrisi paketi | Yıldız listesi | Yıldız sayısı | Boyut | İlk … son TIC |
|---|---|---|---|---|---|
| 01 | `grup01.lcb` | `grup01_tic.txt` | 719 | 135 MB | 686654 … 842130848 |
| 02 | `grup02.lcb` | `grup02_tic.txt` | 719 | 134 MB | 687783 … 842133310 |
| 03 | `grup03.lcb` | `grup03_tic.txt` | 719 | 134 MB | 757030 … 842135998 |
| 04 | `grup04.lcb` | `grup04_tic.txt` | 719 | 135 MB | 758285 … 842206257 |
| 05 | `grup05.lcb` | `grup05_tic.txt` | 719 | 135 MB | 816569 … 842207598 |
| 06 | `grup06.lcb` | `grup06_tic.txt` | 718 | 134 MB | 816793 … 837228943 |
| 07 | `grup07.lcb` | `grup07_tic.txt` | 718 | 134 MB | 816939 … 840000657 |
| 08 | `grup08.lcb` | `grup08_tic.txt` | 718 | 134 MB | 817766 … 840001081 |
| 09 | `grup09.lcb` | `grup09_tic.txt` | 718 | 134 MB | 817776 … 840001461 |
| 10 | `grup10.lcb` | `grup10_tic.txt` | 718 | 134 MB | 817797 … 840002304 |
| 11 | `grup11.lcb` | `grup11_tic.txt` | 718 | 134 MB | 817823 … 840003112 |
| 12 | `grup12.lcb` | `grup12_tic.txt` | 718 | 134 MB | 820148 … 840003480 |
| 13 | `grup13.lcb` | `grup13_tic.txt` | 718 | 134 MB | 821535 … 840007143 |
| 14 | `grup14.lcb` | `grup14_tic.txt` | 718 | 134 MB | 821536 … 842117461 |
| 15 | `grup15.lcb` | `grup15_tic.txt` | 718 | 134 MB | 821838 … 842119483 |
| 16 | `grup16.lcb` | `grup16_tic.txt` | 718 | 134 MB | 823128 … 842120088 |
| 17 | `grup17.lcb` | `grup17_tic.txt` | 718 | 134 MB | 827160 … 842122137 |

Gruplar birbirinden bağımsızdır: aynı yıldız iki grupta yer almaz ve 17 paketin birleşimi sektör 61'in tüm 2 dakikalık hedeflerini (12.211 yıldız) kapsar. `tic_s61.txt` ve `toi.csv` tüm gruplar için ortaktır; `toi.csv` aday karşılaştırması (katalog birleştirme) aşamasında kullanılır.

Paketin doğru indirildiği şöyle denetlenir (depodaki `kod/` klasöründen):

```
python3 -c "import lcb; y = lcb.oku('grup07.lcb'); print(len(y), 'yıldız')"
./bls_seri -i grup07.lcb -o adaylar_grup07.csv
```

## Kaynak ve işleme

- **Kaynak:** NASA TESS görevi, sektör 61 (Ocak–Şubat 2023), SPOC 2 dakikalık ışık eğrileri (`*_lc.fits`), Mikulski Archive for Space Telescopes (MAST).
- **İşleme:** `PDCSAP_FLUX` sütunu; `QUALITY == 0` olan ve sonlu değerli noktalar; akı medyana bölünmüştür; 500'den az noktası kalan yıldızlar atlanmıştır. Başka bir düzeltme yapılmamıştır.
- **Yeniden üretim:** depodaki `kolektif/otegezegen_avi/kod/mast_indir.py` (`liste`, `dilim`, `indir`, `toi` alt komutları).
- Özgün veri MAST'ta herkese açıktır; bu klasördeki dosyalar yalnızca eğitim amaçlı kolaylık kopyasıdır.

## Atıf ve teşekkür

Bu veri kullanılarak hazırlanan rapor, sunum ve yayınlarda aşağıdaki atıflar yapılmalıdır:

- *This work includes data collected by the TESS mission. Funding for the TESS mission is provided by NASA's Science Mission Directorate.*
- TESS SPOC 2 dakikalık ışık eğrileri, MAST: doi:10.17909/t9-nmc8-f686
- G. R. Ricker vd., "Transiting Exoplanet Survey Satellite (TESS)," *JATIS*, 1(1), 014003, 2015.
- J. M. Jenkins vd., "The TESS science processing operations center," *Proc. SPIE* 9913, 2016.
- *This research has made use of the Exoplanet Follow-up Observation Program (ExoFOP; doi:10.26134/ExoFOP5) website, which is operated by the California Institute of Technology, under contract with the National Aeronautics and Space Administration under the Exoplanet Exploration Program.*

> Not: MAST, TESS teşekkür ve atıf metinlerini Temmuz 2026'da güncellemiştir. Yayın öncesinde güncel metin https://archive.stsci.edu/publishing/data-attributions adresinden kontrol edilmelidir.
