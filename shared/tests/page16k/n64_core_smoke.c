// Headless libretro frontend that proves both Mupen64Plus-Next JITs work:
// boots a tiny generated N64 ROM with the CPU dynarec and ParaLLEl-RSP.
//   n64_core_smoke <mupen64plus_next_libretro.so>
// The ROM starts an RSP program that writes RSP_MAGIC to DMEM, copies it to
// RDRAM, then counts forever. No commercial ROM or GPU is needed.
#include <dlfcn.h>
#include <signal.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

enum { ENV_GET_SYSTEM_DIR = 9, ENV_SET_PIXEL_FORMAT = 10, ENV_GET_VARIABLE = 15,
       ENV_GET_LOG_INTERFACE = 27, ENV_GET_SAVE_DIR = 31 };
enum { MEMORY_SYSTEM_RAM = 2 };
enum { ROM_SIZE = 1 << 20, RESULT = 0x400, COUNTER = 0x404, RSP_MAGIC = 0x1234, FRAMES = 60 };

struct game_info { const char *path; const void *data; size_t size; const char *meta; };
struct variable { const char *key, *value; };

static void core_log(int level, const char *fmt, ...)
{
    if (level < 2)
        return;
    va_list ap;
    va_start(ap, fmt);
    vprintf(fmt, ap);
    va_end(ap);
}

static bool environment(unsigned cmd, void *data)
{
    switch (cmd) {
    case ENV_GET_SYSTEM_DIR:
    case ENV_GET_SAVE_DIR:
        *(const char **)data = "/tmp";
        return true;
    case ENV_SET_PIXEL_FORMAT:
        return true;
    case ENV_GET_LOG_INTERFACE:
        *(void (**)(int, const char *, ...))data = core_log;
        return true;
    case ENV_GET_VARIABLE: {
        struct variable *v = data;
        static const char *const opts[][2] = {
            {"-cpucore", "dynamic_recompiler"},
            {"-rsp-plugin", "parallel"},
            {"-rdp-plugin", "angrylion"},
        };
        v->value = NULL;
        for (size_t i = 0; v->key && i < sizeof opts / sizeof *opts; i++) {
            size_t k = strlen(v->key), o = strlen(opts[i][0]);
            if (k > o && !strcmp(v->key + k - o, opts[i][0]))
                v->value = opts[i][1];
        }
        return v->value != NULL;
    }
    default:
        return false;
    }
}

static void video(const void *d, unsigned w, unsigned h, size_t p) { (void)d, (void)w, (void)h, (void)p; }
static void audio(int16_t l, int16_t r) { (void)l, (void)r; }
static size_t audio_batch(const int16_t *d, size_t n) { (void)d; return n; }
static void input_poll(void) {}
static int16_t input_state(unsigned a, unsigned b, unsigned c, unsigned d) { (void)a, (void)b, (void)c, (void)d; return 0; }

// MIPS I-type instruction; the RSP shares these encodings.
static uint32_t itype(unsigned op, unsigned rs, unsigned rt, unsigned imm)
{
    return op << 26 | rs << 21 | rt << 16 | (imm & 0xffff);
}
#define LUI(rt, imm) itype(0x0f, 0, rt, imm)
#define ORI(rt, rs, imm) itype(0x0d, rs, rt, imm)
#define ANDI(rt, rs, imm) itype(0x0c, rs, rt, imm)
#define ADDIU(rt, rs, imm) itype(0x09, rs, rt, imm)
#define LW(rt, off, rs) itype(0x23, rs, rt, off)
#define SW(rt, off, rs) itype(0x2b, rs, rt, off)
#define BEQ(rs, rt, off) itype(0x04, rs, rt, off)
#define NOP 0u
#define BREAK 0x0du

