# Ölçüm kuralları

Bu kurallar ödevdeki tüm ölçümler için geçerlidir. Ölçüm düzeneği [`ortak/bench.h`](ortak/bench.h) dosyasıdır.


1. **Ölçüm düzeneği:** Tüm programlarda [`ortak/bench.h`](ortak/bench.h) dosyası değiştirilmeden kullanılmaktadır. Bu dosyayla 1 ısınma + 5 tekrar koşulmaktadır ve medyan alınmaktadır. Sonuç da `sonuc/olcumler.csv` dosyasına aşağıdaki sütunlarla eklenmektedir:

   ```
   problem,yontem,girdi,p,derleyici,places,bind,sure_s,metrik_adi,metrik,dogru,makine,zaman
   ```

2. **Zaman ölçümü:** Yalnızca hesaplama ölçülmektedir. Girdi okuma, dosyadan yükleme ve doğruluk kontrolü ölçüme dahil değildir.
3. **Thread sayıları:** p = 1, 2, 4, 8, 16, …, P_fiz (fiziksel çekirdek), P_mant (mantıksal işlemci).
4. **Seri referans:** Hızlanma her zaman **en iyi seri koda** göre hesaplanmaktadır: S = T_seri / T_p. Paralel kodun 1 thread ile çalıştırılması seri referans yerine geçmemektedir. İkisinin arasındaki fark da raporlanmaktadır.
5. **Derleme:** `-O3 -march=native -fopenmp`, GCC ve Clang ile. Derleyici sürümleri Tablo 1'e yazılmaktadır.
6. **Thread bağlama:** Varsayılan `OMP_PLACES=cores OMP_PROC_BIND=close`. Farklı ayarlar yalnızca araştırma eksenlerinde denenmektedir.
7. **Doğruluk:** Her koşuda paralel sonuç seri referansla karşılaştırılmaktadır ve `dogru` sütununa 1 ya da 0 yazılmaktadır. Doğruluk sütunu 0 olan ölçüm geçersizdir.
8. **Sunucu kullanımı:** Ölçümler yalnızca iş kuyruğu üzerinden alınmaktadır, sunucuda aynı anda tek ölçüm işi çalışmaktadır. Geliştirme ve hata ayıklama kişisel bilgisayarda yapılmaktadır. Her grubun haftalık sunucu süresi sınırlıdır.

## Ortak araştırma eksenleri

Her grup tarafından kendi konusunun araştırma sorusuna ek olarak aşağıdakilerden **en az ikisi** raporlanmaktadır (ödev metninde Tablo 7):

| Eksen | Ne ölçülmektedir |
|---|---|
| Girdi duyarlılığı | Paralelleştirme stratejilerinin sıralamasının girdi türüne göre değişip değişmediği |
| Donanım topolojisi | `OMP_PLACES=cores` / `threads`, `OMP_PROC_BIND=close` / `spread`, SMT ve NUMA etkisi |
| Derleyici ve çalışma zamanı | GCC (libgomp) ile Clang (libomp) farkı |
| Enerji | `perf stat -e power/energy-pkg/` ile joule; en hızlı stratejinin en az enerjiyi harcayıp harcamadığı |
| Model ile açıklama | Amdahl, Karp–Flatt, roofline (işlem yoğunluğu) ile ölçümün yorumlanması |

