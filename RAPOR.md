# Ötegezegen Avı: Grup 05 Raporu

| Alan | Değer |
|---|---|
| Grup | 05 |
| Sözcü öğrenci no | 23\*\*\*021 |
| Depo | https://github.com/Abdullah7567/openmp-exoplanet-hunt-grup05 |
| Gerçek veri | Sektör 61, `grup05.lcb` |

## 1. Özet

Son strateji olarak yıldızları ve periyot bloklarını aynı takımda dağıtan Z4 yöntemini seçtik. Yerel G2 testinde 4 thread ile Clang ve Z4, 15,642 saniyelik en hızlı seri süreyi 5,724 saniyeye indirdi (2,73 kat). D kümesinde gezegen sinyallerinin %76,6’sı geri bulundu. Sektör 61’deki 719 yıldızın 101’i güçlü aday ölçütünü karşıladı; bunlar doğrulanmış gezegenler değildir.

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

`--chunk` yalnız `ic`, `--blok` yalnız `task` içindir; pozitif tamsayı olmalıdır. Yerel karşılaştırmada bu değerleri 16 ve 128 olarak sabit tuttuk; farklı boyutlar arasında hız karşılaştırması yapmadık. G1–G3 için `--olc` ile paralel ölçümde `--ref` zorunludur. `grup05.lcb` referanssız zamanlanabilir; bu durumda ölçüm CSV’sine kayıt eklenmez.

## 3. Ölçüm ortamı

**Tablo 1. Yerel ölçüm ortamı**

| Alan | Değer |
|---|---|
| Sistem / işlemci | Windows üzerinde WSL 2, Ubuntu / Intel Core i7-10510U |
| Fiziksel / mantıksal / NUMA | 4 / 8 / 1 |
| Çekirdek türü ve temel frekans | Aynı tip, çekirdek başına 2 thread, 1,80 GHz |
| Derleyiciler | GCC 15.2.0 ve Clang 21.1.8 |
| Derleme | `-O3 -march=native -fopenmp -I../ortak`, bağlama: `-lm` |
| OMP_PLACES / OMP_PROC_BIND | `cores` / `close` |
| G1–G3 ölçümleri | `bench.h`: 1 ısınma, 5 tekrar, medyan; dosya işlemleri hariç |

Bu tablolar yerel sonuçları gösterir. Resmî sunucu koşumunu ders ekibi topluca yapacaktır. Altı seri ve 120 paralel kaydın tamamında `dogru=1` görüldü. Her paralel çıktı kendi derleyicisinin seri çıktısıyla karşılaştırıldı.

## 4. Süre ve hızlanma

Seri süre p = 1’de ayrı programla alındı. Paralel programın tek thread süresi ayrıca gösterildi. p = 4 fiziksel, p = 8 mantıksal işlemci sayısıdır. Yerel sistemde 16 thread denenmedi.

**Tablo 2a. G1-ffi · GCC (s)**

| p | Seri | Dış static | Dış dynamic,1 | Dış guided,1 | İç (16) | Z4 (128) |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 10,145 | 10,106 | 10,116 | 10,044 | 10,163 | 10,174 |
| 2 | — | 5,655 | 5,778 | 5,504 | 5,609 | 5,606 |
| 4 | — | 3,634 | 3,606 | 3,618 | 3,653 | 3,549 |
| 8 | — | 2,619 | 2,625 | 2,626 | 2,680 | 2,625 |

**Tablo 2b. G1-ffi · Clang (s)**

| p | Seri | Dış static | Dış dynamic,1 | Dış guided,1 | İç (16) | Z4 (128) |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 9,264 | 10,067 | 10,041 | 9,132 | 8,941 | 9,616 |
| 2 | — | 5,570 | 5,812 | 5,312 | 5,163 | 5,359 |
| 4 | — | 3,649 | 3,739 | 3,228 | 3,252 | 3,489 |
| 8 | — | 3,011 | 2,835 | 2,426 | 2,433 | 2,522 |

