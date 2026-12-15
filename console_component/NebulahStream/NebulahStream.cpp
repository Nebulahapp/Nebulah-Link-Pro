// Original NebulahStream sysdll. Reads PERFORMER-AV.ini, connects to the PC
// on TCP port 36000, and sends a generated test card plus generated PCM.
// AUDIO_HOOK_INSTALLED is a protocol status. The samples are tones, not an
// XAudio or game-mix hook. Codec 2 is never sent.

#if !defined(NEBULAH_STREAM_HOST_TEST)
#define NOD3D
#include <xtl.h>
#endif
#include <math.h>
#include <string.h>

enum {
    kFrameWidth = 640,
    kFrameHeight = 480,
    kJpegQuality = 85,
    kJpegCap = 256 * 1024,
    kPcmBytes = 1024,
    kPcmFrames = 256,
    kSampleRate = 48000,
    kBarStep = 8,
    kBarWhite = 32,
    kBarBlack = 4
};

struct Huff {
    unsigned short code;
    unsigned char bits;
};

struct ByteOut {
    unsigned char* data;
    int cap;
    int len;
    int overflow;
    unsigned int acc;
    int bits;
};

static const unsigned char kZigZag[64] = {
    0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5,
    12, 19, 26, 33, 40, 48, 41, 34, 27, 20, 13, 6, 7, 14, 21, 28,
    35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23, 30, 37, 44, 51,
    58, 59, 52, 45, 38, 31, 39, 46, 53, 60, 61, 54, 47, 55, 62, 63
};

static const unsigned char kLumQuant[64] = {
    16, 11, 10, 16, 24, 40, 51, 61, 12, 12, 14, 19, 26, 58, 60, 55,
    14, 13, 16, 24, 40, 57, 69, 56, 14, 17, 22, 29, 51, 87, 80, 62,
    18, 22, 37, 56, 68, 109, 103, 77, 24, 35, 55, 64, 81, 104, 113, 92,
    49, 64, 78, 87, 103, 121, 120, 101, 72, 92, 95, 98, 112, 100, 103, 99
};

static const unsigned char kChrQuant[64] = {
    17, 18, 24, 47, 99, 99, 99, 99, 18, 21, 26, 66, 99, 99, 99, 99,
    24, 26, 56, 99, 99, 99, 99, 99, 47, 66, 99, 99, 99, 99, 99, 99,
    99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99,
    99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99
};

static const unsigned char kDcLumBits[16] = { 0, 1, 5, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0 };
static const unsigned char kDcLumVal[12] = { 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11 };
static const unsigned char kDcChrBits[16] = { 0, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0 };
static const unsigned char kDcChrVal[12] = { 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11 };
static const unsigned char kAcLumBits[16] = { 0, 2, 1, 3, 3, 2, 4, 3, 5, 5, 4, 4, 0, 0, 1, 0x7d };
static const unsigned char kAcLumVal[] = {
    0x01, 0x02, 0x03, 0x00, 0x04, 0x11, 0x05, 0x12, 0x21, 0x31, 0x41, 0x06, 0x13, 0x51, 0x61, 0x07,
    0x22, 0x71, 0x14, 0x32, 0x81, 0x91, 0xa1, 0x08, 0x23, 0x42, 0xb1, 0xc1, 0x15, 0x52, 0xd1, 0xf0,
    0x24, 0x33, 0x62, 0x72, 0x82, 0x09, 0x0a, 0x16, 0x17, 0x18, 0x19, 0x1a, 0x25, 0x26, 0x27, 0x28,
    0x29, 0x2a, 0x34, 0x35, 0x36, 0x37, 0x38, 0x39, 0x3a, 0x43, 0x44, 0x45, 0x46, 0x47, 0x48, 0x49,
    0x4a, 0x53, 0x54, 0x55, 0x56, 0x57, 0x58, 0x59, 0x5a, 0x63, 0x64, 0x65, 0x66, 0x67, 0x68, 0x69,
    0x6a, 0x73, 0x74, 0x75, 0x76, 0x77, 0x78, 0x79, 0x7a, 0x83, 0x84, 0x85, 0x86, 0x87, 0x88, 0x89,
    0x8a, 0x92, 0x93, 0x94, 0x95, 0x96, 0x97, 0x98, 0x99, 0x9a, 0xa2, 0xa3, 0xa4, 0xa5, 0xa6, 0xa7,
    0xa8, 0xa9, 0xaa, 0xb2, 0xb3, 0xb4, 0xb5, 0xb6, 0xb7, 0xb8, 0xb9, 0xba, 0xc2, 0xc3, 0xc4, 0xc5,
    0xc6, 0xc7, 0xc8, 0xc9, 0xca, 0xd2, 0xd3, 0xd4, 0xd5, 0xd6, 0xd7, 0xd8, 0xd9, 0xda, 0xe1, 0xe2,
    0xe3, 0xe4, 0xe5, 0xe6, 0xe7, 0xe8, 0xe9, 0xea, 0xf1, 0xf2, 0xf3, 0xf4, 0xf5, 0xf6, 0xf7, 0xf8,
    0xf9, 0xfa
};
static const unsigned char kAcChrBits[16] = { 0, 2, 1, 2, 4, 4, 3, 4, 7, 5, 4, 4, 0, 1, 2, 0x77 };
static const unsigned char kAcChrVal[] = {
    0x00, 0x01, 0x02, 0x03, 0x11, 0x04, 0x05, 0x21, 0x31, 0x06, 0x12, 0x41, 0x51, 0x07, 0x61, 0x71,
    0x13, 0x22, 0x32, 0x81, 0x08, 0x14, 0x42, 0x91, 0xa1, 0xb1, 0xc1, 0x09, 0x23, 0x33, 0x52, 0xf0,
    0x15, 0x62, 0x72, 0xd1, 0x0a, 0x16, 0x24, 0x34, 0xe1, 0x25, 0xf1, 0x17, 0x18, 0x19, 0x1a, 0x26,
    0x27, 0x28, 0x29, 0x2a, 0x35, 0x36, 0x37, 0x38, 0x39, 0x3a, 0x43, 0x44, 0x45, 0x46, 0x47, 0x48,
    0x49, 0x4a, 0x53, 0x54, 0x55, 0x56, 0x57, 0x58, 0x59, 0x5a, 0x63, 0x64, 0x65, 0x66, 0x67, 0x68,
    0x69, 0x6a, 0x73, 0x74, 0x75, 0x76, 0x77, 0x78, 0x79, 0x7a, 0x82, 0x83, 0x84, 0x85, 0x86, 0x87,
    0x88, 0x89, 0x8a, 0x92, 0x93, 0x94, 0x95, 0x96, 0x97, 0x98, 0x99, 0x9a, 0xa2, 0xa3, 0xa4, 0xa5,
    0xa6, 0xa7, 0xa8, 0xa9, 0xaa, 0xb2, 0xb3, 0xb4, 0xb5, 0xb6, 0xb7, 0xb8, 0xb9, 0xba, 0xc2, 0xc3,
    0xc4, 0xc5, 0xc6, 0xc7, 0xc8, 0xc9, 0xca, 0xd2, 0xd3, 0xd4, 0xd5, 0xd6, 0xd7, 0xd8, 0xd9, 0xda,
    0xe2, 0xe3, 0xe4, 0xe5, 0xe6, 0xe7, 0xe8, 0xe9, 0xea, 0xf2, 0xf3, 0xf4, 0xf5, 0xf6, 0xf7, 0xf8,
    0xf9, 0xfa
};

