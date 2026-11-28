/* Freestanding Thumb engine injected into the six repurposed effect slots. */
typedef unsigned char u8;
typedef unsigned int u32;
typedef volatile u8 vu8;

#define EVENT_COUNT 102u
#define DROP_MAX_RING 17u
#define BACKGROUND_LEVEL 16u
#define MODE_ID     (*(const vu8 *)0x20000200u)
#define MODE_SPEED  ((const vu8 *)0x2000020fu)
#define MS_TICK     (*(const volatile u32 *)0x2000002cu)
#define KEY_CENTER  ((vu8 *)0x20002964u)
#define START_LO    ((vu8 *)0x200029cau)
#define START_HI    ((vu8 *)0x20002a30u)
#define LED_MAP     ((const vu8 *)0x08010d35u)
#define PROFILE     ((const vu8 *)0x200001fcu)
#define RAINBOW     ((const vu8 *)0x08011119u)
#define RGB_FRAME   ((vu8 *)0x20000974u)
#define PIXEL_COUNT 96u

/* Native Ripples coordinates, remapped from matrix slot to LED ID. */
__attribute__((used, section(".rodata.CUSTOM_X")))
static const u8 CUSTOM_X[96] = {
    0u, 0u, 0u, 0u, 255u, 0u, 2u, 1u, 1u, 1u, 2u, 0u, 3u, 2u, 2u, 2u,
    3u, 1u, 4u, 3u, 3u, 3u, 4u, 2u, 5u, 4u, 4u, 4u, 5u, 6u, 6u, 5u,
    5u, 5u, 6u, 255u, 7u, 6u, 6u, 6u, 7u, 255u, 8u, 7u, 7u, 7u, 8u, 255u,
    9u, 8u, 8u, 8u, 9u, 255u, 10u, 9u, 9u, 9u, 10u, 255u, 11u, 10u, 10u, 10u,
    11u, 10u, 12u, 11u, 11u, 11u, 13u, 11u, 13u, 12u, 12u, 13u, 15u, 12u, 14u, 13u,
    13u, 255u, 16u, 13u, 15u, 14u, 14u, 16u, 255u, 14u, 16u, 15u, 15u, 16u, 255u, 15u,
};

__attribute__((used, section(".rodata.CUSTOM_Y")))
static const u8 CUSTOM_Y[96] = {
    1u, 2u, 3u, 4u, 255u, 5u, 1u, 2u, 3u, 4u, 5u, 6u, 1u, 2u, 3u, 4u,
    5u, 6u, 1u, 2u, 3u, 4u, 5u, 6u, 1u, 2u, 3u, 4u, 5u, 6u, 1u, 2u,
    3u, 4u, 5u, 255u, 1u, 2u, 3u, 4u, 5u, 255u, 1u, 2u, 3u, 4u, 5u, 255u,
    1u, 2u, 3u, 4u, 5u, 255u, 1u, 2u, 3u, 4u, 5u, 255u, 1u, 2u, 3u, 4u,
    5u, 6u, 1u, 2u, 3u, 4u, 5u, 6u, 1u, 2u, 3u, 4u, 5u, 6u, 1u, 2u,
    3u, 255u, 6u, 6u, 1u, 2u, 3u, 2u, 255u, 6u, 1u, 2u, 3u, 3u, 255u, 6u,
};



typedef struct { u8 r, g, b; } rgb;

static u32 isqrt32(u32 n) {
    u32 result = 0;
    if (n == 0u) return 0u;
    u32 bit = 1u << ((31u - (u32)__builtin_clz(n)) & ~1u);
    while (bit != 0u) {
        if (n >= result + bit) {
            n -= result + bit;
            result = (result >> 1) + bit;
        } else {
            result >>= 1;
        }
        bit >>= 2;
    }
    return result;
}

static u32 distance_q8(u32 a, u32 b) {
    int dx = (int)CUSTOM_X[a] - (int)CUSTOM_X[b];
    int dy = (int)CUSTOM_Y[a] - (int)CUSTOM_Y[b];
    /* Native coordinates are whole key pitches; convert Euclidean distance to Q8. */
    return isqrt32(((u32)(dx * dx + dy * dy)) << 16);
}

