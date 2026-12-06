// ruach-clap-host: the Studio's own minimal CLAP host (DAW Ф4 · 06, stage B; HERESY 3266; 2.2.0, dark behind «DAW: next features»).
// pedalboard hosts VST3 and ffmpeg hosts LV2, but nothing the Studio has hosts CLAP: this is one plugin of a .clap bundle, offline, one call a
// process, built on the CLAP SDK (MIT, free-audio/clap). lab/vst_host.py runs it only inside lab/vst_sandbox.py (seccomp: no network for it or
// for anything it starts), so a plugin that crashes takes this process alone and the lab says it in words. Linux; the SDK is header-only.
//
//   ruach-clap-host list BUNDLE                       the plugins inside the bundle: [{id, name, vendor, effect, instrument}]
//   ruach-clap-host info BUNDLE ID                    its knobs: [{key, name, module, min, max, value, kind, choices}], latency, ports
//   ruach-clap-host render BUNDLE ID RATE CH IN OUT [KEY=VALUE...]
//                                                     IN, OUT: float32 interleaved, CH channels; the knobs set at the first sample
//                                                     (KEY its id; VALUE a number, or «t:» and its text, «t:180 Hz», read by the plugin);
//                                                     its latency taken out, so OUT has IN's length
//   ruach-clap-host netprobe                          a socket to the internet asked for: refused inside the sandbox (its test)
// The answer is one line of JSON on stdout ({"ok": true, …} or {"ok": false, "error": "…"}); RUACH_VST_SELFTEST_SEGV=1 crashes it once the
// plugin is made (the lab's test of a crash).
#define _GNU_SOURCE
#include <clap/clap.h>
#include <dlfcn.h>
#include <errno.h>
#include <math.h>
#include <netinet/in.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/stat.h>

#define BLOCK 512
#define MAXCH 8
#define MAXSET 256

static void jstr(const char *s) {
    putchar('"');
    for (; s && *s; s++) {
        unsigned char c = (unsigned char)*s;
        if (c == '"' || c == '\\') printf("\\%c", c);
        else if (c == '\n') printf("\\n");
        else if (c < 0x20) printf("\\u%04x", c);
        else putchar(c);
    }
    putchar('"');
}
static int fail(const char *why, const char *what) {
    printf("{\"ok\": false, \"error\": ");
    char buf[600];
    snprintf(buf, sizeof buf, "%s%s%s", why, what ? ": " : "", what ? what : "");
    jstr(buf);
    printf("}\n");
    return 2;
}

// ── the host's side: what a plugin may ask of it, each a quiet no-op but the log ───────────────────────────────────────────────────────
static void h_log(const clap_host_t *h, clap_log_severity sev, const char *msg) { (void)h; if (sev >= CLAP_LOG_WARNING) fprintf(stderr, "plugin: %s\n", msg); }
static bool h_main(const clap_host_t *h) { (void)h; return true; }      // one thread does all: it is the main and the audio thread
static void h_rescan(const clap_host_t *h, clap_param_rescan_flags f) { (void)h; (void)f; }
static void h_clear(const clap_host_t *h, clap_id id, clap_param_clear_flags f) { (void)h; (void)id; (void)f; }
static void h_flush(const clap_host_t *h) { (void)h; }
static void h_changed(const clap_host_t *h) { (void)h; }
static bool h_rescan_ok(const clap_host_t *h, uint32_t f) { (void)h; (void)f; return false; }
static void h_ports_rescan(const clap_host_t *h, uint32_t f) { (void)h; (void)f; }
static const clap_host_log_t H_LOG = {h_log};
static const clap_host_thread_check_t H_THREAD = {h_main, h_main};
static const clap_host_params_t H_PARAMS = {h_rescan, h_clear, h_flush};
static const clap_host_latency_t H_LATENCY = {h_changed};
static const clap_host_state_t H_STATE = {h_changed};
static const clap_host_audio_ports_t H_PORTS = {h_rescan_ok, h_ports_rescan};
static const void *h_ext(const clap_host_t *h, const char *id) {
    (void)h;
    if (!strcmp(id, CLAP_EXT_LOG)) return &H_LOG;
    if (!strcmp(id, CLAP_EXT_THREAD_CHECK)) return &H_THREAD;
    if (!strcmp(id, CLAP_EXT_PARAMS)) return &H_PARAMS;
    if (!strcmp(id, CLAP_EXT_LATENCY)) return &H_LATENCY;
    if (!strcmp(id, CLAP_EXT_STATE)) return &H_STATE;
    if (!strcmp(id, CLAP_EXT_AUDIO_PORTS)) return &H_PORTS;
    return NULL;
}
static void h_req(const clap_host_t *h) { (void)h; }
static const clap_host_t HOST = {CLAP_VERSION_INIT, NULL, "Ruach Studio", "Ruach Studio", "https://github.com/igrbible/Ruach_Studio", "1.0", h_ext, h_req, h_req, h_req};