static float g_cos[8][8];
static unsigned char g_qy[64];
static unsigned char g_qc[64];
static Huff g_dc_y[12];
static Huff g_dc_c[12];
static Huff g_ac_y[256];
static Huff g_ac_c[256];
static int g_tables_ready;

static int clamp8(int value) {
    if (value < 0) return 0;
    if (value > 255) return 255;
    return value;
}

static int quality_scale(int quality) {
    if (quality < 1) quality = 1;
    if (quality > 100) quality = 100;
    if (quality < 50) return 5000 / quality;
    return 200 - quality * 2;
}

static void scale_quant(unsigned char* dst, const unsigned char* base, int scale) {
    for (int i = 0; i < 64; i++) {
        int value = (base[i] * scale + 50) / 100;
        if (value < 1) value = 1;
        if (value > 255) value = 255;
        dst[i] = (unsigned char)value;
    }
}

static int sum_bits(const unsigned char* bits) {
    int sum = 0;
    for (int i = 0; i < 16; i++) sum += bits[i];
    return sum;
}

static int build_huff(Huff* table, int table_n, const unsigned char* bits, const unsigned char* vals, int nvals) {
    for (int i = 0; i < table_n; i++) {
        table[i].code = 0;
        table[i].bits = 0;
    }
    if (sum_bits(bits) != nvals) return 0;
    unsigned code = 0;
    int cursor = 0;
    for (int len = 1; len <= 16; len++) {
        int count = bits[len - 1];
        for (int i = 0; i < count; i++) {
            int sym = vals[cursor++];
            if (sym < 0 || sym >= table_n || code > 0xFFFFu) return 0;
            table[sym].code = (unsigned short)code;
            table[sym].bits = (unsigned char)len;
            code++;
        }
        code <<= 1;
    }
    return 1;
}

static int ensure_tables(void) {
    if (g_tables_ready) return 1;
    for (int u = 0; u < 8; u++) {
        for (int x = 0; x < 8; x++)
            g_cos[u][x] = cosf(((float)((2 * x + 1) * u) * 3.14159265f) / 16.f);
    }
    int scale = quality_scale(kJpegQuality);
    scale_quant(g_qy, kLumQuant, scale);
    scale_quant(g_qc, kChrQuant, scale);
    if (!build_huff(g_dc_y, 12, kDcLumBits, kDcLumVal, 12)) return 0;
    if (!build_huff(g_dc_c, 12, kDcChrBits, kDcChrVal, 12)) return 0;
    if (!build_huff(g_ac_y, 256, kAcLumBits, kAcLumVal, (int)sizeof(kAcLumVal))) return 0;
    if (!build_huff(g_ac_c, 256, kAcChrBits, kAcChrVal, (int)sizeof(kAcChrVal))) return 0;
    if (g_ac_y[0x00].bits == 0 || g_ac_y[0xF0].bits == 0) return 0;
    if (g_ac_c[0x00].bits == 0 || g_ac_c[0xF0].bits == 0) return 0;
    g_tables_ready = 1;
    return 1;
}

static void raw_byte(ByteOut* out, unsigned char value) {
    if (out->len >= out->cap) {
        out->overflow = 1;
        return;
    }
    out->data[out->len++] = value;
}

static void put_u16(ByteOut* out, unsigned value) {
    raw_byte(out, (unsigned char)(value >> 8));
    raw_byte(out, (unsigned char)value);
}

static void put_marker(ByteOut* out, unsigned char marker) {
    raw_byte(out, 0xFF);
    raw_byte(out, marker);
}

static void entropy_byte(ByteOut* out, unsigned char value) {
    raw_byte(out, value);
    if (value == 0xFF) raw_byte(out, 0x00);
}

static void put_bits(ByteOut* out, unsigned int code, int len) {
    if (out->overflow || len <= 0) return;
    out->acc = (out->acc << len) | (code & ((1u << len) - 1u));
    out->bits += len;
    while (out->bits >= 8) {
        out->bits -= 8;
        unsigned int byte = (out->acc >> out->bits) & 0xFFu;
        if (out->bits == 0) out->acc = 0;
        else out->acc &= (1u << out->bits) - 1u;
        entropy_byte(out, (unsigned char)byte);
        if (out->overflow) return;
    }
}

static void flush_bits(ByteOut* out) {
    if (out->bits > 0) {
        int pad = 8 - out->bits;
        put_bits(out, (1u << pad) - 1u, pad);
    }
}

static int emit_symbol(ByteOut* out, const Huff* table, int table_n, int symbol) {
    if (symbol < 0 || symbol >= table_n || table[symbol].bits == 0) {
        out->overflow = 1;
        return 0;
    }
    put_bits(out, table[symbol].code, table[symbol].bits);
    return out->overflow ? 0 : 1;
}

static int bit_category(int value) {
    if (value < 0) value = -value;
    int cat = 0;
    while (value > 0 && cat < 16) {
        value >>= 1;
        cat++;
    }
    return cat;
}

static int emit_amplitude(ByteOut* out, int value, int category) {
    if (category <= 0) return 1;
    int bits = value;
    if (value < 0) bits = value + (int)((1u << category) - 1u);
    put_bits(out, (unsigned)bits, category);
    return out->overflow ? 0 : 1;
}

static int quantize_coef(float coef, int quant) {
    float scaled = coef / (float)quant;
    if (scaled >= 0.f) return (int)(scaled + 0.5f);
    return (int)(scaled - 0.5f);
}

static void fdct(const int src[8][8], int coef[64], const unsigned char* quant) {
    int flat = src[0][0];
    int is_flat = 1;
    for (int y = 0; y < 8 && is_flat; y++) {
        for (int x = 0; x < 8; x++) {
            if (src[y][x] != flat) {
                is_flat = 0;
                break;
            }
        }
    }
    if (is_flat) {
        for (int i = 0; i < 64; i++) coef[i] = 0;
        coef[0] = quantize_coef(8.f * (float)(flat - 128), quant[0]);
        return;
    }
    float level[8][8];
    for (int y = 0; y < 8; y++) {
        for (int x = 0; x < 8; x++) level[y][x] = (float)(src[y][x] - 128);
    }
    float tmp[8][8];
    for (int y = 0; y < 8; y++) {
        for (int u = 0; u < 8; u++) {
            float sum = 0.f;
            for (int x = 0; x < 8; x++) sum += level[y][x] * g_cos[u][x];
            float cu = (u == 0) ? 0.7071067811865f : 1.f;
            tmp[y][u] = sum * cu;
        }
    }
    for (int u = 0; u < 8; u++) {
        for (int v = 0; v < 8; v++) {
            float sum = 0.f;
            for (int y = 0; y < 8; y++) sum += tmp[y][u] * g_cos[v][y];
            float cv = (v == 0) ? 0.7071067811865f : 1.f;
            coef[v * 8 + u] = quantize_coef(0.25f * sum * cv, quant[v * 8 + u]);
        }
    }
}