**Tablo 2c. G2-karisik · GCC (s)**

| p | Seri | Dış static | Dış dynamic,1 | Dış guided,1 | İç (16) | Z4 (128) |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 17,353 | 17,327 | 17,418 | 17,105 | 17,065 | 17,193 |
| 2 | — | 15,333 | 11,814 | 15,271 | 10,516 | 11,595 |
| 4 | — | 10,857 | 10,139 | 11,004 | 6,550 | 10,020 |
| 8 | — | 10,179 | 10,073 | 9,854 | 5,405 | 10,077 |

**Tablo 2d. G2-karisik · Clang (s)**

| p | Seri | Dış static | Dış dynamic,1 | Dış guided,1 | İç (16) | Z4 (128) |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 15,642 | 15,404 | 15,276 | 15,158 | 15,160 | 15,589 |
| 2 | — | 13,529 | 10,493 | 9,722 | 9,234 | 8,562 |
| 4 | — | 9,637 | 8,980 | 9,195 | 6,194 | 5,724 |
| 8 | — | 9,232 | 9,104 | 9,274 | 5,160 | 4,418 |

**Tablo 2e. G3-uzun · GCC (s)**

| p | Seri | Dış static | Dış dynamic,1 | Dış guided,1 | İç (16) | Z4 (128) |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 8,897 | 8,811 | 8,798 | 8,679 | 8,805 | 8,915 |
| 2 | — | 8,757 | 8,670 | 8,848 | 5,348 | 8,883 |
| 4 | — | 8,781 | 8,726 | 8,874 | 3,454 | 8,882 |
| 8 | — | 8,800 | 8,776 | 9,294 | 2,725 | 2,903 |

**Tablo 2f. G3-uzun · Clang (s)**

| p | Seri | Dış static | Dış dynamic,1 | Dış guided,1 | İç (16) | Z4 (128) |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 7,837 | 7,963 | 7,703 | 7,809 | 7,777 | 8,035 |
| 2 | — | 7,891 | 7,724 | 7,734 | 4,605 | 4,871 |
| 4 | — | 7,854 | 7,786 | 7,740 | 3,193 | 3,110 |
| 8 | — | 7,871 | 7,875 | 7,901 | 2,478 | 2,643 |

Tek thread ile Z4, kendi seri sürümüne göre G1’de GCC ile %0,3, Clang ile %3,8 daha uzun sürdü. G2’de sırasıyla %0,9 ve %0,3 daha kısa, G3’te %0,2 ve %2,5 daha uzun sürdü. Küçük farklar tek başına kalıcı bir avantaj göstermez.

Hızlanma S = Tₛₑᵣᵢ / Tₚ ve verim E = S / p için her girdide iki derleyicinin en kısa seri süresi kullanıldı (üçünde de Clang). Dolayısıyla GCC sonuçları derleyici farkını da içerir. Hesaplar yuvarlanmamış sürelerle yapıldı.

**Tablo 3. Fiziksel çekirdek sayısında hızlanma ve verim (p = 4)**

| Girdi | Derleyici | Dış dyn. S | E | İç S | E | Z4 S | E |
| --- | --- | --- | --- | --- | --- | --- | --- |
| G1-ffi | GCC | 2,569 | 0,642 | 2,536 | 0,634 | 2,610 | 0,653 |
| G1-ffi | Clang | 2,478 | 0,619 | 2,848 | 0,712 | 2,655 | 0,664 |
| G2-karisik | GCC | 1,543 | 0,386 | 2,388 | 0,597 | 1,561 | 0,390 |
| G2-karisik | Clang | 1,742 | 0,435 | 2,525 | 0,631 | 2,733 | 0,683 |
| G3-uzun | GCC | 0,898 | 0,225 | 2,269 | 0,567 | 0,882 | 0,221 |
| G3-uzun | Clang | 1,007 | 0,252 | 2,455 | 0,614 | 2,520 | 0,630 |

