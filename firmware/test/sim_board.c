/* Runs the RP2350 program against a simulated board: power supply, I2C chips, knobs, buttons, MIDI. The sound chip is simulated
 * down to its pins only: behind them run the real core/chip.c and core/engine.c. */
#include <setjmp.h>
#include <string.h>
#include "fake.h"
#include "chip.h"
#include "chips.h"
#include "cv.h"
#include "lcd.h"
#include "test.h"

int firmware_main(void);

static jmp_buf done;
static uint32_t now, booted;
static bool pin[48], cable = true, chip_up, closed[CHAIN_BITS], codec_ok = true, volume_ok = true;
static uint16_t knob[KNOB_BOARDS][KNOB_CHANNELS];
static uint adc;
static int shift, codec_writes, volume_code = -1, pitch_code = -1, notes_on, notes_off, note, chip_starts, bad_unmute;
static chip_t chip;
static engine_t engine;
static float loud[VOICES];                      /* highest level of each voice since last asked */
static int32_t param[256];
static uint8_t midi[64];
static int midi_n, midi_i;
static uint32_t lights[16];
static char screen[LCD_LINES][TEXT_COLS + 1];
static void (*clock_irq)(uint, uint32_t);

void lcd_start(void) {}
void lcd_text(int line, const char *text) { memcpy(screen[line], text, strlen(text) + 1); }
uint32_t time_us_32(void) { return ++now; }
void busy_wait_us(uint32_t us) { now += us; }
void adc_select_input(uint n) { adc = n; }
uint16_t adc_read(void) { now += 2; return knob[adc][pin[PIN_S0] | pin[PIN_S1] << 1 | pin[PIN_S2] << 2 | pin[PIN_S3] << 3]; }
void dma_channel_set_read_addr(uint c, const void *data, bool start) { (void)c; (void)start; memcpy(lights, data, sizeof lights); }
void gpio_set_irq_enabled_with_callback(uint p, uint32_t e, bool on, void (*f)(uint, uint32_t)) { CHECK(p == PIN_CLKIN && e == GPIO_IRQ_EDGE_FALL && on); clock_irq = f; }
bool uart_is_readable(int port) { (void)port; return midi_i < midi_n; }
char uart_getc(int port) { (void)port; return (char)midi[midi_i++]; }

void gpio_put(uint p, bool level) {
    if (p == PIN_LATCH && !level) shift = 0;
    if (p == PIN_CLK && level && !pin[p]) shift++;
    if (p == PIN_CODEC_RST && !level) codec_writes = 0;
    if (p == PIN_UNMUTE && level && (codec_writes < CODEC_SETUP_COUNT + 1 || volume_code < 0 || !pin[PIN_PGOOD])) bad_unmute++;
    pin[p] = level;
}
bool gpio_get(uint p) { return p == PIN_SDATA ? shift >= CHAIN_BITS || !closed[shift] : pin[p]; }

int i2c_write_timeout_us(int bus, uint8_t a, const uint8_t *d, size_t n, bool ns, uint us) {
    (void)bus; (void)ns; (void)us;
    now += 25 * (uint32_t)n;
    if (a == I2C_CODEC) { if (!pin[PIN_CODEC_RST] || !codec_ok) return -1; codec_writes++; return (int)n; }
    if (a == I2C_VOLUME) { if (!volume_ok) return -1; CHECK(n == 6); volume_code = d[1] << 8 | d[2]; return (int)n; }
    if (a == I2C_PITCH_CV) { if (d[0] == 8) pitch_code = d[1] << 8 | d[2]; return (int)n; }
    if (a == I2C_MUX) { CHECK(d[0] == 0); return (int)n; }
    CHECK(!"unknown I2C address");
    return -1;
}

int spi_write_read_blocking(int bus, const uint8_t *out, uint8_t *in, size_t n) {
    (void)bus;
    now += 52;
    CHECK(!pin[PIN_LNK_CS] && n == LINK_BYTES);
    if (!cable || !chip_up) { memset(in, 0xFF, n); return (int)n; }
    msg_t m[CHIP_MSGS];
    chip_reply(&chip, in);
    int k = chip_receive(&chip, out, m);
    for (int i = 0; i < k; i++) {
        engine_message(&engine, m[i]);
        if (m[i].type == MSG_PARAM) param[m[i].index] = m[i].value;
        if (m[i].type == MSG_NOTE_ON) { notes_on++; note = m[i].value >> 8; }
        if (m[i].type == MSG_NOTE_OFF) notes_off++;
    }
    return (int)n;
}