static int encode_block(ByteOut* out, const int src[8][8], const unsigned char* quant,
    const Huff* dc_table, const Huff* ac_table, int* predictor) {
    int coef[64];
    fdct(src, coef, quant);
    int dc = coef[0];
    if (dc > 2047) dc = 2047;
    if (dc < -2047) dc = -2047;
    int diff = dc - *predictor;
    *predictor = dc;
    int cat = bit_category(diff);
    if (cat > 11 || !emit_symbol(out, dc_table, 12, cat)) return 0;
    if (!emit_amplitude(out, diff, cat)) return 0;
    int run = 0;
    for (int i = 1; i < 64; i++) {
        int ac = coef[kZigZag[i]];
        if (ac > 1023) ac = 1023;
        if (ac < -1023) ac = -1023;
        if (ac == 0) {
            run++;
            continue;
        }
        while (run >= 16) {
            if (!emit_symbol(out, ac_table, 256, 0xF0)) return 0;
            run -= 16;
        }
        cat = bit_category(ac);
        if (cat < 1 || cat > 10) return 0;
        if (!emit_symbol(out, ac_table, 256, (run << 4) | cat)) return 0;
        if (!emit_amplitude(out, ac, cat)) return 0;
        run = 0;
    }
    if (run > 0 && !emit_symbol(out, ac_table, 256, 0x00)) return 0;
    return out->overflow ? 0 : 1;
}

static void sample_rgb(int x, int y, unsigned frame, int* r, int* g, int* b) {
    static const unsigned char bars[8][3] = {
        { 255, 255, 255 }, { 255, 255, 0 }, { 0, 255, 255 }, { 0, 255, 0 },
        { 255, 0, 255 }, { 255, 0, 0 }, { 0, 0, 255 }, { 0, 0, 0 }
    };
    (void)y;
    if (x < 0) x = 0;
    if (x >= kFrameWidth) x = kFrameWidth - 1;
    int band = x / (kFrameWidth / 8);
    if (band > 7) band = 7;
    *r = bars[band][0];
    *g = bars[band][1];
    *b = bars[band][2];
    int pos = (int)((frame * (unsigned)kBarStep) % (unsigned)kFrameWidth);
    int rel = x - pos;
    if (rel < 0) rel += kFrameWidth;
    if (rel < kBarWhite) {
        *r = 255;
        *g = 255;
        *b = 255;
    } else if (rel < kBarWhite + kBarBlack) {
        *r = 0;
        *g = 0;
        *b = 0;
    }
}

static void rgb_to_ycbcr(int r, int g, int b, int* y, int* cb, int* cr) {
    float rf = (float)r;
    float gf = (float)g;
    float bf = (float)b;
    *y = clamp8((int)(0.299f * rf + 0.587f * gf + 0.114f * bf + 0.5f));
    *cb = clamp8((int)(-0.168736f * rf - 0.331264f * gf + 0.5f * bf + 128.5f));
    *cr = clamp8((int)(0.5f * rf - 0.418688f * gf - 0.081312f * bf + 128.5f));
}

static void write_dht(ByteOut* out, unsigned char class_id, const unsigned char* bits,
    const unsigned char* vals, int count) {
    put_marker(out, 0xC4);
    put_u16(out, (unsigned)(19 + count));
    raw_byte(out, class_id);
    for (int i = 0; i < 16; i++) raw_byte(out, bits[i]);
    for (int i = 0; i < count; i++) raw_byte(out, vals[i]);
}

static int write_headers(ByteOut* out) {
    put_marker(out, 0xD8);
    put_marker(out, 0xE0);
    put_u16(out, 16);
    raw_byte(out, 'J');
    raw_byte(out, 'F');
    raw_byte(out, 'I');
    raw_byte(out, 'F');
    raw_byte(out, 0);
    raw_byte(out, 1);
    raw_byte(out, 1);
    raw_byte(out, 0);
    put_u16(out, 1);
    put_u16(out, 1);
    raw_byte(out, 0);
    raw_byte(out, 0);
    put_marker(out, 0xDB);
    put_u16(out, 132);
    raw_byte(out, 0x00);
    for (int i = 0; i < 64; i++) raw_byte(out, g_qy[kZigZag[i]]);
    raw_byte(out, 0x01);
    for (int i = 0; i < 64; i++) raw_byte(out, g_qc[kZigZag[i]]);
    put_marker(out, 0xC0);
    put_u16(out, 17);
    raw_byte(out, 8);
    put_u16(out, (unsigned)kFrameHeight);
    put_u16(out, (unsigned)kFrameWidth);
    raw_byte(out, 3);
    raw_byte(out, 1);
    raw_byte(out, 0x22);
    raw_byte(out, 0);
    raw_byte(out, 2);
    raw_byte(out, 0x11);
    raw_byte(out, 1);
    raw_byte(out, 3);
    raw_byte(out, 0x11);
    raw_byte(out, 1);
    write_dht(out, 0x00, kDcLumBits, kDcLumVal, 12);
    write_dht(out, 0x10, kAcLumBits, kAcLumVal, (int)sizeof(kAcLumVal));
    write_dht(out, 0x01, kDcChrBits, kDcChrVal, 12);
    write_dht(out, 0x11, kAcChrBits, kAcChrVal, (int)sizeof(kAcChrVal));
    put_marker(out, 0xDA);
    put_u16(out, 12);
    raw_byte(out, 3);
    raw_byte(out, 1);
    raw_byte(out, 0x00);
    raw_byte(out, 2);
    raw_byte(out, 0x11);
    raw_byte(out, 3);
    raw_byte(out, 0x11);
    raw_byte(out, 0);
    raw_byte(out, 63);
    raw_byte(out, 0);
    return out->overflow ? 0 : 1;
}

