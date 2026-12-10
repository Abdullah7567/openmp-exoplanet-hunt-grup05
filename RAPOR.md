# Ötegezegen Avı: Grup NN Raporu

> Bu dosya bir şablondur. Köşeli parantez içindeki açıklamalar silinip yerine grubun metni yazılmalıdır. Tablolar dışındaki metin toplamda en çok 1500 kelime olmalıdır. Şekiller `sekil/` klasörüne konmalı ve rapora `![Şekil 1](sekil/...)` biçiminde eklenmelidir.

| Alan | Değer |
|---|---|
| Grup | NN |
| Sözcü öğrenci no | 23\*\*\*490 biçiminde |
| Depo | https://github.com/kullanici/openmp-exoplanet-hunt-grupNN |
| Gerçek veri | Sektör 61, `grupNN.lcb` |

## 1. Özet

[3–5 cümle: seçilen son strateji, G2'de p = P_fiz için elde edilen hızlanma, D kümesindeki geri bulma oranı ve dilimde bulunan güçlü aday sayısı.]

## 2. Paralelleştirme stratejisi

[Z1–Z4 adımlarının nasıl gerçeklendiği anlatılmalıdır. Z4 kararı ölçümle gerekçelendirilmelidir: hangi strateji neden seçilmiştir, diğerleri hangi girdide neden geride kalmıştır. Yapılan ileri adımlar (İ1–İ5) belirtilmelidir.]

**Z3.** Düzeltilmiş spektrumun toplamı ve kareleri toplamı `reduction(+:top, top2)` ile hesaplandı. En büyük değer ve indeksi `declare reduction` ile birlikte seçildi. Değerler eşitse küçük `k` kazanır. `k_en`, paralel döngü tamamlandıktan sonra belirlenir.

**Z4 (Habib).** `task` stratejisi tek bir `parallel` takımı içinde yıldız başına görev oluşturur. Her yıldızın periyotları, `taskloop grainsize(1)` ile dağıtılan en çok 128 periyotluk bloklara ayrılır. Böylece G1'de farklı yıldızlar, G3'te tek yıldızın blokları, G2'de ise kısa yıldızlarla uzun yıldızın blokları aynı takım tarafından işlenebilir. Bu, yük dengeleme gerekçesidir; hız üstünlüğü henüz resmi ölçümle doğrulanmamıştır.

Her periyot bloğu kendi `S` ve `C` tamponlarını ayırıp serbest bırakır. Son kazanan periyodun hesabındaki özgün `tb` korunmuştur. Spektrum medyanı, düzeltmesi ve Z3 indirgemeleri de aynı takımda `taskloop` kullanır; medyan tamponu göreve özeldir. Her `taskloop`un örtük `taskgroup` beklemesi, sonraki aşamadan veya bellek serbest bırakılmasından önce sonuçları tamamlar. Z3'ün `declare reduction` tanımı ve eşitlikte küçük indeks kuralı korunmuştur.

`omp_set_dynamic(0)` ve `omp_set_max_active_levels(1)` ile iç içe etkin takımlar oluşturulmaz; dış ve iç thread sayıları çarpılmaz. `OMP_NUM_THREADS=p`, tek takımın thread bütçesidir. Dış karşılaştırma yöntemlerinde iç bölgeler bir thread ile, `ic` yönteminde yıldızlar sırayla çalışır.

**Seçim arayüzü.** Tek derleme bütün yöntemleri içerir. Varsayılan `--strateji task`tır. Yöntem adı çalışırken seçilen stratejiden üretilir; Makefile'daki eski `dis_runtime` etiketi kaldırılmıştır. Dış schedule kod tarafından ayarlandığı için `OMP_SCHEDULE` etiketi değiştirmeden başka bir schedule çalıştıramaz.

| Seçenek | Çalışan yöntem / CSV etiketi |
|---|---|
| `--strateji dis_static` | Yalnız dış `static` / `dis_static` |
| `--strateji dis_dynamic` | Yalnız dış `dynamic,1` / `dis_dynamic` |
| `--strateji dis_guided` | Yalnız dış `guided,1` / `dis_guided` |
| `--strateji ic --chunk 16` | Yalnız iç `dynamic,16` / `ic_dynamic16` |
| `--strateji task --blok 128` | Yıldız görevleri + periyot blokları / `z4_task_b128` |

`--chunk` yalnız `ic`, `--blok` yalnız `task` içindir; pozitif tamsayı olmalıdır. 16 ve 128 başlangıç değerleridir. Chunk ve blok boyunun nihai seçimi sunucu ölçümleriyle gerekçelendirilecektir. `--olc`, doğrulanmamış ölçüm kaydetmemek için `--ref` gerektirir.

**Kullanım ve sunucuya devir.** Aşağıdaki Bash komutları `kod/` içinde kullanılır. Resmi ölçüm döngüsü yalnız hocanın verdiği iş kuyruğunun işi içinde çalıştırılmalıdır; sunucu adresi veya kuyruk komutu varsayılmamıştır. `P_LIST`, sunucunun fiziksel ve mantıksal çekirdek sayılarını da içerecek şekilde düzenlenmelidir. GCC ölçümlerinden sonra `make -B CC=clang bls_seri bls_paralel` ile aynı döngü Clang için tekrarlanmalıdır.

```bash
make CC=gcc bls_seri bls_paralel ref
OMP_NUM_THREADS=4 ./bls_paralel -i G2-karisik.lcb -o /tmp/z4_adaylar.csv \
    --strateji task --blok 128 --ref G2-karisik_seri.csv

# Yalnız sunucudaki kuyruk işi içinde:
mkdir -p ../sonuc
export OMP_PLACES=cores OMP_PROC_BIND=close
export BENCH_CSV=../sonuc/olcumler.csv
P_LIST="1 2 4 8 16"  # Sunucunun P_fiz / P_mant değerlerine göre düzenle.
for g in G1-ffi G2-karisik G3-uzun; do
    OMP_NUM_THREADS=1 ./bls_seri -i "$g.lcb" -o "/tmp/${g}_olc_seri.csv" \
        --olc --ref "${g}_seri.csv"
    for p in $P_LIST; do
        for s in dis_static dis_dynamic dis_guided ic task; do
            OMP_NUM_THREADS=$p ./bls_paralel -i "$g.lcb" \
                -o "/tmp/${g}_${s}_${p}.csv" --strateji "$s" \
                --olc --ref "${g}_seri.csv" || exit 1
        done
    done
done
```

## 3. Ölçüm ortamı

**Tablo 1. Ölçüm ortamı**

| Alan | Değer |
|---|---|
| Sunucu / işlemci modeli | |
| Fiziksel çekirdek / mantıksal işlemci / NUMA düğümü | |
| Çekirdek türleri (ör. P/E) ve frekans | |
| Derleyiciler ve sürümleri | |
| Derleme bayrakları | |
| `OMP_PLACES` / `OMP_PROC_BIND` | |
| Tekrar sayısı / raporlanan istatistik | |

## 4. Süre ve hızlanma

**Tablo 2. Süre (s), girdi: ______ , derleyici: ______** (G1, G2, G3 için ayrı tablo)

| p | Seri | Dış, `static` | Dış, `dynamic,1` | İç (periyot) | Son strateji (Z4) |
|---|---|---|---|---|---|
| 1 | | | | | |
| 2 | | | | | |
| 4 | | | | | |
| 8 | | | | | |
| 16 | | | | | |
| P_fiz = | | | | | |
| P_mant = | | | | | |

**Tablo 3. Hızlanma S = T_seri / T_p ve verim E = S / p, p = P_fiz**

| Girdi | Dış dyn.: S | Dış dyn.: E | İç: S | İç: E | Son strateji: S | Son strateji: E |
|---|---|---|---|---|---|---|
| G1-ffi | | | | | | |
| G2-karisik | | | | | | |
| G3-uzun | | | | | | |

**Tablo 4. Verim hızı, p = P_fiz, son strateji.** "Katlama hızı" = Σ (n_kullanilan × n_periyot) / süre; çıktı CSV'sinden hesaplanmaktadır.

| Girdi | yıldız/s | katlama hızı (10⁹ nokta·periyot/s) |
|---|---|---|
| G1-ffi | | |
| G2-karisik | | |
| G3-uzun | | |

**Tablo 5. Karp–Flatt deneysel seri payı e = (1/S − 1/p) / (1 − 1/p)**

| p | G2, son strateji: e | G3, iç: e | G3, iç + paralel detrend (İ4): e |
|---|---|---|---|
| 2 | | | |
| 4 | | | |
| 8 | | | |
| P_fiz | | | |

**Tablo 6. Schedule ve strateji karşılaştırması, p = P_fiz, süre (s)**

| Strateji | G1-ffi | G2-karisik | G3-uzun |
|---|---|---|---|
| Dış, `static` | | | |
| Dış, `dynamic,1` | | | |
| Dış, `guided` | | | |
| Dış, LPT + `dynamic,1` (İ2) | | | |
| İç, chunk = ____ | | | |
| İç içe / task + taskloop (Z4) | | | |
| + `simd` (İ1) | | | |

[Tabloların yorumu: hızlanmanın nerede doygunluğa ulaştığı, Karp–Flatt e değerinin p ile nasıl değiştiği ve bunun nedeni.]

**Z4 resmi ölçüm durumu.** Sunucu erişimi ve kuyruk yönergesi henüz sağlanmadığından tablolar doldurulmamıştır. Sözcü, yukarıdaki karşılaştırmayı G1/G2/G3 ve iki derleyici için çalıştırmalı; `ic` için chunk, `task` için blok boylarını ayrıca karşılaştırmalıdır. Son stratejinin ve boyutların ölçüme dayalı gerekçesi bu sonuçlardan sonra tamamlanacaktır. Yerel süreler resmi sonuç olarak kullanılmamıştır.

## 5. Doğruluk ve geri bulma

**Tablo 7. Geri bulma (D-dogrulama, SDE ≥ 7)**

| Sürüm | S/N 5–10 | S/N 10–15 | S/N 15–25 | Tümü | Yanlış alarm | Süre (s), p = P_fiz |
|---|---|---|---|---|---|---|
| Seri referans | | | | | | — |
| Paralel (son strateji) | | | | | | |
| Paralel + `--onbin 10` (İ3) | | | | | | |

[Paralel sürümün seri sürümle aynı adayları verip vermediği; `--onbin` kullanıldıysa geri bulmadaki değişim.]

**Z3 yerel doğruluk kontrolü.** WSL 2 Ubuntu’da GCC 15.2.0 ile derlenen `ic_dynamic16_z3` sürümü `--ref` ile seri referansa karşı kontrol edildi. Hem 1 hem 4 thread ile G1-ffi’de 64/64, G2-karisik’te 8/8 ve G3-uzun’da 1/1 yıldız uyumlu çıktı.

**Z4 yerel doğruluk kontrolü.** WSL 2 Ubuntu ve GCC 13.3.0 ile mevcut Makefile üzerinden `-O3 -march=native -fopenmp -Wall -Wextra -Werror` kullanılarak derlendi. Beş stratejinin tamamı 1 ve 4 thread ile, ayrıca `task` 2 ve 8 thread ile G1/G2/G3 üzerinde çalıştırıldı: toplam 36 koşunun tümünde seri referansla G1'de 64/64, G2'de 8/8, G3'te 1/1 yıldız uyumluydu. `OMP_PLACES=cores OMP_PROC_BIND=close` kullanıldı. Süreler resmi tabloya aktarılmadı.

Eşit maksimum ve negatif değer içeren indirgemeler, `parallel for` ve `taskloop` için 1/2/4/8 thread ile tekrarlandı; küçük indeks kuralı korundu. Küçük geçiş girdisinde beş yöntem de 8 thread ile AddressSanitizer/UndefinedBehaviorSanitizer kontrollerinden geçti. CSV etiketleri, geçersiz seçeneklerin reddi, farklı blok/chunk boyları ve gerçek OpenMP schedule ayarları ayrıca kontrol edildi. Dışarıdan iç içe paralellik ve dinamik takım ayarları verilse de G1/G2/G3 süreçlerinde gözlenen thread sayıları istenen 1/2/4/8 bütçesini aşmadı. Clang doğrulaması ve resmi hız karşılaştırması sunucuda yapılacaktır.

## 6. Gerçek veri sonucu

**Tablo 8. Dilim sonucu**

| Alan | Sentetik prova | Gerçek sektör |
|---|---|---|
| Grup / sektör | | |
| Dilimdeki TIC sayısı / indirilen / atlanan | | — |
| Toplam nokta sayısı | | |
| Süre (s), p = P_fiz | | |
| Güçlü aday sayısı | | |
| Bilinen TOI geri bulma (bulunan / dilimdeki) | | |
| `yanlis_pozitif_adayi` / `incelenecek` | | |

**Tablo 9. İnceleme formları özeti**

| TIC | Periyot (g) | Derinlik (ppm) | SDE | Bayraklar | Grubun kararı | Diğer grubun kararı |
|---|---|---|---|---|---|---|
| | | | | | | |
| | | | | | | |

[Dilimde öne çıkan adaylar ve inceleme formlarındaki kararların gerekçesi.]

## 7. Tartışma

[Karşılaşılan sorunlar, beklenmeyen sonuçlar ve daha fazla zaman olsaydı denenecekler.]

## 8. Görev dağılımı

**Tablo 10. Görev dağılımı**

| Öğrenci (ad, no: ilk 2 ve son 3 hane, ör. 23\*\*\*490) | Üstlendiği adımlar (Z/İ) | Ortak işe katkısı (indirme, prova, inceleme) |
|---|---|---|
| | | |
| | | |
| | | |

## 9. Hazır kod ve yapay zekâ beyanı

[Hazır koddan ya da yapay zekâ araçlarından alınan her parça burada belirtilmelidir: hangi dosya, hangi kısım, hangi araç. Kullanılmadıysa "Kullanılmamıştır." yazılmalıdır.]

Z4 kapsamında `kod/bls_paralel.c` içindeki görev stratejisi, yöntem seçimi ve ölçüm etiketi; `kod/Makefile` etiket düzeltmesi ve bu raporun Z4 açıklamaları OpenAI Codex yardımıyla hazırlanmıştır. Bu beyan diğer üyelerin çalışmalarını kapsamaz.