![Şekil 1. İç paralellik ve Z4 hızlanmaları](sekil/grup05_hizlanma.png)

**Tablo 4. Z4 işlem hızları (p = 4)**

| Girdi | Derleyici | Yıldız/s | Katlama (10⁹ nokta·periyot/s) |
| --- | --- | --- | --- |
| G1-ffi | GCC | 18,033 | 0,372 |
| G1-ffi | Clang | 18,344 | 0,379 |
| G2-karisik | GCC | 0,798 | 0,513 |
| G2-karisik | Clang | 1,398 | 0,898 |
| G3-uzun | GCC | 0,113 | 0,317 |
| G3-uzun | Clang | 0,322 | 0,904 |

Katlama hızı = Σ(n_kullanilan × n_periyot) / süre. Her iki derleyicinin katlama hızları kendi p = 4 Z4 aday dosyalarından ve ölçülen sürelerinden hesaplanmıştır.

**Tablo 5. Karp–Flatt deneysel seri payı: e = (1/S − 1/p) / (1 − 1/p)**

| Derleyici | p | G2 Z4 | G3 iç | G3 iç + İ4 |
| --- | --- | --- | --- | --- |
| GCC | 2 | 0,483 | 0,365 | — |
| GCC | 4 | 0,521 | 0,254 | — |
| GCC | 8 | 0,593 | 0,254 | — |
| Clang | 2 | 0,095 | 0,175 | — |
| Clang | 4 | 0,155 | 0,210 | — |
| Clang | 8 | 0,180 | 0,218 | — |

![Şekil 2. Thread sayısına göre deneysel seri payı](sekil/grup05_karp_flatt.png)

**Tablo 6a. GCC · Strateji karşılaştırması (p = 4, saniye)**

| Strateji | G1-ffi | G2-karisik | G3-uzun |
| --- | --- | --- | --- |
| Dış static | 3,634 | 10,857 | 8,781 |
| Dış dynamic,1 | 3,606 | 10,139 | 8,726 |
| Dış guided,1 | 3,618 | 11,004 | 8,874 |
| İç (16) | 3,653 | 6,550 | 3,454 |
| Z4 (128) | 3,549 | 10,020 | 8,882 |

**Tablo 6b. Clang · Strateji karşılaştırması (p = 4, saniye)**

| Strateji | G1-ffi | G2-karisik | G3-uzun |
| --- | --- | --- | --- |
| Dış static | 3,649 | 9,637 | 7,854 |
| Dış dynamic,1 | 3,739 | 8,980 | 7,786 |
| Dış guided,1 | 3,228 | 9,195 | 7,740 |
| İç (16) | 3,252 | 6,194 | 3,193 |
| Z4 (128) | 3,489 | 5,724 | 3,110 |

İ1 (SIMD), İ2 (LPT), İ3 (ön binleme) ve İ4 (paralel detrend) için ayrı ölçüm yoktur. İ5 kapsamında farklı bağlama ayarları karşılaştırılmadı.

**Girdi duyarlılığı.** G1’de 64 yıldız işi dağıtmaya yetti. Dört thread’de GCC ile Z4 (3,549 s), Clang ile guided (3,228 s) en kısa süreyi verdi. G2’de uzun yıldızı tek thread’e bırakan dış yöntemler geride kaldı. Clang ile Z4, iç yöntemi de geçti; GCC’de ise iç yöntem 6,550 s ile Z4’ten (10,020 s) hızlıydı. G3’te tek yıldız olduğundan dış döngü iş paylaşamadı. Clang ile Z4 üç girdide de 4 thread’de en az 2,52 kat hızlandığı ve G2’de en iyi sonucu verdiği için ortak strateji olarak seçildi.