static int encode_mcu(ByteOut* out, int origin_x, int origin_y, unsigned frame,
    int* pred_y, int* pred_cb, int* pred_cr) {
    int y_plane[16][16];
    int cb_plane[16][16];
    int cr_plane[16][16];
    for (int y = 0; y < 16; y++) {
        for (int x = 0; x < 16; x++) {
            int r, g, b, cy, cb, cr;
            sample_rgb(origin_x + x, origin_y + y, frame, &r, &g, &b);
            rgb_to_ycbcr(r, g, b, &cy, &cb, &cr);
            y_plane[y][x] = cy;
            cb_plane[y][x] = cb;
            cr_plane[y][x] = cr;
        }
    }
    static const int kOff[4][2] = { { 0, 0 }, { 8, 0 }, { 0, 8 }, { 8, 8 } };
    for (int i = 0; i < 4; i++) {
        int block[8][8];
        for (int y = 0; y < 8; y++) {
            for (int x = 0; x < 8; x++)
                block[y][x] = y_plane[kOff[i][1] + y][kOff[i][0] + x];
        }
        if (!encode_block(out, block, g_qy, g_dc_y, g_ac_y, pred_y)) return 0;
    }
    int cb_block[8][8];
    int cr_block[8][8];
    for (int y = 0; y < 8; y++) {
        for (int x = 0; x < 8; x++) {
            int sum_cb = cb_plane[y * 2][x * 2] + cb_plane[y * 2][x * 2 + 1]
                + cb_plane[y * 2 + 1][x * 2] + cb_plane[y * 2 + 1][x * 2 + 1];
            int sum_cr = cr_plane[y * 2][x * 2] + cr_plane[y * 2][x * 2 + 1]
                + cr_plane[y * 2 + 1][x * 2] + cr_plane[y * 2 + 1][x * 2 + 1];
            cb_block[y][x] = (sum_cb + 2) / 4;
            cr_block[y][x] = (sum_cr + 2) / 4;
        }
    }
    if (!encode_block(out, cb_block, g_qc, g_dc_c, g_ac_c, pred_cb)) return 0;
    if (!encode_block(out, cr_block, g_qc, g_dc_c, g_ac_c, pred_cr)) return 0;
    return 1;
}

static int encode_testcard_jpeg(unsigned char* dst, int cap, unsigned frame) {
    if (!ensure_tables()) return -1;
    ByteOut out;
    memset(&out, 0, sizeof(out));
    out.data = dst;
    out.cap = cap;
    if (!write_headers(&out)) return -1;
    int pred_y = 0;
    int pred_cb = 0;
    int pred_cr = 0;
    for (int y = 0; y < kFrameHeight; y += 16) {
        for (int x = 0; x < kFrameWidth; x += 16) {
            if (!encode_mcu(&out, x, y, frame, &pred_y, &pred_cb, &pred_cr)) return -1;
        }
    }
    flush_bits(&out);
    put_marker(&out, 0xD9);
    if (out.overflow || out.len < 4 || out.len >= 1024 * 1024) return -1;
    if (dst[0] != 0xFF || dst[1] != 0xD8 || dst[out.len - 2] != 0xFF || dst[out.len - 1] != 0xD9)
        return -1;
    return out.len;
}

static void fill_pcm(unsigned char* dst, float* phase_l, float* phase_r) {
    const float wrap = 6.28318530718f;
    const float step_l = 440.f * wrap / (float)kSampleRate;
    const float step_r = 880.f * wrap / (float)kSampleRate;
    for (int i = 0; i < kPcmFrames; i++) {
        int left = (int)(sinf(*phase_l) * 12000.f);
        int right = (int)(sinf(*phase_r) * 12000.f);
        if (left > 32767) left = 32767;
        if (left < -32768) left = -32768;
        if (right > 32767) right = 32767;
        if (right < -32768) right = -32768;
        unsigned packed_l = (unsigned)(left & 0xFFFF);
        unsigned packed_r = (unsigned)(right & 0xFFFF);
        dst[i * 4] = (unsigned char)(packed_l & 0xFF);
        dst[i * 4 + 1] = (unsigned char)((packed_l >> 8) & 0xFF);
        dst[i * 4 + 2] = (unsigned char)(packed_r & 0xFF);
        dst[i * 4 + 3] = (unsigned char)((packed_r >> 8) & 0xFF);
        *phase_l += step_l;
        if (*phase_l >= wrap) *phase_l -= wrap;
        *phase_r += step_r;
        if (*phase_r >= wrap) *phase_r -= wrap;
    }
}

static int parse_ipv4(const char* text, int length, unsigned char ip[4]) {
    int cursor = 0;
    for (int oct = 0; oct < 4; oct++) {
        if (cursor >= length || text[cursor] < '0' || text[cursor] > '9') return 0;
        int value = 0;
        int digits = 0;
        while (cursor < length && text[cursor] >= '0' && text[cursor] <= '9') {
            value = value * 10 + (text[cursor] - '0');
            if (value > 255) return 0;
            cursor++;
            digits++;
            if (digits > 3) return 0;
        }
        if (digits == 0) return 0;
        ip[oct] = (unsigned char)value;
        if (oct < 3) {
            if (cursor >= length || text[cursor] != '.') return 0;
            cursor++;
        }
    }
    return cursor == length;
}

static int parse_pc_ip(const char* text, int length, unsigned char ip[4]) {
    if (length >= 3 && (unsigned char)text[0] == 0xEF && (unsigned char)text[1] == 0xBB
        && (unsigned char)text[2] == 0xBF) {
        text += 3;
        length -= 3;
    }
    int cursor = 0;
    while (cursor < length) {
        int start = cursor;
        while (cursor < length && text[cursor] != '\n' && text[cursor] != '\r') cursor++;
        int end = cursor;
        while (cursor < length && (text[cursor] == '\n' || text[cursor] == '\r')) cursor++;
        while (end > start && (text[end - 1] == ' ' || text[end - 1] == '\t')) end--;
        while (start < end && (text[start] == ' ' || text[start] == '\t')) start++;
        if (start >= end || text[start] == ';') continue;
        if (end - start < 6) continue;
        if (text[start] != 'P' || text[start + 1] != 'C' || text[start + 2] != '_'
            || text[start + 3] != 'I' || text[start + 4] != 'P' || text[start + 5] != '=')
            continue;
        if (parse_ipv4(text + start + 6, end - (start + 6), ip)) return 1;
    }
    return 0;
}

#if !defined(NEBULAH_STREAM_HOST_TEST)

struct StreamMark {
    unsigned dll_ex;
    unsigned dll_win;
    unsigned stage;
    int xnet;
    int wsa;
    int sock;
    int conn;
    unsigned caller;
    unsigned ip;
};
extern "C" volatile struct StreamMark g_mark = { 0, 0, 0, 0, 0, 0, 0, 0, 0 };

static unsigned char g_jpeg[kJpegCap];
static unsigned char g_pcm[kPcmBytes];
static unsigned g_seq;
static int g_audio;
static int g_announce;
static int g_audio_run;
static DWORD g_audio_ms;
static unsigned g_audio_sent;
static float g_phase_l;
static float g_phase_r;
static unsigned long long g_qpc_freq;

static void store_be16(unsigned char* dest, unsigned value) {
    dest[0] = (unsigned char)(value >> 8);
    dest[1] = (unsigned char)value;
}

static void store_be32(unsigned char* dest, unsigned value) {
    dest[0] = (unsigned char)(value >> 24);
    dest[1] = (unsigned char)(value >> 16);
    dest[2] = (unsigned char)(value >> 8);
    dest[3] = (unsigned char)value;
}