static uint8_t *make_rom(void)
{
    const uint32_t rsp[] = {ADDIU(1, 0, RSP_MAGIC), SW(1, 0, 0), BREAK, NOP};
    uint32_t code[64];
    size_t n = 0;
    code[n++] = LUI(8, 0xa404);  // SP registers
    code[n++] = LUI(9, 0xa400);  // DMEM; IMEM is at +0x1000
    code[n++] = LUI(12, 0xa408); // SP_PC
    code[n++] = LUI(13, 0xa000); // RDRAM
    code[n++] = LUI(14, 0xa440); // VI registers
    for (size_t i = 0; i < sizeof rsp / sizeof *rsp; i++) {
        code[n++] = LUI(11, rsp[i] >> 16);
        code[n++] = ORI(11, 11, rsp[i]);
        code[n++] = SW(11, 0x1000 + 4 * i, 9);
    }
    code[n++] = SW(0, 0, 12);
    code[n++] = ORI(11, 0, 0x101); // SP_STATUS: clear halt (starts the RSP), interrupt on break
    code[n++] = SW(11, 0x10, 8);
    code[n++] = LW(11, 0x10, 8); // wait for halt
    code[n++] = ANDI(11, 11, 1);
    code[n++] = BEQ(11, 0, -3);
    code[n++] = NOP;
    code[n++] = LW(11, 0, 9);
    code[n++] = SW(11, RESULT, 13);
    code[n++] = ORI(11, 0, 2);
    code[n++] = SW(11, 0x0c, 14); // VI_V_INTR
    code[n++] = ORI(11, 0, 0x20d);
    code[n++] = SW(11, 0x18, 14); // VI_V_SYNC
    code[n++] = ADDIU(15, 15, 1);
    code[n++] = SW(15, COUNTER, 13);
    code[n++] = BEQ(0, 0, -3);
    code[n++] = NOP;

    uint8_t *rom = calloc(1, ROM_SIZE);
    const uint32_t header[] = {0x80371240, 0x0000000f, 0x80000400};
    for (size_t i = 0; i < 3 + n; i++) {
        uint32_t w = i < 3 ? header[i] : code[i - 3];
        uint8_t *p = rom + (i < 3 ? 4 * i : 0x40 + 4 * (i - 3));
        p[0] = w >> 24, p[1] = w >> 16, p[2] = w >> 8, p[3] = w;
    }
    return rom;
}

static const volatile uint32_t *ram;

static void on_timeout(int sig)
{
    (void)sig;
    printf("timed out: rsp_result=0x%x cpu_loops=%u\n", ram ? ram[RESULT / 4] : 0, ram ? ram[COUNTER / 4] : 0);
    fflush(stdout);
    _exit(1);
}

// The dynarec only gets an executable cache if its mprotect() succeeded.
static bool has_rwx_cache(void)
{
    char line[512], perms[8];
    unsigned long lo, hi;
    bool found = false;
    FILE *f = fopen("/proc/self/maps", "r");
    while (f && fgets(line, sizeof line, f))
        if (sscanf(line, "%lx-%lx %7s", &lo, &hi, perms) == 3 && !strncmp(perms, "rwx", 3) &&
            hi - lo >= 32ul << 20)
            found = true;
    if (f)
        fclose(f);
    return found;
}

#define SYM(ret, name, ...) ret (*name)(__VA_ARGS__) = (ret(*)(__VA_ARGS__))dlsym(core, #name); \
    if (!name) { printf("missing %s\n", #name); return 1; }

int main(int argc, char **argv)
{
    setvbuf(stdout, NULL, _IOLBF, 0);
    void *core = argc > 1 ? dlopen(argv[1], RTLD_NOW) : NULL;
    if (!core) {
        printf("cannot load core: %s\n", argc > 1 ? dlerror() : "no path given");
        return 1;
    }
    SYM(void, retro_set_environment, bool (*)(unsigned, void *))
    SYM(void, retro_set_video_refresh, void (*)(const void *, unsigned, unsigned, size_t))
    SYM(void, retro_set_audio_sample, void (*)(int16_t, int16_t))
    SYM(void, retro_set_audio_sample_batch, size_t (*)(const int16_t *, size_t))
    SYM(void, retro_set_input_poll, void (*)(void))
    SYM(void, retro_set_input_state, int16_t (*)(unsigned, unsigned, unsigned, unsigned))
    SYM(void, retro_init, void)
    SYM(bool, retro_load_game, const struct game_info *)
    SYM(void, retro_run, void)
    SYM(void *, retro_get_memory_data, unsigned)

    retro_set_environment(environment);
    retro_set_video_refresh(video);
    retro_set_audio_sample(audio);
    retro_set_audio_sample_batch(audio_batch);
    retro_set_input_poll(input_poll);
    retro_set_input_state(input_state);
    retro_init();

    struct game_info game = {"/tmp/smoke.z64", make_rom(), ROM_SIZE, NULL};
    if (!retro_load_game(&game)) {
        printf("retro_load_game failed\n");
        return 1;
    }
    signal(SIGALRM, on_timeout);
    alarm(60);
    for (int i = 0; i < FRAMES; i++) {
        retro_run();
        ram = retro_get_memory_data(MEMORY_SYSTEM_RAM); // allocated during the first frame
    }
    if (!ram) {
        printf("core has no RDRAM\n");
        return 1;
    }

    uint32_t result = ram[RESULT / 4], count = ram[COUNTER / 4];
    bool rwx = has_rwx_cache();
    printf("page=%ld rsp_result=0x%x cpu_loops=%u dynarec_cache_rwx=%d\n",
           sysconf(_SC_PAGESIZE), result, count, rwx);
    fflush(stdout);
    // Skip core teardown: only the JIT paths above are under test.
    _exit(result == RSP_MAGIC && count > 1000 && rwx ? 0 : 1);
}