// ── the bundle ───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
static const clap_plugin_entry_t *ENTRY;
static const clap_plugin_factory_t *FACTORY;
static int open_bundle(const char *path) {
    void *so = dlopen(path, RTLD_NOW | RTLD_LOCAL);
    if (!so) return fail("the bundle could not be loaded", dlerror());
    ENTRY = (const clap_plugin_entry_t *)dlsym(so, "clap_entry");
    if (!ENTRY) return fail("the bundle has no clap_entry", path);
    if (!clap_version_is_compatible(ENTRY->clap_version)) return fail("the bundle's CLAP version is not one this host reads", path);
    if (!ENTRY->init(path)) return fail("the bundle refused to start", path);
    FACTORY = (const clap_plugin_factory_t *)ENTRY->get_factory(CLAP_PLUGIN_FACTORY_ID);
    if (!FACTORY) return fail("the bundle has no plugin factory", path);
    return 0;
}
static int has_feature(const clap_plugin_descriptor_t *d, const char *f) {
    for (const char *const *x = d->features; x && *x; x++) if (!strcmp(*x, f)) return 1;
    return 0;
}
static const clap_plugin_t *make(const char *id, const clap_plugin_descriptor_t **desc) {
    uint32_t n = FACTORY->get_plugin_count(FACTORY);
    for (uint32_t i = 0; i < n; i++) {
        const clap_plugin_descriptor_t *d = FACTORY->get_plugin_descriptor(FACTORY, i);
        if (d && (!id[0] || !strcmp(d->id, id))) {
            const clap_plugin_t *p = FACTORY->create_plugin(FACTORY, &HOST, d->id);
            if (!p || !p->init(p)) return NULL;
            if (desc) *desc = d;
            if (getenv("RUACH_VST_SELFTEST_SEGV") && !strcmp(getenv("RUACH_VST_SELFTEST_SEGV"), "1")) raise(SIGSEGV);
            return p;
        }
    }
    return NULL;
}
static void main_ports(const clap_plugin_t *p, uint32_t *in, uint32_t *out) {
    const clap_plugin_audio_ports_t *ap = (const clap_plugin_audio_ports_t *)p->get_extension(p, CLAP_EXT_AUDIO_PORTS);
    clap_audio_port_info_t info;
    *in = *out = 0;
    if (!ap) { *in = *out = 2; return; }                  // a plugin that says nothing of its ports: stereo, as most are
    if (ap->count(p, true) > 0 && ap->get(p, 0, true, &info)) *in = info.channel_count;
    if (ap->count(p, false) > 0 && ap->get(p, 0, false, &info)) *out = info.channel_count;
}