static int net_last_error(void);
static int net_close(SOCKET s);
static int net_send(SOCKET s, const char* buf, int len, int flags);
static int net_recv(SOCKET s, char* buf, int len, int flags);
static int net_select(int nfds, fd_set* readfds, fd_set* writefds, fd_set* exceptfds, const struct timeval* timeout);

static int net_last_error(void);
static int net_close(SOCKET s);
static int net_send(SOCKET s, const char* buf, int len, int flags);
static int net_recv(SOCKET s, char* buf, int len, int flags);
static int net_select(int nfds, fd_set* readfds, fd_set* writefds, fd_set* exceptfds, const struct timeval* timeout);

static int send_all(SOCKET s, const void* data, int size) {
    const char* cursor = (const char*)data;
    int left = size;
    while (left > 0) {
        int wrote = net_send(s, cursor, left, 0);
        if (wrote > 0) {
            cursor += wrote;
            left -= wrote;
            continue;
        }
        if (wrote < 0 && net_last_error() == WSAEWOULDBLOCK) {
            fd_set ready;
            struct timeval wait;
            FD_ZERO(&ready);
            FD_SET(s, &ready);
            wait.tv_sec = 5;
            wait.tv_usec = 0;
            if (net_select(0, NULL, &ready, NULL, &wait) <= 0) return 0;
            continue;
        }
        return 0;
    }
    return 1;
}

static int send_packet(SOCKET s, unsigned char codec, unsigned char mode, unsigned width,
    unsigned height, unsigned quality, const void* payload, unsigned length,
    unsigned capture_us, unsigned encode_us) {
    unsigned char header[28];
    store_be32(header + 0, 0x48593337u);
    header[4] = codec;
    header[5] = mode;
    store_be16(header + 6, width);
    store_be16(header + 8, height);
    store_be16(header + 10, quality);
    store_be32(header + 12, length);
    store_be32(header + 16, g_seq++);
    store_be32(header + 20, capture_us);
    store_be32(header + 24, encode_us);
    if (!send_all(s, header, 28)) return 0;
    if (length == 0) return 1;
    return send_all(s, payload, (int)length);
}

static int send_text(SOCKET s, const char* text) {
    return send_packet(s, 0, 0, 0, 0, 0, text, (unsigned)strlen(text), 0, 0);
}

static int take_control(unsigned char value) {
    if (value == 'J') {
        if (!g_audio) g_announce = 1;
        g_audio = 1;
        return 0;
    }
    if (value == 'K') {
        g_audio = 0;
        return 0;
    }
    if (value == 'X') return 1;
    return 0;
}

static int recv_wait(SOCKET s, unsigned char* buf, int cap, int timeout_ms) {
    fd_set ready;
    struct timeval wait;
    FD_ZERO(&ready);
    FD_SET(s, &ready);
    wait.tv_sec = timeout_ms / 1000;
    wait.tv_usec = (timeout_ms % 1000) * 1000;
    int selected = net_select(0, &ready, NULL, NULL, &wait);
    if (selected == 0) return 0;
    if (selected < 0) return -1;
    int got = net_recv(s, (char*)buf, cap, 0);
    if (got == 0) return -1;
    if (got < 0) {
        if (net_last_error() == WSAEWOULDBLOCK) return 0;
        return -1;
    }
    return got;
}

static int pump(SOCKET s) {
    unsigned char buf[64];
    for (;;) {
        int got = net_recv(s, (char*)buf, (int)sizeof(buf), 0);
        if (got == 0) return -1;
        if (got < 0) {
            if (net_last_error() == WSAEWOULDBLOCK) return 0;
            return -1;
        }
        for (int i = 0; i < got; i++) {
            if (take_control(buf[i])) return 1;
        }
    }
}

static void unload(SOCKET s) {
    g_audio = 0;
    g_audio_run = 0;
    send_text(s, "STOPPING_AUDIO");
    send_text(s, "STOPPING_WORKERS");
    send_text(s, "SAFE_TO_UNLOAD");
    net_close(s);
}

static int read_initial(SOCKET s) {
    unsigned char buf[256];
    int got = recv_wait(s, buf, (int)sizeof(buf), 2000);
    if (got < 0) return -1;
    for (int i = 0; i < got; i++) {
        if (take_control(buf[i])) return 1;
    }
    int extra = recv_wait(s, buf, (int)sizeof(buf), 50);
    if (extra < 0) return -1;
    for (int i = 0; i < extra; i++) {
        if (take_control(buf[i])) return 1;
    }
    return 0;
}