**Model ile açıklama.** G2’de GCC ve Z4 ile 4’ten 8 thread’e geçişte süre 10,020’den 10,077 saniyeye çıktı. Deneysel seri payı 2’den 8 thread’e kadar 0,483’ten 0,593’e yükseldi. Clang’da da e arttı fakat hızlanma 8 thread’de 3,54 kata ulaştı. G3 iç yöntemde GCC’nin e değeri 4 thread’den sonra yaklaşık 0,254’te kaldı; Clang’da 0,210’dan 0,218’e çıktı. Bu ölçüt seri kod yanında iş dengesizliğini, görev yönetimini ve fiziksel çekirdeklerin paylaşılmasını da yansıtır.

## 5. Doğruluk ve geri bulma

**Tablo 7. Geri bulma (D-dogrulama, SDE ≥ 7)**

| Sürüm | S/N 5–10 | S/N 10–15 | S/N 15–25 | Tümü | Yanlış alarm | Süre (s), p = P_fiz |
|---|---|---|---|---|---|---|
| Seri referans | %44,4 | %86,1 | %85,2 | %76,6 | %1,4 | — |
| Paralel (son strateji) | %44,4 | %86,1 | %85,2 | %76,6 | %1,4 | 117,350 |
| Paralel + `--onbin 10` (İ3) | — | — | — | — | — | — |

Tablo 7 ve 8’deki süreler dört thread ile yapılan tek yerel Z4 çalıştırmalarına aittir; beş tekrarın medyanı değildir.

D-dogrulama veri setindeki 240 yıldızın tamamında paralel sürüm seri referansla uyumlu sonuç vermiştir. Her iki sürümde de 124 gezegen sinyalinden 95'i bulunmuş, geri bulma oranı %76,6 olarak hesaplanmıştır. Sinyal içermeyen 70 yıldızdan yalnızca birinde yanlış alarm oluşmuştur. Paralelleştirme işlemi geri bulma oranını değiştirmemiştir.

**Z3 yerel doğruluk kontrolü.** WSL 2 Ubuntu’da GCC 15.2.0 ile derlenen `ic_dynamic16_z3` sürümü `--ref` ile seri referansa karşı kontrol edildi. Hem 1 hem 4 thread ile G1-ffi’de 64/64, G2-karisik’te 8/8 ve G3-uzun’da 1/1 yıldız uyumlu çıktı.

**Z4 yerel doğruluk kontrolü.** WSL 2 Ubuntu ve GCC 13.3.0 ile mevcut Makefile üzerinden `-O3 -march=native -fopenmp -Wall -Wextra -Werror` kullanılarak derlendi. Beş stratejinin tamamı 1 ve 4 thread ile, ayrıca `task` 2 ve 8 thread ile G1/G2/G3 üzerinde çalıştırıldı: toplam 36 koşunun tümünde seri referansla G1'de 64/64, G2'de 8/8, G3'te 1/1 yıldız uyumluydu. `OMP_PLACES=cores OMP_PROC_BIND=close` kullanıldı. Süreler resmi tabloya aktarılmadı.

Eşit maksimum ve negatif değer içeren indirgemeler, `parallel for` ve `taskloop` için 1/2/4/8 thread ile tekrarlandı; küçük indeks kuralı korundu. Küçük geçiş girdisinde beş yöntem de 8 thread ile AddressSanitizer/UndefinedBehaviorSanitizer kontrollerinden geçti. CSV etiketleri, geçersiz seçeneklerin reddi, farklı blok/chunk boyları ve gerçek OpenMP schedule ayarları ayrıca kontrol edildi. Dışarıdan iç içe paralellik ve dinamik takım ayarları verilse de G1/G2/G3 süreçlerinde gözlenen thread sayıları istenen 1/2/4/8 bütçesini aşmadı. Clang ile yapılan yerel karşılaştırmalar Bölüm 4’te yer almaktadır.

## 6. Gerçek veri sonucu

**Tablo 8. Dilim sonucu**