static int cmd_list(void) {
    uint32_t n = FACTORY->get_plugin_count(FACTORY);
    printf("{\"ok\": true, \"plugins\": [");
    for (uint32_t i = 0; i < n; i++) {
        const clap_plugin_descriptor_t *d = FACTORY->get_plugin_descriptor(FACTORY, i);
        if (!d) continue;
        printf("%s{\"id\": ", i ? ", " : ""); jstr(d->id);
        printf(", \"name\": "); jstr(d->name);
        printf(", \"vendor\": "); jstr(d->vendor ? d->vendor : "");
        printf(", \"effect\": %s, \"instrument\": %s}", has_feature(d, CLAP_PLUGIN_FEATURE_AUDIO_EFFECT) ? "true" : "false",
               has_feature(d, CLAP_PLUGIN_FEATURE_INSTRUMENT) ? "true" : "false");
    }
    printf("]}\n");
    return 0;
}

static int cmd_info(const char *id) {
    const clap_plugin_descriptor_t *d = NULL;
    const clap_plugin_t *p = make(id, &d);
    if (!p) return fail("the bundle could not make the plugin", id);
    const clap_plugin_params_t *pp = (const clap_plugin_params_t *)p->get_extension(p, CLAP_EXT_PARAMS);
    uint32_t in, out;
    main_ports(p, &in, &out);
    printf("{\"ok\": true, \"id\": "); jstr(d->id);
    printf(", \"name\": "); jstr(d->name);
    printf(", \"inputs\": %u, \"outputs\": %u, \"params\": [", in, out);
    uint32_t n = pp ? pp->count(p) : 0, shown = 0;
    for (uint32_t i = 0; i < n; i++) {
        clap_param_info_t q;
        double v = 0;
        if (!pp->get_info(p, i, &q) || (q.flags & (CLAP_PARAM_IS_HIDDEN | CLAP_PARAM_IS_READONLY))) continue;
        if (!pp->get_value(p, q.id, &v)) v = q.default_value;
        printf("%s{\"key\": \"%u\", \"name\": ", shown++ ? ", " : "", q.id); jstr(q.name);
        printf(", \"module\": "); jstr(q.module);
        printf(", \"min\": %.9g, \"max\": %.9g, \"default\": %.9g, \"value\": %.9g", q.min_value, q.max_value, q.default_value, v);
        int stepped = (q.flags & CLAP_PARAM_IS_STEPPED) != 0, span = (int)(q.max_value - q.min_value);
        if (stepped && span >= 1 && span <= 128) {
            printf(", \"kind\": \"%s\", \"choices\": [", span == 1 && !(q.flags & CLAP_PARAM_IS_ENUM) ? "bool" : "choice");
            for (int k = 0; k <= span; k++) {
                char t[256] = "";
                double x = q.min_value + k;
                if (!pp->value_to_text || !pp->value_to_text(p, q.id, x, t, sizeof t)) snprintf(t, sizeof t, "%g", x);
                printf("%s[\"%g\", ", k ? ", " : "", x); jstr(t); printf("]");
            }
            printf("]");
        } else {
            char t[256] = "";
            if (pp->value_to_text && pp->value_to_text(p, q.id, v, t, sizeof t)) { printf(", \"text\": "); jstr(t); }
            printf(", \"parse\": %s", pp->text_to_value ? "true" : "false");   // the verifier's follow-up of 04.12: its words can be read back («t:»)
            printf(", \"kind\": \"float\"");
        }
        printf("}");
    }
    p->destroy(p);
    printf("]}\n");
    return 0;
}

// ── the render: the knobs at the first sample, the plugin's latency taken out ──────────────────────────────────────────────────────────
static clap_event_param_value_t EVS[MAXSET];
static uint32_t NEV;
static uint32_t ev_size(const clap_input_events_t *l) { (void)l; return NEV; }
static const clap_event_header_t *ev_get(const clap_input_events_t *l, uint32_t i) { (void)l; return &EVS[i].header; }
static uint32_t no_size(const clap_input_events_t *l) { (void)l; return 0; }
static const clap_event_header_t *no_get(const clap_input_events_t *l, uint32_t i) { (void)l; (void)i; return NULL; }
static bool out_push(const clap_output_events_t *l, const clap_event_header_t *e) { (void)l; (void)e; return true; }