static void trace(const char* text) {
    static const char* kLogs[] = {
        "HDD:\\Plugins\\NebulahStream.log",
        "Hdd:\\Plugins\\NebulahStream.log"
    };
    char line[160];
    int used = 0;
    unsigned tick = (unsigned)GetTickCount();
    char rev[12];
    int revn = 0;
    if (tick == 0) rev[revn++] = '0';
    while (tick > 0 && revn < (int)sizeof(rev)) {
        rev[revn++] = (char)('0' + (tick % 10u));
        tick /= 10u;
    }
    while (revn > 0 && used + 1 < (int)sizeof(line)) line[used++] = rev[--revn];
    if (used + 1 < (int)sizeof(line)) line[used++] = ' ';
    if (text) {
        while (*text && used + 1 < (int)sizeof(line)) line[used++] = *text++;
    }
    if (used + 2 < (int)sizeof(line)) {
        line[used++] = '\r';
        line[used++] = '\n';
    }
    for (int i = 0; i < (int)(sizeof(kLogs) / sizeof(kLogs[0])); i++) {
        HANDLE file = CreateFileA(kLogs[i], GENERIC_WRITE, FILE_SHARE_READ, NULL, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
        if (file == INVALID_HANDLE_VALUE) continue;
        SetFilePointer(file, 0, NULL, FILE_END);
        DWORD wrote = 0;
        WriteFile(file, line, (DWORD)used, &wrote, NULL);
        CloseHandle(file);
    }
}

static void trace_num(const char* label, int value) {
    char buf[64];
    int used = 0;
    while (label && *label && used + 1 < (int)sizeof(buf)) buf[used++] = *label++;
    if (used + 1 < (int)sizeof(buf)) buf[used++] = ' ';
    unsigned mag;
    if (value < 0) {
        if (used + 1 < (int)sizeof(buf)) buf[used++] = '-';
        mag = (unsigned)(-(value + 1)) + 1u;
    } else {
        mag = (unsigned)value;
    }
    char rev[12];
    int revn = 0;
    if (mag == 0) rev[revn++] = '0';
    while (mag > 0 && revn < (int)sizeof(rev)) {
        rev[revn++] = (char)('0' + (mag % 10u));
        mag /= 10u;
    }
    while (revn > 0 && used + 1 < (int)sizeof(buf)) buf[used++] = rev[--revn];
    buf[used] = 0;
    trace(buf);
}

static int load_ip(unsigned char ip[4]) {
    static const char* kPaths[] = {
        "Hdd:\\Plugins\\360stream\\PERFORMER-AV.ini",
        "HDD:\\Plugins\\360stream\\PERFORMER-AV.ini",
        "Usb0:\\PERFORMER-AV.ini",
        "USB0:\\PERFORMER-AV.ini"
    };
    for (int i = 0; i < (int)(sizeof(kPaths) / sizeof(kPaths[0])); i++) {
        trace(kPaths[i]);
        HANDLE file = CreateFileA(kPaths[i], GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
        if (file == INVALID_HANDLE_VALUE) {
            trace("ini-miss");
            continue;
        }
        char text[4096];
        DWORD bytes = 0;
        BOOL ok = ReadFile(file, text, sizeof(text) - 1, &bytes, NULL);
        CloseHandle(file);
        if (!ok || bytes == 0) {
            trace("ini-empty");
            continue;
        }
        text[bytes] = 0;
        if (parse_pc_ip(text, (int)bytes, ip)) {
            trace("ini-ok");
            return 1;
        }
        trace("ini-bad");
    }
    // Both INI copies on this console name this PC. Use it when CreateFile cannot open them.
    ip[0] = 192; ip[1] = 168; ip[2] = 12; ip[3] = 158;
    trace("ini-fallback");
    return 1;
}

static void init_clock(void) {
    LARGE_INTEGER freq;
    g_qpc_freq = 0;
    if (QueryPerformanceFrequency(&freq) && freq.QuadPart > 0)
        g_qpc_freq = (unsigned long long)freq.QuadPart;
}

static unsigned long long read_counter(void) {
    if (g_qpc_freq == 0) return (unsigned long long)GetTickCount();
    LARGE_INTEGER now;
    QueryPerformanceCounter(&now);
    return (unsigned long long)now.QuadPart;
}

static unsigned elapsed_us(unsigned long long start) {
    unsigned long long delta = read_counter() - start;
    if (g_qpc_freq == 0) return (unsigned)(delta * 1000ull);
    return (unsigned)((delta * 1000000ull) / g_qpc_freq);
}

static void* module_ordinal(const char* name, unsigned ordinal) {
    HMODULE module = GetModuleHandleA(name);
    if (!module) return 0;
    return (void*)GetProcAddress(module, (const char*)(unsigned long)ordinal);
}

typedef int (*NetXNetFn)(int, const XNetStartupParams*);
typedef int (*NetWsaFn)(int, unsigned short, WSADATA*, unsigned);
typedef SOCKET (*NetSocketFn)(int, int, int, int);
typedef int (*NetConnectFn)(int, SOCKET, const struct sockaddr*, int);
typedef int (*NetCloseFn)(int, SOCKET);
typedef int (*NetIoctlFn)(int, SOCKET, long, u_long*);
typedef int (*NetSetoptFn)(int, SOCKET, int, int, const char*, int);
typedef int (*NetSendFn)(int, SOCKET, const char*, int, int);
typedef int (*NetRecvFn)(int, SOCKET, char*, int, int);
typedef int (*NetSelectFn)(int, int, fd_set*, fd_set*, fd_set*, const struct timeval*);
typedef int (*NetErrFn)(void);
typedef unsigned (*ExCreateFn)(void**, unsigned, unsigned*, void*, void*, void*, unsigned);
typedef int (*ProcTypeFn)(void);

static int g_net_caller = 2;
static NetXNetFn p_xnet;
static NetWsaFn p_wsa;
static NetSocketFn p_socket;
static NetConnectFn p_connect;
static NetCloseFn p_close;
static NetIoctlFn p_ioctl;
static NetSetoptFn p_setopt;
static NetSendFn p_send;
static NetRecvFn p_recv;
static NetSelectFn p_select;
static NetErrFn p_err;

static int net_bind_exports(void) {
    p_xnet = (NetXNetFn)module_ordinal("xam.xex", 51);
    p_wsa = (NetWsaFn)module_ordinal("xam.xex", 36);
    p_socket = (NetSocketFn)module_ordinal("xam.xex", 3);
    p_connect = (NetConnectFn)module_ordinal("xam.xex", 12);
    p_close = (NetCloseFn)module_ordinal("xam.xex", 4);
    p_ioctl = (NetIoctlFn)module_ordinal("xam.xex", 6);
    p_setopt = (NetSetoptFn)module_ordinal("xam.xex", 7);
    p_send = (NetSendFn)module_ordinal("xam.xex", 22);
    p_recv = (NetRecvFn)module_ordinal("xam.xex", 18);
    p_select = (NetSelectFn)module_ordinal("xam.xex", 15);
    p_err = (NetErrFn)module_ordinal("xam.xex", 27);
    return p_xnet && p_wsa && p_socket && p_connect && p_close && p_ioctl && p_setopt && p_send && p_recv && p_select;
}

static int net_last_error(void) {
    if (!p_err) return -1;
    return p_err();
}

static int net_close(SOCKET s) {
    if (!p_close) return -1;
    return p_close(g_net_caller, s);
}

static int net_send(SOCKET s, const char* buf, int len, int flags) {
    if (!p_send) return -1;
    return p_send(g_net_caller, s, buf, len, flags);
}

static int net_recv(SOCKET s, char* buf, int len, int flags) {
    if (!p_recv) return -1;
    return p_recv(g_net_caller, s, buf, len, flags);
}

static int net_select(int nfds, fd_set* readfds, fd_set* writefds, fd_set* exceptfds, const struct timeval* timeout) {
    if (!p_select) return -1;
    return p_select(g_net_caller, nfds, readfds, writefds, exceptfds, timeout);
}

static SOCKET open_stream(const unsigned char ip[4]) {
    ProcTypeFn proc = (ProcTypeFn)module_ordinal("xboxkrnl.exe", 102);
    int detected = proc ? proc() : 2;
    if (detected <= 0) detected = 2;
    g_mark.caller = (unsigned)detected;
    int prefs[3];
    int count = 0;
    int seed[3];
    seed[0] = detected;
    seed[1] = 2;
    seed[2] = 1;
    for (int i = 0; i < 3; i++) {
        int caller = seed[i];
        int seen = 0;
        for (int j = 0; j < count; j++) {
            if (prefs[j] == caller) seen = 1;
        }
        if (!seen) prefs[count++] = caller;
    }
    for (int i = 0; i < count; i++) {
        g_net_caller = prefs[i];
        SOCKET s = p_socket(g_net_caller, AF_INET, SOCK_STREAM, IPPROTO_TCP);
        g_mark.sock = (int)s;
        if (s == INVALID_SOCKET) {
            g_mark.conn = net_last_error();
            trace_num("socket", g_mark.conn);
            continue;
        }
        BOOL plain = TRUE;
        if (p_setopt(g_net_caller, s, SOL_SOCKET, 0x5801, (const char*)&plain, sizeof(plain)) != 0) {
            g_mark.conn = net_last_error();
            g_mark.stage = 33;
            trace_num("plain", g_mark.conn);
            p_close(g_net_caller, s);
            continue;
        }
        trace("plain-ok");
        struct sockaddr_in addr;
        memset(&addr, 0, sizeof(addr));
        addr.sin_family = AF_INET;
        // Xbox is big-endian and this SDK's htons is a no-op. Do not swap the port.
        addr.sin_port = (u_short)36000;
        addr.sin_addr.S_un.S_un_b.s_b1 = ip[0];
        addr.sin_addr.S_un.S_un_b.s_b2 = ip[1];
        addr.sin_addr.S_un.S_un_b.s_b3 = ip[2];
        addr.sin_addr.S_un.S_un_b.s_b4 = ip[3];
        g_mark.stage = 40;
        trace("conn-begin");
        if (p_connect(g_net_caller, s, (struct sockaddr*)&addr, sizeof(addr)) != 0) {
            g_mark.conn = net_last_error();
            g_mark.stage = 41;
            trace_num("conn-fail", g_mark.conn);
            p_close(g_net_caller, s);
            continue;
        }
        g_mark.stage = 42;
        g_mark.caller = (unsigned)g_net_caller;
        trace("conn-ok");
        u_long nonblock = 1;
        if (p_ioctl) p_ioctl(g_net_caller, s, FIONBIO, &nonblock);
        return s;
    }
    g_mark.stage = 32;
    return INVALID_SOCKET;
}

static void stream_session(SOCKET s) {
    DWORD next_video = GetTickCount();
    unsigned video_frame = 0;
    for (;;) {
        int control = pump(s);
        if (control < 0) {
            net_close(s);
            return;
        }
        if (control > 0) {
            unload(s);
            return;
        }
        DWORD now = GetTickCount();
        if ((int)(now - next_video) >= 0) {
            unsigned long long started = read_counter();
            int bytes = encode_testcard_jpeg(g_jpeg, kJpegCap, video_frame);
            unsigned encode_us = elapsed_us(started);
            if (bytes < 2 || g_jpeg[0] != 0xFF || g_jpeg[1] != 0xD8
                || g_jpeg[bytes - 2] != 0xFF || g_jpeg[bytes - 1] != 0xD9) {
                net_close(s);
                return;
            }
            if (!send_packet(s, 1, 0, kFrameWidth, kFrameHeight, kJpegQuality, g_jpeg,
                    (unsigned)bytes, 0, encode_us)) {
                net_close(s);
                return;
            }
            video_frame++;
            next_video += 100;
            if ((int)(GetTickCount() - next_video) >= 0) next_video = GetTickCount() + 100;
        }
        if (!g_audio) g_audio_run = 0;
        else if (g_announce) {
            if (!send_text(s, "AUDIO_HOOK_INSTALLED")) {
                net_close(s);
                return;
            }
            g_announce = 0;
            g_audio_ms = GetTickCount();
            g_audio_sent = 0;
            g_audio_run = 1;
        }
        if (g_audio_run) {
            unsigned elapsed = GetTickCount() - g_audio_ms;
            unsigned due = (unsigned)(((unsigned long long)elapsed * (unsigned long long)kSampleRate) / 1000ull);
            int burst = 0;
            while (g_audio_run && g_audio_sent + (unsigned)kPcmFrames <= due && burst < 30) {
                unsigned long long started = read_counter();
                fill_pcm(g_pcm, &g_phase_l, &g_phase_r);
                unsigned encode_us = elapsed_us(started);
                if (!send_packet(s, 3, 0, 2, 16, kSampleRate, g_pcm, kPcmBytes, 1u, encode_us)) {
                    net_close(s);
                    return;
                }
                g_audio_sent += (unsigned)kPcmFrames;
                burst++;
                control = pump(s);
                if (control < 0) {
                    net_close(s);
                    return;
                }
                if (control > 0) {
                    unload(s);
                    return;
                }
                if (!g_audio) g_audio_run = 0;
            }
        }
        Sleep(5);
    }
}

static DWORD WINAPI StreamThread(LPVOID) {
    g_mark.stage = 10;
    trace("thread");
    Sleep(1500);
    if (!net_bind_exports()) {
        g_mark.stage = 11;
        trace("xam-miss");
        return 0;
    }
    g_mark.stage = 12;
    unsigned char ip[4];
    if (!load_ip(ip)) {
        g_mark.stage = 19;
        trace("ip-fail");
        return 0;
    }
    g_mark.ip = ((unsigned)ip[0] << 24) | ((unsigned)ip[1] << 16) | ((unsigned)ip[2] << 8) | ip[3];
    g_mark.stage = 20;
    trace_num("ip0", ip[0]);
    trace_num("ip1", ip[1]);
    trace_num("ip2", ip[2]);
    trace_num("ip3", ip[3]);
    XNetStartupParams params;
    memset(&params, 0, sizeof(params));
    params.cfgSizeOfStruct = (BYTE)sizeof(params);
    params.cfgFlags = XNET_STARTUP_BYPASS_SECURITY;
    ProcTypeFn proc = (ProcTypeFn)module_ordinal("xboxkrnl.exe", 102);
    int detected = proc ? proc() : 2;
    if (detected <= 0) detected = 2;
    g_net_caller = detected;
    g_mark.xnet = p_xnet(detected, &params);
    if (g_mark.xnet != 0 && detected != 2) g_mark.xnet = p_xnet(2, &params);
    trace_num("xnet", g_mark.xnet);
    WSADATA wsa;
    memset(&wsa, 0, sizeof(wsa));
    g_mark.wsa = p_wsa(detected, (unsigned short)MAKEWORD(2, 2), &wsa, 2);
    if (g_mark.wsa != 0 && detected != 2)
        g_mark.wsa = p_wsa(2, (unsigned short)MAKEWORD(2, 2), &wsa, 2);
    g_mark.stage = 31;
    trace_num("wsa", g_mark.wsa);
    init_clock();
    SOCKET s = open_stream(ip);
    if (s == INVALID_SOCKET) {
        trace("sock-fail");
        return 0;
    }
    g_mark.stage = 50;
    trace("session");
    int initial = read_initial(s);
    g_mark.conn = initial;
    trace_num("initial", initial);
    if (initial < 0) {
        net_close(s);
        return 0;
    }
    if (initial > 0) {
        unload(s);
        return 0;
    }
    if (!send_text(s, "AV_STREAM_V38_CONNECTED")) {
        g_mark.stage = 51;
        trace("hello-fail");
        net_close(s);
        return 0;
    }
    g_mark.stage = 60;
    trace("hello-ok");
    stream_session(s);
    return 0;
}

extern "C" BOOL WINAPI DllMain(HINSTANCE, DWORD reason, LPVOID) {
    if (reason == DLL_PROCESS_ATTACH) {
        g_mark.stage = 1;
        ExCreateFn create = (ExCreateFn)module_ordinal("xboxkrnl.exe", 13);
        void* handle = 0;
        unsigned id = 0;
        if (create) g_mark.dll_ex = create(&handle, 0, &id, 0, (void*)StreamThread, 0, 2u);
        else g_mark.dll_ex = 0xEEEE0001u;
        if (!handle) {
            HANDLE worker = CreateThread(NULL, 0, StreamThread, NULL, 0, NULL);
            g_mark.dll_win = worker ? 1u : 0u;
            if (worker) CloseHandle(worker);
        } else {
            g_mark.dll_win = 2u;
            CloseHandle((HANDLE)handle);
        }
    }
    return TRUE;
}

#endif

#if defined(NEBULAH_STREAM_HOST_TEST)
#include <stdio.h>
#include <stdlib.h>

static int expect_ip(const char* text, int a, int b, int c, int d) {
    unsigned char ip[4];
    if (!parse_pc_ip(text, (int)strlen(text), ip)) return 0;
    return ip[0] == a && ip[1] == b && ip[2] == c && ip[3] == d;
}

static int sof_ok(const unsigned char* jpeg, int length) {
    if (length < 4 || jpeg[0] != 0xFF || jpeg[1] != 0xD8) return 0;
    if (jpeg[length - 2] != 0xFF || jpeg[length - 1] != 0xD9) return 0;
    int i = 2;
    int saw_sof = 0;
    while (i + 1 < length) {
        if (jpeg[i] != 0xFF) return 0;
        while (i < length && jpeg[i] == 0xFF) i++;
        if (i >= length) return 0;
        unsigned char marker = jpeg[i++];
        if (marker == 0xD9) return saw_sof && i == length;
        if (marker == 0x01 || (marker >= 0xD0 && marker <= 0xD7)) continue;
        if (i + 2 > length) return 0;
        int seg = ((int)jpeg[i] << 8) | jpeg[i + 1];
        if (seg < 2 || i + seg > length) return 0;
        if (marker == 0xC0) {
            if (seg < 8 || jpeg[i + 2] != 8) return 0;
            int height = ((int)jpeg[i + 3] << 8) | jpeg[i + 4];
            int width = ((int)jpeg[i + 5] << 8) | jpeg[i + 6];
            if (width != kFrameWidth || height != kFrameHeight || jpeg[i + 7] != 3) return 0;
            if (jpeg[i + 9] != 0x22 || jpeg[i + 12] != 0x11 || jpeg[i + 15] != 0x11) return 0;
            saw_sof = 1;
        }
        if (marker == 0xC2) return 0;
        if (marker == 0xDA) {
            int j = i + seg;
            while (j + 1 < length) {
                if (jpeg[j] != 0xFF) {
                    j++;
                    continue;
                }
                unsigned char next = jpeg[j + 1];
                if (next == 0x00) {
                    j += 2;
                    continue;
                }
                if (next == 0xD9) return saw_sof && j + 2 == length;
                return 0;
            }
            return 0;
        }
        i += seg;
    }
    return 0;
}

static int write_jpeg(const char* path, const unsigned char* jpeg, int length) {
    FILE* file = fopen(path, "wb");
    if (!file) return 0;
    int wrote = (int)fwrite(jpeg, 1, (size_t)length, file);
    fclose(file);
    return wrote == length;
}

static int pcm_ok(void) {
    float phase_l = 0.f;
    float phase_r = 0.f;
    unsigned char packet[kPcmBytes];
    int prev_l = 0;
    int prev_r = 0;
    int cross_l = 0;
    int cross_r = 0;
    int peak_l = 0;
    int peak_r = 0;
    int have_prev = 0;
    int seen = 0;
    for (int n = 0; n < 188 && seen < kSampleRate; n++) {
        fill_pcm(packet, &phase_l, &phase_r);
        for (int i = 0; i < kPcmFrames && seen < kSampleRate; i++, seen++) {
            int left = (int)(short)(packet[i * 4] | (packet[i * 4 + 1] << 8));
            int right = (int)(short)(packet[i * 4 + 2] | (packet[i * 4 + 3] << 8));
            int abs_l = left < 0 ? -left : left;
            int abs_r = right < 0 ? -right : right;
            if (abs_l > peak_l) peak_l = abs_l;
            if (abs_r > peak_r) peak_r = abs_r;
            if (have_prev) {
                if (prev_l < 0 && left >= 0) cross_l++;
                if (prev_r < 0 && right >= 0) cross_r++;
            }
            prev_l = left;
            prev_r = right;
            have_prev = 1;
        }
    }
    if (seen != kSampleRate) return 0;
    if (cross_l < 430 || cross_l > 450) return 0;
    if (cross_r < 860 || cross_r > 900) return 0;
    if (peak_l < 10000 || peak_l > 13000) return 0;
    if (peak_r < 10000 || peak_r > 13000) return 0;
    return 1;
}

int main(int argc, char** argv) {
    if (argc < 3) {
        fprintf(stderr, "usage: stream_test frame0.jpg frameN.jpg\n");
        return 2;
    }
    if (!expect_ip("; skip\n\nPC_IP=10.1.2.3\n", 10, 1, 2, 3)) return 1;
    if (!expect_ip("  ; comment\nPC_IP=1.2.3.4\n", 1, 2, 3, 4)) return 1;
    if (expect_ip("PC_IP=1.2.3\n", 0, 0, 0, 0)) return 1;
    if (expect_ip("PC_IP=1.2.3.256\n", 0, 0, 0, 0)) return 1;
    if (expect_ip(";PC_IP=9.9.9.9\n", 0, 0, 0, 0)) return 1;
    unsigned char ip[4];
    const char* second = ";PC_IP=9.9.9.9\nPC_IP=8.8.4.4\n";
    if (!parse_pc_ip(second, (int)strlen(second), ip) || ip[0] != 8 || ip[3] != 4) return 1;
    if (!pcm_ok()) {
        fprintf(stderr, "pcm check failed\n");
        return 1;
    }
    unsigned char* frame0 = (unsigned char*)malloc(kJpegCap);
    unsigned char* frame1 = (unsigned char*)malloc(kJpegCap);
    if (!frame0 || !frame1) return 1;
    int n0 = encode_testcard_jpeg(frame0, kJpegCap, 0);
    int n1 = encode_testcard_jpeg(frame1, kJpegCap, 15);
    if (n0 < 2000 || n1 < 2000 || n0 >= 1024 * 1024 || n1 >= 1024 * 1024) {
        fprintf(stderr, "jpeg size %d %d\n", n0, n1);
        return 1;
    }
    if (!sof_ok(frame0, n0) || !sof_ok(frame1, n1)) {
        fprintf(stderr, "jpeg structure failed\n");
        return 1;
    }
    if (n0 == n1 && memcmp(frame0, frame1, (size_t)n0) == 0) {
        fprintf(stderr, "jpeg frames are identical\n");
        return 1;
    }
    if (!write_jpeg(argv[1], frame0, n0) || !write_jpeg(argv[2], frame1, n1)) return 1;
    printf("jpeg %d %d\n", n0, n1);
    free(frame0);
    free(frame1);
    return 0;
}
#endif