__attribute__((noinline, section(".text.custom_smooth")))
static u8 smooth_fade(u32 local_ms, u32 duration_ms) {
    if (local_ms >= duration_ms) return 0;
    u32 t = (local_ms * 255u) / duration_ms;
    u32 t2 = (t * t) / 255u;
    u32 s = (t2 * (765u - 2u * t)) / 255u;
    return (u8)(255u - s);
}

__attribute__((noinline, section(".text.custom_color")))
static rgb event_color(u32 mode, u32 slot, u32 start) {
    rgb c;
    if (mode == 4u || mode == 9u || mode == 10u) {
        u32 hue = ((start >> 4) + slot * 5u) % 7u;
        c.r = RAINBOW[hue * 3u];
        c.g = RAINBOW[hue * 3u + 1u];
        c.b = RAINBOW[hue * 3u + 2u];
    } else {
        /* Profile stores a palette index per effect; 8 means rainbow.
           Solid custom slots fall back to palette entry 0 in that case. */
        u32 color_slot = PROFILE[0x21u + mode];
        if (color_slot >= 8u) color_slot = 0u;
        const vu8 *m = PROFILE + color_slot;
        c.r = m[0x36u];
        c.g = m[0x3eu];
        c.b = m[0x46u];
    }
    return c;
}

static void store_pixel(u32 pixel, rgb c) {
    RGB_FRAME[0x120u + pixel] = c.r;
    RGB_FRAME[0x180u + pixel] = c.g;
    RGB_FRAME[0x1e0u + pixel] = c.b;
}

static u8 mix(u8 bg, u8 fg, u32 alpha) {
    int delta = (int)fg - (int)bg;
    return (u8)((int)bg + (delta * (int)alpha) / 255);
}

__attribute__((noinline, section(".text.custom_drop")))
static u32 drop_alpha(u32 ring, u32 t) {
    if (ring > DROP_MAX_RING || t < ring * 65u) return 0;
    u32 local = t - ring * 65u;
    if (local < 40u) return smooth_fade(40u - local, 40u);
    if (local < 45u) return 255u;
    return smooth_fade(local - 45u, 660u);
}

__attribute__((noinline, section(".text.custom_wave")))
static u32 wave_alpha(u32 dist, u32 t) {
    u32 radius = (t * 256u) / 125u;
    u32 diff = dist > radius ? dist - radius : radius - dist;
    /* Five key pitches plus a half-key soft edge on either side. */
    if (diff >= 768u) return 0;
    u32 w = 255u - (diff * 255u) / 768u;
    u32 w2 = (w * w) / 255u;
    return (w2 * (765u - 2u * w)) / 255u;
}

__attribute__((noinline, section(".text.custom_constellation")))
static u32 constellation_alpha(u32 p, u32 center, u32 ring, u32 slot, u32 t) {
    if (ring > 5u) return 0;
    if (ring != 0u && ((p * 13u + center * 7u + slot) % 5u) != 0u) return 0;
    u32 delay = ring == 0u ? 0u : ring * 105u + (p & 3u) * 40u;
    if (t < delay) return 0;
    u32 age = t - delay;
    u32 a = ring == 0u ? 255u : 210u - ring * 24u;
    return (a * smooth_fade(age, 900u)) / 255u;
}

static u32 custom_mode(u32 mode) {
    return mode == 4u || mode == 8u || mode == 9u || mode == 10u ||
           mode == 11u || mode == 12u;
}