static int cmd_render(const char *id, double rate, int ch, const char *inp, const char *outp, int nkv, char **kv) {
    if (ch < 1 || ch > MAXCH) return fail("channels: 1 to 8", NULL);
    FILE *f = fopen(inp, "rb");
    if (!f) return fail("the sound could not be read", inp);
    struct stat st;
    fstat(fileno(f), &st);
    long frames = (long)(st.st_size / (sizeof(float) * ch));
    float *x = (float *)calloc((size_t)frames * ch + 1, sizeof(float));
    if (fread(x, sizeof(float), (size_t)frames * ch, f) != (size_t)frames * ch) { fclose(f); return fail("the sound came short", inp); }
    fclose(f);
    const clap_plugin_descriptor_t *d = NULL;
    const clap_plugin_t *p = make(id, &d);
    if (!p) return fail("the bundle could not make the plugin", id);
    uint32_t pin, pout;
    main_ports(p, &pin, &pout);
    if (!pin) return fail("it has no audio input: an instrument plays notes, it does not work on a sound", d->name);
    if (!pout || pin > MAXCH || pout > MAXCH) return fail("its audio ports are not ones this host plays", d->name);
    const clap_plugin_params_t *pp = (const clap_plugin_params_t *)p->get_extension(p, CLAP_EXT_PARAMS);
    NEV = 0;
    for (int i = 0; i < nkv && NEV < MAXSET; i++) {
        char *eq = strchr(kv[i], '=');
        if (!eq) continue;
        *eq = 0;
        clap_event_param_value_t *e = &EVS[NEV++];
        memset(e, 0, sizeof *e);
        e->header.size = sizeof *e; e->header.time = 0; e->header.space_id = CLAP_CORE_EVENT_SPACE_ID; e->header.type = CLAP_EVENT_PARAM_VALUE;
        e->param_id = (clap_id)strtoul(kv[i], NULL, 10); e->cookie = NULL; e->note_id = -1; e->port_index = -1; e->channel = -1; e->key = -1;
        e->value = strtod(eq + 1, NULL);
        if (!strncmp(eq + 1, "t:", 2)) {                   // «t:180 Hz»: the value as the plugin writes it, read back by the plugin (a knob it keeps normalised)
            if (!pp || !pp->text_to_value || !pp->text_to_value(p, e->param_id, eq + 3, &e->value)) return fail("the plugin cannot read the value", eq + 1);
        }
        if (pp) {                                          // its bounds, and a knob it does not have said
            clap_param_info_t q; int found = 0;
            for (uint32_t k = 0, n = pp->count(p); k < n; k++) if (pp->get_info(p, k, &q) && q.id == e->param_id) { found = 1; break; }
            if (!found) return fail("the plugin has no knob", kv[i]);
            if (e->value < q.min_value) e->value = q.min_value;
            if (e->value > q.max_value) e->value = q.max_value;
        }
    }
    if (!p->activate(p, rate, 1, BLOCK)) return fail("the plugin refused to start at this rate", d->name);
    const clap_plugin_latency_t *lx = (const clap_plugin_latency_t *)p->get_extension(p, CLAP_EXT_LATENCY);
    uint32_t lat = lx ? lx->get(p) : 0;
    if (!p->start_processing(p)) return fail("the plugin refused to process", d->name);
    long total = frames + lat;
    float *y = (float *)calloc((size_t)frames * ch + 1, sizeof(float));
    float inb[MAXCH][BLOCK], outb[MAXCH][BLOCK];
    float *inptr[MAXCH], *outptr[MAXCH];
    for (int c = 0; c < MAXCH; c++) { inptr[c] = inb[c]; outptr[c] = outb[c]; }
    clap_audio_buffer_t ain = {inptr, NULL, pin, 0, 0}, aout = {outptr, NULL, pout, 0, 0};
    clap_input_events_t evin = {NULL, ev_size, ev_get}, noin = {NULL, no_size, no_get};
    clap_output_events_t evout = {NULL, out_push};
    for (long t = 0; t < total; t += BLOCK) {
        uint32_t n = (uint32_t)((total - t) < BLOCK ? (total - t) : BLOCK);
        for (uint32_t c = 0; c < pin; c++)
            for (uint32_t k = 0; k < n; k++) {
                long s = t + k;
                inb[c][k] = s < frames ? x[s * ch + ((int)c < ch ? (int)c : ch - 1)] : 0.0f;
            }
        memset(outb, 0, sizeof outb);
        clap_process_t pr = {(int64_t)t, n, NULL, &ain, &aout, 1, 1, t == 0 ? &evin : &noin, &evout};
        if (p->process(p, &pr) == CLAP_PROCESS_ERROR) return fail("the plugin failed while it played", d->name);
        for (uint32_t k = 0; k < n; k++) {
            long s = t + k - (long)lat;
            if (s < 0 || s >= frames) continue;
            for (int c = 0; c < ch; c++) {
                float v;
                if (ch == 1 && pout >= 2) v = 0.5f * (outb[0][k] + outb[1][k]);   // a mono lane through a stereo plugin: folded back
                else v = outb[c < (int)pout ? c : (int)pout - 1][k];
                y[s * ch + c] = v;
            }
        }
    }
    p->stop_processing(p);
    p->deactivate(p);
    printf("{\"ok\": true, \"id\": "); jstr(d->id);
    printf(", \"name\": "); jstr(d->name);
    printf(", \"latency\": %u, \"frames\": %ld, \"set\": {", lat, frames);
    for (uint32_t i = 0; i < NEV; i++) {
        char t[256] = "";
        if (!pp || !pp->value_to_text || !pp->value_to_text(p, EVS[i].param_id, EVS[i].value, t, sizeof t)) snprintf(t, sizeof t, "%g", EVS[i].value);
        printf("%s\"%u\": ", i ? ", " : "", EVS[i].param_id); jstr(t);
    }
    printf("}}\n");
    p->destroy(p);
    for (long i = 0; i < frames * ch; i++) if (!isfinite(y[i])) return fail("it gave back a sound with NaN or infinite samples", d->name);
    FILE *o = fopen(outp, "wb");
    if (!o || fwrite(y, sizeof(float), (size_t)frames * ch, o) != (size_t)frames * ch) return fail("the sound could not be written", outp);
    fclose(o);
    return 0;
}