static void start_chip(void) { chip_init(&chip); chip_clocks(&chip, true); engine_init(&engine, 48000); }

static void run_chip(void) {                     /* one millisecond of sound */
    static float in[SOUND_IN][BLOCK], out[SOUND_OUT][BLOCK];
    static int32_t slots[BLOCK][SLOTS];
    static cv_t cv[VOICES];
    msg_t m[1];
    if (chip_idle(&chip, 1, m)) engine_message(&engine, m[0]);
    for (int b = 0; b < 3; b++) {
        engine_block(&engine, in, out, cv);
        sound_to_slots(out, slots);
        for (int i = 0; i < BLOCK; i++) for (int s = 0; s < SLOTS; s++) loud[s / 2] = fmaxf(loud[s / 2], fabsf((float)slots[i][s] / 2147483648.0f));
    }
}

static int sounding(void) { int n = 0; for (int v = 0; v < VOICES; v++) { n += loud[v] > 0.01f; loud[v] = 0; } return n; }

static void forget(void) { for (int i = 0; i < 256; i++) param[i] = -1; }
static int known(void) { int c = 0; for (int i = 0; i < 256; i++) c += param[i] >= 0; return c; }
static void send(uint8_t a, uint8_t b, uint8_t c) { midi_n = midi_i = 0; midi[midi_n++] = a; midi[midi_n++] = b; midi[midi_n++] = c; }
static void button(int b, bool down) { for (int i = 0; i < CHAIN_BITS; i++) if (chain_map[i] == b) closed[i] = down; }

/* what the board designs say: no chip on the main bus may share an address with one behind the mux */
static void addresses(void) {
    static const int bus[] = {I2C_CODEC, I2C_PITCH_CV, I2C_VOLUME, I2C_MUX}, card[] = {I2C_CARD_TEMP, I2C_CARD_EEPROM};
    for (int i = 0; i < 4; i++) for (int j = 0; j < 2; j++) CHECK(bus[i] != card[j]);
    EQ(I2C_PITCH_CV, 0x4A);
}

