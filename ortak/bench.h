/* bench.h — Deney sonu ödevi ortak ölçüm düzeneği
 *
 * Her grup bu dosyayı DEĞİŞTİRMEDEN kullanır. Böylece tüm sınıfın ölçümleri
 * aynı yöntemle alınır ve tek tabloda birleştirilebilir.
 *
 * Kullanım:
 *   #include "bench.h"
 *   static void calis(void *arg) { ... ölçülecek kod ... }
 *   int main(int argc, char **argv) {
 *       ... girdiyi hazırla ...
 *       double t = bench_olc(calis, &veri);            // 1 ısınma + BENCH_TEKRAR koşu, medyan
 *       int dogru = ...seri referansla karşılaştır...;
 *       bench_kaydet("12_histogram", "A_atomic", "U-orta", t, "Meleman/s", n / t / 1e6, dogru);
 *   }
 *
 * Çıktı: stdout'a ve BENCH_CSV ortam değişkeninin gösterdiği dosyaya (varsayılan
 * sonuc/olcumler.csv) bir CSV satırı ekler.
 * Sütunlar: problem,yontem,girdi,p,derleyici,places,bind,sure_s,metrik_adi,metrik,dogru,makine,zaman
 */
#ifndef BENCH_H
#define BENCH_H

#include <omp.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#ifndef BENCH_TEKRAR
#define BENCH_TEKRAR 5
#endif

static int bench_cmp(const void *a, const void *b)
{
    double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}

/* f(arg) fonksiyonunu 1 kez ısınma + BENCH_TEKRAR kez çalıştırır, medyan süreyi döndürür.
 * f her çağrıda aynı işi yapmalı (girdiyi bozuyorsa kendi içinde kopyadan başlasın). */
static double bench_olc(void (*f)(void *), void *arg)
{
    double t[BENCH_TEKRAR];
    f(arg);
    for (int r = 0; r < BENCH_TEKRAR; r++) {
        double t0 = omp_get_wtime();
        f(arg);
        t[r] = omp_get_wtime() - t0;
    }
    qsort(t, BENCH_TEKRAR, sizeof(double), bench_cmp);
    return t[BENCH_TEKRAR / 2];
}

static const char *bench_derleyici(void)
{
#if defined(__clang__)
    static char s[64]; snprintf(s, sizeof s, "clang-%d.%d", __clang_major__, __clang_minor__); return s;
#elif defined(__GNUC__)
    static char s[64]; snprintf(s, sizeof s, "gcc-%d.%d", __GNUC__, __GNUC_MINOR__); return s;
#else
    return "bilinmiyor";
#endif
}

static void bench_kaydet(const char *problem, const char *yontem, const char *girdi, double sure,
                         const char *metrik_adi, double metrik, int dogru)
{
    const char *yol = getenv("BENCH_CSV") ? getenv("BENCH_CSV") : "sonuc/olcumler.csv";
    const char *pl = getenv("OMP_PLACES") ? getenv("OMP_PLACES") : "-";
    const char *bd = getenv("OMP_PROC_BIND") ? getenv("OMP_PROC_BIND") : "-";
    char makine[64] = "-"; gethostname(makine, sizeof makine);
    char zaman[32]; time_t now = time(NULL); strftime(zaman, sizeof zaman, "%Y-%m-%dT%H:%M:%S", localtime(&now));

    char satir[512];
    snprintf(satir, sizeof satir, "%s,%s,%s,%d,%s,%s,%s,%.6f,%s,%.6g,%d,%s,%s\n",
             problem, yontem, girdi, omp_get_max_threads(), bench_derleyici(), pl, bd,
             sure, metrik_adi, metrik, dogru, makine, zaman);
    fputs(satir, stdout);

    FILE *fp = fopen(yol, "a");
    if (!fp) { perror(yol); return; }
    fseek(fp, 0, SEEK_END);
    if (ftell(fp) == 0)
        fputs("problem,yontem,girdi,p,derleyici,places,bind,sure_s,metrik_adi,metrik,dogru,makine,zaman\n", fp);
    fputs(satir, fp);
    fclose(fp);
}

#endif