| Alan | Sentetik prova | Gerçek sektör |
|---|---|---|
| Grup / sektör | Grup 05 / Sentetik | Grup 05 / Sektör 61 |
| Dilimdeki TIC sayısı / indirilen / atlanan | 100 / 100 / 0 | 719 / 719 / 0 |
| Toplam nokta sayısı | 1.669.280 | 11.209.605 |
| Süre (s), p = P_fiz | 58,044 | 223,068 |
| Güçlü aday sayısı | 60 | 101 |
| Bilinen TOI geri bulma (bulunan / dilimdeki) | 35/40 (%87,5) | 21/26 (%80,77) |
| `yanlis_pozitif_adayi` / `incelenecek` | 9 / 20 | 58 / 24 |

Süreler yerel bilgisayarda 4 thread ile task stratejisi kullanılarak ölçülmüştür. Gerçek veri setinden her 20 yıldızda bir seçilen 36 yıldızın tamamı seri referansla uyumlu sonuç vermiştir.

**Tablo 9. İnceleme formları özeti**

| TIC | Periyot (g) | Derinlik (ppm) | SDE | Bayraklar | Grubun kararı |
|---|---|---|---|---|---|
| [112923257](inceleme/TIC_112923257.md) | 0.7072455 | 3357.4 | 8.1396 | yok | Aletsel sistematik / yıldız değişkenliği |
| [132313087](inceleme/TIC_132313087.md) | 12.2806262 | 6281.6 | 9.0470 | yok | Aletsel sistematik / yıldız değişkenliği |
| [134524880](inceleme/TIC_134524880.md) | 12.2563496 | 10184.5 | 8.5727 | yok | Aletsel sistematik / yıldız değişkenliği |
| [140030318](inceleme/TIC_140030318.md) | 4.0281884 | 4872.4 | 7.2894 | yok | Belirsiz |
| [141102445](inceleme/TIC_141102445.md) | 12.0561330 | 4040.5 | 11.8165 | yok | Aletsel sistematik / yıldız değişkenliği |
| [141657703](inceleme/TIC_141657703.md) | 0.5168226 | 1678.9 | 9.2441 | yok | Belirsiz |
| [141766191](inceleme/TIC_141766191.md) | 0.5604005 | 27615.9 | 8.5163 | yok | Aletsel sistematik / yıldız değişkenliği |
| [141979734](inceleme/TIC_141979734.md) | 0.6472302 | 1205.7 | 7.4239 | yok | Belirsiz |
| [142845602](inceleme/TIC_142845602.md) | 0.6472555 | 726.7 | 9.6835 | yok | Aletsel sistematik / yıldız değişkenliği |
| [231927451](inceleme/TIC_231927451.md) | 0.5564190 | 19025.9 | 7.4477 | yok | Belirsiz |
| [238073953](inceleme/TIC_238073953.md) | 0.7113256 | 658.9 | 7.0350 | yok | Belirsiz |
| [238129783](inceleme/TIC_238129783.md) | 4.8532979 | 1226.6 | 7.7075 | yok | Belirsiz |
| [279161230](inceleme/TIC_279161230.md) | 0.5855401 | 5799.5 | 7.5534 | yok | Belirsiz |
| [279320615](inceleme/TIC_279320615.md) | 0.5026525 | 154.1 | 8.3191 | yok | Aletsel sistematik / yıldız değişkenliği |
| [300329283](inceleme/TIC_300329283.md) | 0.7919608 | 556.0 | 8.3830 | yok | Aletsel sistematik / yıldız değişkenliği |
| [350559457](inceleme/TIC_350559457.md) | 0.5704461 | 9990.4 | 7.3984 | yok | Aletsel sistematik / yıldız değişkenliği |
| [375061989](inceleme/TIC_375061989.md) | 11.8305994 | 7311.6 | 7.8045 | yok | Aletsel sistematik / yıldız değişkenliği |
| [412349631](inceleme/TIC_412349631.md) | 1.6759012 | 1462.9 | 7.5637 | yok | Belirsiz |
| [432035292](inceleme/TIC_432035292.md) | 0.8482384 | 1599.8 | 7.9537 | yok | Belirsiz |
| [455100088](inceleme/TIC_455100088.md) | 0.5164151 | 410.6 | 8.9446 | yok | Aletsel sistematik / yıldız değişkenliği |
| [51510104](inceleme/TIC_51510104.md) | 0.5978566 | 207.4 | 8.5108 | yok | Aletsel sistematik / yıldız değişkenliği |
| [56630835](inceleme/TIC_56630835.md) | 0.6173696 | 11246.0 | 8.4091 | yok | Aletsel sistematik / yıldız değişkenliği |
| [72983467](inceleme/TIC_72983467.md) | 0.6146797 | 22066.9 | 7.9626 | yok | Belirsiz |
| [95118623](inceleme/TIC_95118623.md) | 11.9794512 | 1865.1 | 8.2507 | yok | Belirsiz |