/* called once per turn of the main loop */
void watchdog_update(void) {
    static uint32_t ms;
    if (pin[PIN_X_RESET]) { chip_up = false; booted = now; }
    else if (!chip_up && now - booted > 300000) { chip_up = true; chip_starts++; start_chip(); }
    if (chip_up) run_chip();

    switch (ms++) {
    case 0: CHECK(pin[PIN_X_RESET] && !pin[PIN_UNMUTE] && !pin[PIN_CODEC_RST] && !pin[PIN_USB_EN]); break;
    case 400: CHECK(pin[PIN_X_RESET]); CHECK(strstr(screen[TEXT_LINES], "Waiting")); pin[PIN_PGOOD] = true; volume_ok = false; break;       /* +-12 V arrives; volume chip silent at first */
    case 2500: CHECK(!pin[PIN_UNMUTE]); CHECK(chip_starts == 1); volume_ok = true; break;
    case 4000: CHECK(pin[PIN_UNMUTE]); CHECK(known() == TRACKS * P_COUNT); EQ(param[P_F1_CUTOFF], 65535); EQ(param[192 + P_F1_CUTOFF], 65535); EQ(param[P_A_COARSE], 0); NEAR(param[P_LFO2_DEPTH], 32768, 300);
        EQ(volume_code, 4095); CHECK(strstr(screen[0], "T1")); CHECK(!strncmp(screen[TEXT_LINES], "", 1)); knob[2][7] = 4080; NEAR(pitch_code, 21845, 1); break;
    case 4300: EQ(volume_code, 0); EQ(sounding(), 0); send(0x90, 72, 100); break;
    case 4310: EQ(notes_on, 1); EQ(sounding(), 1); EQ(note, 72); CHECK(pin[PIN_GATE]); NEAR(pitch_code, 26214, 1); send(0x80, 72, 0); break;
    case 4320: EQ(notes_off, 1); CHECK(!pin[PIN_GATE]); button(BTN_STEP_1, true); break;
    case 4340: button(BTN_STEP_1, false); break;
    case 4400: CHECK(lights[STEP_LED(0)] > lights[STEP_LED(1)]); CHECK((lights[0] & 0xFF) == 0); button(BTN_PLAY, true); break;
    case 4450: EQ(notes_on, 2); CHECK(pin[PIN_CLKOUT]); button(BTN_PLAY, false); button(BTN_STOP, true); break;
    case 4500: CHECK(!pin[PIN_CLKOUT]); button(BTN_STOP, false); pin[PIN_SUSTAIN] = !pin[PIN_SUSTAIN]; break;     /* pedal down, whichever way round it is wired */
    case 4520: notes_off = 0; send(0x90, 60, 100); break;
    case 4530: send(0x80, 60, 0); break;
    case 4540: EQ(notes_off, 0); pin[PIN_SUSTAIN] = !pin[PIN_SUSTAIN]; break;
    case 4560: EQ(notes_off, 1); send(0xFA, 0, 0); midi_n = 1; notes_on = 0; break;
    case 4570: EQ(notes_on, 0); clock_irq(PIN_CLKIN, GPIO_IRQ_EDGE_FALL); break;                /* waits for the outside clock, then starts */
    case 4600: EQ(notes_on, 1); send(0xFC, 0, 0); midi_n = 1; break;
    case 4620: notes_on = 0; link_send(&chip.link, MSG_USB_MIDI, 0x91, 64 << 8 | 90); break;         /* a key from the computer */
    case 4640: EQ(notes_on, 1); EQ(note, 64); break;
    case 4700: cable = false; break;                                                           /* link cable breaks with a key down: silence, then all comes back by itself */
    case 5400: { int held = 0; for (int v = 0; v < VOICES; v++) held += engine.v[v].env[0].stage == ENV_ATTACK || engine.v[v].env[0].stage == ENV_DECAY; EQ(held, 0); }
        CHECK(!pin[PIN_UNMUTE]); CHECK(!pin[PIN_X_RESET]); forget(); cable = true; break;
    case 6500: CHECK(pin[PIN_UNMUTE]); EQ(chip_starts, 1); EQ(known(), TRACKS * P_COUNT); break;
    case 6600: forget(); start_chip(); break;      /* sound chip restarts faster than the link can notice */
    case 8000: CHECK(pin[PIN_UNMUTE]); EQ(known(), TRACKS * P_COUNT); chip_up = false; booted = now + 60000000; forget(); break;      /* and one that hangs is reset */
    case 14000: CHECK(pin[PIN_UNMUTE]); EQ(chip_starts, 2); EQ(known(), TRACKS * P_COUNT); break;
    case 14100: pin[PIN_PGOOD] = false; break;
    case 14102: CHECK(!pin[PIN_UNMUTE]); CHECK(pin[PIN_X_RESET]); break;
    case 14200: pin[PIN_PGOOD] = true; codec_ok = false; break;
    case 17000: CHECK(!pin[PIN_UNMUTE]); CHECK(strstr(screen[TEXT_LINES], "Codec")); codec_ok = true; break;
    case 18000: CHECK(pin[PIN_UNMUTE]); EQ(bad_unmute, 0); CHECK(now < 18400000); longjmp(done, 1);      /* kept up with one turn per millisecond */
    }
}

int main(void) {
    addresses();
    forget();
    pin[PIN_SUSTAIN] = true;                     /* a pedal that is closed at rest */
    for (int b = 0; b < KNOB_BOARDS; b++) for (int c = 0; c < KNOB_CHANNELS; c++) knob[b][c] = c == KNOB_CH_ZERO ? 20 : c == KNOB_CH_FULL ? 4080 : 2050;
    for (int b = 0; b < KNOB_BOARDS; b++) for (int c = 0; c < KNOB_CHANNELS; c++) { if (knob_map[b][c] == P_F1_CUTOFF) knob[b][c] = 4080; if (knob_map[b][c] == P_A_COARSE || knob_map[b][c] == P_VOLUME) knob[b][c] = 20; }
    if (!setjmp(done)) firmware_main();
    return DONE();
}
