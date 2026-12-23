// gyro.c : lecture des 3 axes du L3G4200D via IIO (brut + deg/s)
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <dirent.h>

#define IIO "/sys/bus/iio/devices"
#define RAD2DEG 57.29577951308232

static int lire_txt(const char *chemin, char *buf, size_t n) {
    FILE *f = fopen(chemin, "r");
    if (!f) return -1;
    if (!fgets(buf, n, f)) { fclose(f); return -1; }
    fclose(f);
    buf[strcspn(buf, "\n")] = 0;
    return 0;
}

static int lire_int(const char *dir, const char *nom, long *v) {
    char p[256], b[64];
    snprintf(p, sizeof p, "%s/%s", dir, nom);
    if (lire_txt(p, b, sizeof b)) return -1;
    *v = strtol(b, NULL, 10);
    return 0;
}

static int lire_dbl(const char *dir, const char *nom, double *v) {
    char p[256], b[64];
    snprintf(p, sizeof p, "%s/%s", dir, nom);
    if (lire_txt(p, b, sizeof b)) return -1;
    *v = strtod(b, NULL);
    return 0;
}

int main(void) {
    char dir[256] = "", nom[64], p[300];
    DIR *d = opendir(IIO);
    struct dirent *e;
    if (!d) { perror(IIO); return 1; }
    while ((e = readdir(d))) {
        if (strncmp(e->d_name, "iio:device", 10)) continue;
        snprintf(p, sizeof p, "%s/%s/name", IIO, e->d_name);
        if (!lire_txt(p, nom, sizeof nom) && strstr(nom, "l3g")) {
            snprintf(dir, sizeof dir, "%s/%s", IIO, e->d_name);
            break;
        }
    }
    closedir(d);
    if (!dir[0]) { fprintf(stderr, "Capteur L3G4200D introuvable dans %s\n", IIO); return 1; }
    printf("Capteur : %s (%s)\n", nom, dir);

    double scale = 0;
    if (lire_dbl(dir, "in_anglvel_scale", &scale)) scale = 0.00015271631;
    const char *axes[3] = {"x", "y", "z"};
    for (;;) {
        printf("\r");
        for (int i = 0; i < 3; i++) {
            char f[64]; long raw = 0;
            snprintf(f, sizeof f, "in_anglvel_%s_raw", axes[i]);
            if (lire_int(dir, f, &raw)) { printf("%s=ERR ", axes[i]); continue; }
            printf("%s: raw=%6ld %8.2f deg/s   ", axes[i], raw, raw * scale * RAD2DEG);
        }
        fflush(stdout);
        usleep(200000);
    }
}
