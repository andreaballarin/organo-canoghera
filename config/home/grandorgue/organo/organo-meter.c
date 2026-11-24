/*
 * organo-meter: livelli (picco, RMS, clip) dei 4 canali di GrandOrgue e spettro a terzi d'ottava
 * per la schermata dell'organo (piano_dashboard.md, fase 3). Solo ascolto: si collega alle uscite
 * di GrandOrgue e non manda audio da nessuna parte.
 *
 * Nella callback realtime solo massimo, somma dei quadrati e copia in un buffer circolare; la FFT
 * gira nel thread normale 10 volte al secondo (piano §7). Scrive in RAM
 * $XDG_RUNTIME_DIR/organo/audio, letto dalla schermata.
 *
 * Il PC organo non ha gli header di sviluppo di JACK (libjack-jackd2-dev) e resta offline:
 * le poche funzioni usate sono dichiarate qui sotto e si collega direttamente libjack.so.0.
 *   gcc -O2 -o organo-meter organo-meter.c /usr/lib/x86_64-linux-gnu/libjack.so.0 -lm
 * Autore: Andrea Ballarin
 */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

typedef struct _jack_client jack_client_t;
typedef struct _jack_port jack_port_t;
typedef uint32_t jack_nframes_t;
extern jack_client_t *jack_client_open(const char *name, int options, int *status, ...);
extern int jack_set_process_callback(jack_client_t *, int (*)(jack_nframes_t, void *), void *);
extern void jack_on_shutdown(jack_client_t *, void (*)(void *), void *);
extern jack_port_t *jack_port_register(jack_client_t *, const char *, const char *, unsigned long, unsigned long);
extern void *jack_port_get_buffer(jack_port_t *, jack_nframes_t);
extern int jack_activate(jack_client_t *);
extern int jack_connect(jack_client_t *, const char *, const char *);
extern int jack_port_connected(const jack_port_t *);
extern jack_nframes_t jack_get_sample_rate(jack_client_t *);
#define JACK_NO_START_SERVER 0x01
#define JACK_PORT_IS_INPUT 0x1
#define JACK_AUDIO "32 bit float mono audio"

#define CANALI 4
#define N 4096                  /* campioni per la FFT: circa 85 ms a 48 kHz */
#define MASCHERA (N * 4 - 1)
#define BANDE 30                /* terzi d'ottava da 25 Hz a 20 kHz */

static jack_port_t *porte[CANALI];
static volatile int richiesta, finito;
static float picco[CANALI], quadrati[CANALI], out_picco[CANALI], out_quadrati[CANALI];
static unsigned long clip[CANALI], out_clip[CANALI], campioni, out_campioni;
static float anello[MASCHERA + 1];
static volatile unsigned long scrittura;

/* Thread realtime di JACK: niente allocazioni, niente I/O, niente lock. */
static int processa(jack_nframes_t n, void *arg)
{
    float *b[CANALI];
    int c;
    jack_nframes_t i;
    (void)arg;
    for (c = 0; c < CANALI; c++)
        b[c] = jack_port_get_buffer(porte[c], n);
    for (i = 0; i < n; i++) {
        float somma = 0;
        for (c = 0; c < CANALI; c++) {
            float v = b[c][i], a = fabsf(v);
            if (a > picco[c]) picco[c] = a;
            if (a >= 0.999f) clip[c]++;
            quadrati[c] += v * v;
            somma += v;
        }
        anello[(scrittura + i) & MASCHERA] = somma * 0.25f;
    }
    scrittura += n;
    campioni += n;
    if (richiesta) {            /* il thread normale chiede i valori accumulati: consegna e azzera */
        memcpy(out_picco, picco, sizeof picco);
        memcpy(out_quadrati, quadrati, sizeof quadrati);
        memcpy(out_clip, clip, sizeof clip);
        out_campioni = campioni;
        memset(picco, 0, sizeof picco);
        memset(quadrati, 0, sizeof quadrati);
        memset(clip, 0, sizeof clip);
        campioni = 0;
        richiesta = 0;
        finito = 1;
    }
    return 0;
}

static void spento(void *arg) { (void)arg; _exit(1); }     /* JACK fermo: startup.sh lo rilancia */

static void fft(float *re, float *im, int n)
{
    int i, j, k, m;
    for (i = 1, j = 0; i < n; i++) {
        int bit = n >> 1;
        for (; j & bit; bit >>= 1) j ^= bit;
        j ^= bit;
        if (i < j) { float t = re[i]; re[i] = re[j]; re[j] = t; t = im[i]; im[i] = im[j]; im[j] = t; }
    }
    for (m = 2; m <= n; m <<= 1) {
        float a = -2 * (float)M_PI / m;
        for (k = 0; k < n; k += m)
            for (j = 0; j < m / 2; j++) {
                float wr = cosf(a * j), wi = sinf(a * j);
                float xr = re[k + j + m / 2] * wr - im[k + j + m / 2] * wi;
                float xi = re[k + j + m / 2] * wi + im[k + j + m / 2] * wr;
                re[k + j + m / 2] = re[k + j] - xr; im[k + j + m / 2] = im[k + j] - xi;
                re[k + j] += xr; im[k + j] += xi;
            }
    }
}