static int cmd_netprobe(void) {
    int s = socket(AF_INET, SOCK_STREAM, 0);
    int e = errno;
    printf("{\"ok\": true, \"inet\": \"%s\"}\n", s >= 0 ? "open" : e == EACCES ? "EACCES" : e == EPERM ? "EPERM" : "refused");
    return 0;
}

int main(int argc, char **argv) {
    setvbuf(stdout, NULL, _IOLBF, 0);
    if (argc >= 2 && !strcmp(argv[1], "netprobe")) return cmd_netprobe();
    if (argc < 3) { fprintf(stderr, "ruach-clap-host list|info|render BUNDLE …  (see its head)\n"); return 2; }
    int r = open_bundle(argv[2]);
    if (r) return r;
    if (!strcmp(argv[1], "list")) r = cmd_list();
    else if (!strcmp(argv[1], "info") && argc >= 4) r = cmd_info(argv[3]);
    else if (!strcmp(argv[1], "render") && argc >= 8) r = cmd_render(argv[3], atof(argv[4]), atoi(argv[5]), argv[6], argv[7], argc - 8, argv + 8);
    else r = fail("what is this asking", argv[1]);
    fflush(stdout);
    _exit(r);                                               // no plugin's destructors at exit: what it made is written, its crash then no one's
}