__attribute__((noinline, section(".text.custom_draw")))
static void draw_event(u32 mode, u32 slot, u32 center, u32 elapsed,
                       u32 speed_den, rgb ink) {
    /* Scale time about the raw-speed-2 midpoint (3*2 + base 2 = 8). */
    u32 t = (elapsed * 8u) / speed_den;
    for (u32 p = 0; p < EVENT_COUNT; ++p) {
        u32 pixel = LED_MAP[p];
        if (pixel == 0xffu || pixel >= PIXEL_COUNT ||
            CUSTOM_X[pixel] == 0xffu || CUSTOM_Y[pixel] == 0xffu)
            continue;
        u32 dist = distance_q8(pixel, center);
        u32 alpha;
        u32 ring = (dist + 128u) >> 8;
        if (mode == 12u || mode == 9u) alpha = drop_alpha(ring, t);
        else if (mode == 8u || mode == 4u) alpha = wave_alpha(dist, t);
        else alpha = constellation_alpha(pixel, center, ring, slot, t);
        if (alpha != 0u) {
            rgb base = {RGB_FRAME[0x120u + pixel],
                        RGB_FRAME[0x180u + pixel],
                        RGB_FRAME[0x1e0u + pixel]};
            base.r = mix(base.r, ink.r, alpha);
            base.g = mix(base.g, ink.g, alpha);
            base.b = mix(base.b, ink.b, alpha);
            store_pixel(pixel, base);
        }
    }
}

__attribute__((used, noinline, section(".text.custom_input")))
void custom_input_event(u32 row, u32 col, u32 center) {
    u32 slot = row * 6u + col;
    if (slot >= PIXEL_COUNT) return;
    if (custom_mode(MODE_ID)) {
        /* RGB pixels are matrix slots. The stock argument is a geometry ID. */
        center = slot;
        if (CUSTOM_X[center] == 0xffu) return;
        for (slot = 0; slot < EVENT_COUNT; ++slot)
            if ((START_HI[slot] & 0x80u) == 0) break;
        if (slot == EVENT_COUNT) return;
        u32 now = MS_TICK & 0x7fffu;
        KEY_CENTER[slot] = (u8)center;
        START_LO[slot] = (u8)now;
        START_HI[slot] = (u8)(0x80u | (now >> 8));
    } else {
        KEY_CENTER[slot] = (u8)center;
        START_LO[slot] = 0x11u;
        START_HI[slot] = 0x14u;
    }
}

__attribute__((used, noinline, section(".text.custom_release")))
void custom_key_release(u32 row, u32 col) {
    u32 slot = row * 6u + col;
    if (slot >= EVENT_COUNT || custom_mode(MODE_ID)) return;
    KEY_CENTER[slot] = 0x13u;
}

__attribute__((used, noinline, section(".text.custom_frame")))
void custom_effect_frame(void) {
    u32 mode = MODE_ID;
    if (!custom_mode(mode)) return;

    /* Neutral background for all valid keyboard LEDs, once per frame. */
    for (u32 p = 0; p < EVENT_COUNT; ++p) {
        u32 pixel = LED_MAP[p];
        if (pixel == 0xffu) continue;
        rgb bg = {BACKGROUND_LEVEL, BACKGROUND_LEVEL, BACKGROUND_LEVEL};
        store_pixel(pixel, bg);
    }

    u32 speed = MODE_SPEED[mode];
    if (speed > 5u) speed = 5u;
    u32 speed_den = speed * 3u + 2u;
    u32 now = MS_TICK & 0x7fffu;
    for (u32 slot = 0; slot < EVENT_COUNT; ++slot) {
        u32 hi = START_HI[slot];
        if ((hi & 0x80u) == 0) continue;
        u32 start = START_LO[slot] | ((hi & 0x7fu) << 8);
        u32 elapsed = (now - start) & 0x7fffu;
        u32 lifetime_ref = (mode == 8u || mode == 4u) ? 3000u :
                           ((mode == 9u || mode == 12u) ?
                            DROP_MAX_RING * 65u + 45u + 660u : 1545u);
        u32 lifetime = (lifetime_ref * speed_den + 7u) / 8u;
        if (elapsed >= lifetime) {
            START_HI[slot] = 0;
            continue;
        }
        u32 center = KEY_CENTER[slot];
        if (center >= PIXEL_COUNT || CUSTOM_X[center] == 0xffu ||
            CUSTOM_Y[center] == 0xffu) {
            START_HI[slot] = 0;
            continue;
        }
        rgb ink = event_color(mode, slot, start);
        draw_event(mode, slot, center, elapsed, speed_den, ink);
    }
}