TIC 140030318 için altı düzenli düşüş ve 3 saatlik geçiş süresi gözlenmiştir. Ancak ExoFOP incelemesinde 2,95 yay saniyesi uzaklıkta benzer parlaklıkta TIC 813529007 bulunduğundan ışık karışması olasılığı nedeniyle karar belirsiz olarak değerlendirilmiştir. Beş hedefte tek veya çift derinliği eksik olduğundan tek-çift karşılaştırması yapılamamıştır.

## 7. Tartışma

G3’te GCC ile Z4 süresi 1–4 thread arasında yaklaşık 8,9 saniyede kaldı, 8 thread’de 2,903 saniyeye indi. Bu değişimin nedenini yalnız sürelerden belirleyemiyoruz. Blok boyunu değiştirerek görevlerin thread’lere dağılımını izlemek ve ölçümleri farklı sırayla tekrarlamak yararlı olurdu. Gerçek veride 101 güçlü sinyalin yalnız 24’ü incelemeye ayrıldı. Bilinen TOI geri bulma oranı 21/26 (%80,8) oldu. TIC 140030318 için yakın yıldız kirlenmesi ve başka sektörlerdeki tekrarlar kontrol edilmeden kesin sonuca varılamaz.

## 8. Görev dağılımı

**Tablo 10. Görev dağılımı**

| Öğrenci (Ad Soyad / No) | Üstlendiği adımlar | Ortak işe katkısı |
|---|---|---|
| Abdullah Alrayyis – 23\*\*\*021 | Z1, Z2 | Grup sözcülüğü, dış ve iç paralellik, veri indirme, doğrulama, sentetik prova ve raporlama |
| Tarık Hilal – 23\*\*\*774 | Z3 | Paralel indirgeme, argmax işlemi ve doğruluk kontrolü |
| Habib Sultani – 22\*\*\*001 | Z4 | Task ve taskloop stratejisi, yöntemlerin bütünleştirilmesi ve doğruluk testleri |

## 9. Hazır kod ve yapay zekâ beyanı

- **Abdullah Alrayyis (Z1–Z2):** `kod/bls_paralel.c` dosyasındaki dış ve iç paralellik, thread'e özel tamponlar, parametre kontrolleri, ölçüm düzenlemeleri, `kod/Makefile` değişiklikleri, test komutları, inceleme formu taslakları, performans hesapları, grafikler ve `RAPOR.md` dosyasının hazırlanmasında OpenAI ChatGPT kullanılmıştır.

- **Tarık Hilal (Z3):** `kod/bls_paralel.c` dosyasındaki toplam ve kareler toplamı indirgemeleri, kullanıcı tanımlı argmax indirgemesi ve eşitlik durumunun yönetiminde OpenAI ChatGPT kullanılmıştır.

- **Habib Sultani (Z4):** `kod/bls_paralel.c` içindeki görev stratejisi, yöntem seçimi ve ölçüm etiketi, `kod/Makefile` etiket düzeltmesi ve raporun Z4 açıklamalarında OpenAI Codex kullanılmıştır.

Paralel sürüm, ders kapsamında sağlanan `kod/bls_seri.c` referans kodu temel alınarak geliştirilmiştir.
