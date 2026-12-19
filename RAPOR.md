# Ötegezegen Avı: Grup 05 Raporu

| Alan | Değer |
|---|---|
| Grup | 05 |
| Sözcü öğrenci no | 23\*\*\*021 |
| Depo | https://github.com/Abdullah7567/openmp-exoplanet-hunt-grup05 |
| Gerçek veri | Sektör 61, `grup05.lcb` |

## 1. Özet

[3–5 cümle: seçilen son strateji, G2'de p = P_fiz için elde edilen hızlanma, D kümesindeki geri bulma oranı ve dilimde bulunan güçlü aday sayısı.]

## 2. Paralelleştirme stratejisi

**Z1 – Dış paralellik.** Yıldızlar birbirinden bağımsız olduğundan yıldız döngüsü `#pragma omp parallel for schedule(runtime)` ile paralelleştirildi. Yıldızların veri uzunlukları farklı olduğu için yük dağılımını incelemek amacıyla `static`, `dynamic,1` ve `guided` yöntemleri kullanıldı. Her yıldızın sonucu ayrı bir dizi elemanına yazılarak veri yarışı önlendi.

**Z2 – İç paralellik.** Tek yıldızın periyot döngüsü paralelleştirildi. Her thread için paralel bölge içerisinde ayrı `S` ve `C` tamponları oluşturuldu. Periyotların hesaplama maliyetleri farklı olduğundan başlangıçta `dynamic,16` seçildi. Spektrum düzeltme döngüleri de paralelleştirildi ve medyan hesaplamasında thread'e özel tamponlar kullanıldı.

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
| Seri referans | %44,4 | %86,1 | %85,2 | %76,6 | %1,4 | — |
| Paralel (son strateji) | %44,4 | %86,1 | %85,2 | %76,6 | %1,4 | Bekleniyor |
| Paralel + `--onbin 10` (İ3) | — | — | — | — | — | — |

D-dogrulama veri setindeki 240 yıldızın tamamında paralel sürüm seri referansla uyumlu sonuç vermiştir. Her iki sürümde de 124 gezegen sinyalinden 95'i bulunmuş, geri bulma oranı %76,6 olarak hesaplanmıştır. Sinyal içermeyen 70 yıldızdan yalnızca birinde yanlış alarm oluşmuştur. Paralelleştirme işlemi geri bulma oranını değiştirmemiştir.

**Z3 yerel doğruluk kontrolü.** WSL 2 Ubuntu’da GCC 15.2.0 ile derlenen `ic_dynamic16_z3` sürümü `--ref` ile seri referansa karşı kontrol edildi. Hem 1 hem 4 thread ile G1-ffi’de 64/64, G2-karisik’te 8/8 ve G3-uzun’da 1/1 yıldız uyumlu çıktı.

**Z4 yerel doğruluk kontrolü.** WSL 2 Ubuntu ve GCC 13.3.0 ile mevcut Makefile üzerinden `-O3 -march=native -fopenmp -Wall -Wextra -Werror` kullanılarak derlendi. Beş stratejinin tamamı 1 ve 4 thread ile, ayrıca `task` 2 ve 8 thread ile G1/G2/G3 üzerinde çalıştırıldı: toplam 36 koşunun tümünde seri referansla G1'de 64/64, G2'de 8/8, G3'te 1/1 yıldız uyumluydu. `OMP_PLACES=cores OMP_PROC_BIND=close` kullanıldı. Süreler resmi tabloya aktarılmadı.

Eşit maksimum ve negatif değer içeren indirgemeler, `parallel for` ve `taskloop` için 1/2/4/8 thread ile tekrarlandı; küçük indeks kuralı korundu. Küçük geçiş girdisinde beş yöntem de 8 thread ile AddressSanitizer/UndefinedBehaviorSanitizer kontrollerinden geçti. CSV etiketleri, geçersiz seçeneklerin reddi, farklı blok/chunk boyları ve gerçek OpenMP schedule ayarları ayrıca kontrol edildi. Dışarıdan iç içe paralellik ve dinamik takım ayarları verilse de G1/G2/G3 süreçlerinde gözlenen thread sayıları istenen 1/2/4/8 bütçesini aşmadı. Clang doğrulaması ve resmi hız karşılaştırması sunucuda yapılacaktır.

## 6. Gerçek veri sonucu

**Tablo 8. Dilim sonucu**

| Alan | Sentetik prova | Gerçek sektör |
|---|---|---|
| Grup / sektör | Grup 05 / Sentetik | Grup 05 / Sektör 61 |
| Dilimdeki TIC sayısı / indirilen / atlanan | 100 / 100 / 0 | 719 yıldız |
| Toplam nokta sayısı | 1.669.280 | 11.209.605 |
| Süre (s), p = P_fiz | Bekleniyor | Bekleniyor |
| Güçlü aday sayısı | 60 | Bekleniyor |
| Bilinen TOI geri bulma (bulunan / dilimdeki) | 35/40 (%87,5) | Bekleniyor |
| `yanlis_pozitif_adayi` / `incelenecek` | 9 / 20 | Bekleniyor |

**Tablo 9. İnceleme formları özeti**

| TIC | Periyot (g) | Derinlik (ppm) | SDE | Bayraklar | Grubun kararı |
|---|---|---|---|---|---|
| | | | | | |
| | | | | | |

[Dilimde öne çıkan adaylar ve inceleme formlarındaki kararların gerekçesi.]

## 7. Tartışma

[Karşılaşılan sorunlar, beklenmeyen sonuçlar ve daha fazla zaman olsaydı denenecekler.]

## 8. Görev dağılımı

**Tablo 10. Görev dağılımı**

| Öğrenci (Ad Soyad / No) | Üstlendiği adımlar | Ortak işe katkısı |
|---|---|---|
| Abdullah Alrayyis – 23\*\*\*021 | Z1, Z2 | Grup sözcülüğü, dış ve iç paralellik, veri indirme, doğrulama, sentetik prova ve raporlama |
| Tarık Hilal – 23\*\*\*774 | Z3 | Paralel indirgeme, argmax işlemi ve doğruluk kontrolü |
| Habib Sultani – 22\*\*\*001 | Z4 | Task ve taskloop stratejisi, yöntemlerin bütünleştirilmesi ve doğruluk testleri |

## 9. Hazır kod ve yapay zekâ beyanı

- **Abdullah Alrayyis (Z1–Z2):** `kod/bls_paralel.c` dosyasındaki dış ve iç paralellik, thread'e özel tamponlar, parametre kontrolleri, ölçüm düzenlemeleri, `kod/Makefile` değişiklikleri, test komutları ve `RAPOR.md` dosyasının hazırlanmasında OpenAI ChatGPT kullanılmıştır.

- **Tarık Hilal (Z3):** `kod/bls_paralel.c` dosyasındaki toplam ve kareler toplamı indirgemeleri, kullanıcı tanımlı argmax indirgemesi ve eşitlik durumunun yönetiminde OpenAI ChatGPT kullanılmıştır.

- **Habib Sultani (Z4):** `kod/bls_paralel.c` içindeki görev stratejisi, yöntem seçimi ve ölçüm etiketi, `kod/Makefile` etiket düzeltmesi ve raporun Z4 açıklamalarında OpenAI Codex kullanılmıştır.

Paralel sürüm, ders kapsamında sağlanan `kod/bls_seri.c` referans kodu temel alınarak geliştirilmiştir.