static double db(double v) { return v > 1e-9 ? 20 * log10(v) : -180; }

static double uptime(void)
{
    double u = 0;
    FILE *f = fopen("/proc/uptime", "r");
    if (f) { if (fscanf(f, "%lf", &u) != 1) u = 0; fclose(f); }
    return u;
}

int main(void)
{
    static float re[N], im[N], fin[N];
    static const char *sorgenti[CANALI] = {"GrandOrgue:outport 0", "GrandOrgue:outport 1",
                                            "GrandOrgue:outport 2", "GrandOrgue:outport 3"};
    char nome[16], dest[64], stato[512], tmp[520];
    double centro[BANDE], potenza[BANDE];
    unsigned long clip_totali[CANALI] = {0};
    int status, c, i, giri = 0;
    const char *dir = getenv("XDG_RUNTIME_DIR");
    jack_client_t *cl = jack_client_open("organo-meter", JACK_NO_START_SERVER, &status);
    double sr;

    if (!cl) { fprintf(stderr, "organo-meter: JACK non risponde\n"); return 1; }
    snprintf(stato, sizeof stato, "%s/organo/audio", dir ? dir : "/tmp");
    snprintf(tmp, sizeof tmp, "%s.tmp", stato);
    for (c = 0; c < CANALI; c++) {
        snprintf(nome, sizeof nome, "in_%d", c + 1);
        porte[c] = jack_port_register(cl, nome, JACK_AUDIO, JACK_PORT_IS_INPUT, 0);
    }
    jack_set_process_callback(cl, processa, NULL);
    jack_on_shutdown(cl, spento, NULL);
    if (jack_activate(cl)) { fprintf(stderr, "organo-meter: attivazione fallita\n"); return 1; }
    sr = jack_get_sample_rate(cl);
    for (i = 0; i < BANDE; i++)
        centro[i] = 1000.0 * pow(2.0, (i - 16) / 3.0);      /* banda 16 = 1 kHz */
    for (i = 0; i < N; i++)
        fin[i] = 0.5f - 0.5f * cosf(2 * (float)M_PI * i / (N - 1));    /* finestra di Hann */
    fprintf(stderr, "organo-meter: avviato, %.0f Hz\n", sr);

    for (;;) {
        FILE *f;
        unsigned long w;
        usleep(100000);
        if (giri++ % 10 == 0)               /* ogni secondo: ricollega dopo un riavvio di GrandOrgue */
            for (c = 0; c < CANALI; c++)
                if (!jack_port_connected(porte[c])) {
                    snprintf(dest, sizeof dest, "organo-meter:in_%d", c + 1);
                    jack_connect(cl, sorgenti[c], dest);
                }
        finito = 0;
        richiesta = 1;
        for (i = 0; i < 50 && !finito; i++) usleep(2000);
        if (!finito) continue;              /* JACK fermo (nessun ciclo audio): niente da scrivere */

        w = scrittura;
        for (i = 0; i < N; i++) { re[i] = anello[(w - N + i) & MASCHERA] * fin[i]; im[i] = 0; }
        fft(re, im, N);
        memset(potenza, 0, sizeof potenza);
        for (i = 1; i < N / 2; i++) {
            double fr = i * sr / N, p = (double)re[i] * re[i] + (double)im[i] * im[i];
            int b = (int)floor(log(fr / centro[0]) / log(2.0) * 3 + 0.5);
            if (b >= 0 && b < BANDE) potenza[b] += p;
        }

        f = fopen(tmp, "w");
        if (!f) continue;
        fprintf(f, "battito=%.1f\npicco=", uptime());
        for (c = 0; c < CANALI; c++) fprintf(f, "%s%.1f", c ? " " : "", db(out_picco[c]));
        fprintf(f, "\nrms=");
        for (c = 0; c < CANALI; c++)
            fprintf(f, "%s%.1f", c ? " " : "", out_campioni ? db(sqrt(out_quadrati[c] / out_campioni)) : -180.0);
        fprintf(f, "\nclip=");
        for (c = 0; c < CANALI; c++) { clip_totali[c] += out_clip[c]; fprintf(f, "%s%lu", c ? " " : "", clip_totali[c]); }
        fprintf(f, "\nbande=");
        for (i = 0; i < BANDE; i++)         /* dB rispetto a un seno a fondo scala con la finestra di Hann */
            fprintf(f, "%s%.1f", i ? " " : "", 10 * log10(potenza[i] / ((double)N * N / 16) + 1e-18));
        fprintf(f, "\n");
        fclose(f);
        rename(tmp, stato);
    }
}
