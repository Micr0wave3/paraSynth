/* Panel, sequencer and MIDI. Once a millisecond core 0 reads the panel, exchanges a frame with the sound chip and runs
 * the shared code in ../core; core 1 only draws the screen. */
#include <math.h>
#include "app.h"
#include "bus.h"
#include "chips.h"
#include "hardware/adc.h"
#include "hardware/clocks.h"
#include "hardware/dma.h"
#include "hardware/pio.h"
#include "hardware/spi.h"
#include "hardware/sync.h"
#include "hardware/uart.h"
#include "hardware/watchdog.h"
#include "lcd.h"
#include "panel.pio.h"
#include "pico/stdlib.h"
#include "power.h"

#define LINK_HZ 10000000
#define KNOB_SCAN (KNOB_CH_FULL + 1)             /* multiplexer channels in use */

static app_t app;
static link_t link;
static panel_t panel;
static power_t power;
static power_in_t health;
static volatile uint32_t clock_pulses;
static int lights_dma;

static void output(uint pin, bool level) {
    gpio_init(pin);
    gpio_put(pin, level);
    gpio_set_dir(pin, GPIO_OUT);
}

static void input(uint pin) { gpio_init(pin); gpio_pull_up(pin); }

static void on_clock(uint pin, uint32_t events) { clock_pulses++; }

/* ---- step lights */
static void lights_init(void) {
    uint sm = (uint)pio_claim_unused_sm(pio0, true), at = (uint)pio_add_program(pio0, &lights_program);
    pio_sm_config c = lights_program_get_default_config(at);
    sm_config_set_sideset_pins(&c, PIN_LED_3V);
    sm_config_set_out_shift(&c, false, true, 24);
    sm_config_set_fifo_join(&c, PIO_FIFO_JOIN_TX);
    sm_config_set_clkdiv(&c, (float)clock_get_hz(clk_sys) / 10e6f);
    pio_gpio_init(pio0, PIN_LED_3V);
    pio_sm_set_consecutive_pindirs(pio0, sm, PIN_LED_3V, 1, true);
    pio_sm_init(pio0, sm, at, &c);
    pio_sm_set_enabled(pio0, sm, true);
    lights_dma = dma_claim_unused_channel(true);
    dma_channel_config d = dma_channel_get_default_config((uint)lights_dma);
    channel_config_set_dreq(&d, pio_get_dreq(pio0, sm, true));
    dma_channel_configure((uint)lights_dma, &d, &pio0->txf[sm], NULL, 16, false);
}

static void lights_show(void) {
    static uint32_t data[16];
    uint8_t rgb[16][3];
    if (dma_channel_is_busy((uint)lights_dma)) return;
    app_lights(&app, rgb);
    for (int s = 0; s < 16; s++) data[STEP_LED(s)] = (uint32_t)rgb[s][1] << 24 | (uint32_t)rgb[s][0] << 16 | (uint32_t)rgb[s][2] << 8;
    dma_channel_set_read_addr((uint)lights_dma, data, true);
}

/* ---- buttons, encoders, knobs */
static void read_chain(void) {
    uint8_t bits[CHAIN_BYTES] = {0};
    panel_event_t ev[PANEL_MAX_EVENTS];
    gpio_put(PIN_LATCH, 0);
    busy_wait_us(1);
    gpio_put(PIN_LATCH, 1);
    for (int i = 0; i < CHAIN_BITS; i++) {
        busy_wait_us(1);
        bits[i / 8] |= (uint8_t)(gpio_get(PIN_SDATA) << (7 - i % 8));
        gpio_put(PIN_CLK, 1);
        busy_wait_us(1);
        gpio_put(PIN_CLK, 0);
    }
    int n = panel_chain(&panel, bits, ev);
    for (int i = 0; i < n; i++) app_panel(&app, &ev[i]);
}

static void read_knobs(void) {
    static int channel;                          /* chosen a millisecond ago, so it has settled */
    for (int board = 0; board < KNOB_BOARDS; board++) {
        panel_event_t ev;
        uint32_t sum = 0;
        adc_select_input((uint)board);
        for (int i = 0; i < 8; i++) sum += adc_read();
        if (panel_knob(&panel, board, channel, (uint16_t)(sum / 8), &ev)) app_panel(&app, &ev);
    }
    channel = (channel + 1) % KNOB_SCAN;
    gpio_put_masked(0xFu << PIN_S0, (uint32_t)channel << PIN_S0);
}

static void read_sustain(void) {
    static int released = -1, state, change;     /* pedals come in both polarities: whatever it reads at power-up is "up" */
    int now = gpio_get(PIN_SUSTAIN);
    if (released < 0) released = state = now;
    change = now == state ? 0 : change + 1;
    if (change < DEBOUNCE_SCANS) return;
    state = now;
    change = 0;
    app_sustain(&app, state != released);
}

/* ---- sound chip */
static void exchange(void) {
    static bool alive;
    uint8_t out[LINK_BYTES], in[LINK_BYTES];
    msg_t m[LINK_MSGS];
    link_build(&link, out);
    gpio_put(PIN_LNK_CS, 0);
    busy_wait_us(2);
    spi_write_read_blocking(spi0, out, in, LINK_BYTES);
    gpio_put(PIN_LNK_CS, 1);
    int n = link_receive(&link, in, m);
    health.link_alive = link_alive(&link);
    if (link.peer_restarted) health.clocks_ok = false;       /* it will say so again; after a mere break in the cable it would not */
    if (link.peer_restarted || (health.link_alive && !alive)) app_resend(&app);
    link.peer_restarted = false;
    alive = health.link_alive;
    for (int i = 0; i < n; i++) {
        if (m[i].type == MSG_CLOCKS_OK) health.clocks_ok = m[i].value != 0;
        if (m[i].type == MSG_USB_MIDI) app_midi(&app, (midi_msg_t){m[i].index, (uint8_t)(m[i].value >> 8), (uint8_t)m[i].value});
    }
}

static void run_power(int ms) {
    static float volume = NAN;                   /* what the volume chip was last told */
    health.power_good = gpio_get(PIN_PGOOD);
    power_step(&power, &health, ms);
    gpio_put(PIN_UNMUTE, power.unmute);          /* first, so the relays close before anything behind them changes */
    gpio_put(PIN_X_RESET, power.chip_reset);
    gpio_put(PIN_CODEC_RST, power.codec_run);
    if (!power.codec_run) health.codec_set = false;
    if (power.set_codec) health.codec_set = bus_codec_setup();
    if (!health.power_good) health.volume_set = false;
    else if (power.set_volume || !(fabsf(app.volume_db - volume) < 0.05f)) {
        volume = app.volume_db;
        health.volume_set = bus_volume(volume);
    }
}

static void run_cv(uint32_t now) {
    static float sent = NAN;
    static bool ready;
    static uint32_t retry;
    gpio_put(PIN_GATE, app.gate);
    gpio_put(PIN_CLKOUT, app.clock_out);
    if (app.pitch_cv == sent || (int32_t)(now - retry) < 0) return;
    if (!ready) ready = bus_pitch_setup();
    if (ready) ready = bus_pitch(app.pitch_cv);
    if (ready) sent = app.pitch_cv; else retry = now + 100000;
}

static void init(void) {
    output(PIN_UNMUTE, 0);
    output(PIN_X_RESET, 1);
    output(PIN_CODEC_RST, 0);
    output(PIN_USB_EN, 0);
    output(PIN_GATE, 0);
    output(PIN_CLKOUT, 0);
    output(PIN_CLK, 0);
    output(PIN_LATCH, 1);
    output(PIN_LNK_CS, 1);
    for (uint i = 0; i < 4; i++) output(PIN_S0 + i, 0);
    input(PIN_SDATA);
    input(PIN_SUSTAIN);
    input(PIN_CLKIN);
    gpio_init(PIN_PGOOD);
    gpio_disable_pulls(PIN_PGOOD);               /* the power board has its own; the chip's pull-down is on after reset */

    spi_init(spi0, LINK_HZ);
    gpio_set_function(PIN_LNK_MISO, GPIO_FUNC_SPI);
    gpio_set_function(PIN_LNK_SCK, GPIO_FUNC_SPI);
    gpio_set_function(PIN_LNK_MOSI, GPIO_FUNC_SPI);
    gpio_pull_up(PIN_LNK_MISO);

    uart_init(uart1, 31250);
    gpio_set_function(PIN_MIDI_TX, GPIO_FUNC_UART);
    gpio_set_function(PIN_MIDI_RX, GPIO_FUNC_UART);
    gpio_pull_up(PIN_MIDI_RX);

    adc_init();
    for (uint i = 0; i < KNOB_BOARDS; i++) adc_gpio_init(PIN_AI0 + i);

    bus_init();
    pio_set_gpio_base(pio0, 16);                 /* the lights and the screen are on GPIO 31 to 39 */
    lights_init();
    link_init(&link);
    app_init(&app, &link);
    panel_init(&panel);
    power_init(&power);
    lcd_start();
    gpio_set_irq_enabled_with_callback(PIN_CLKIN, GPIO_IRQ_EDGE_FALL, true, on_clock);      /* the socket's transistor inverts */
}

int main(void) {
    static midi_t midi_in;
    init();
    watchdog_enable(500, true);                  /* a restart drops UNMUTE, which grounds the outputs */
    uint32_t last = time_us_32(), next = last;
    for (uint32_t turn = 0;; turn++) {
        while ((int32_t)(time_us_32() - next) < 0) tight_loop_contents();
        uint32_t now = time_us_32(), us = now - last;
        last = now;
        next += 1000;
        if ((int32_t)(now - next) > 10000) next = now;       /* after a long delay carry on from here, do not race to catch up */
        watchdog_update();

        midi_msg_t m;
        while (uart_is_readable(uart1)) if (midi_byte(&midi_in, uart_getc(uart1), &m)) app_midi(&app, m);
        uint32_t irq = save_and_disable_interrupts(), pulses = clock_pulses;
        clock_pulses = 0;
        restore_interrupts(irq);
        while (pulses--) app_clock_in(&app);
        read_chain();
        read_knobs();
        read_sustain();
        app_run(&app, us);
        run_power((int)((us + 500) / 1000));
        run_cv(now);
        if (!power.chip_reset) exchange();

        if (turn % 20 == 0) lights_show();
        if (turn % 10 == 5) {                    /* one line of the screen at a time */
            static int line;
            char text[TEXT_COLS + 1];
            if (line < TEXT_LINES) app_text(&app, line, text);
            lcd_text(line, line < TEXT_LINES ? text : power.state == PW_ON ? "" : power_text(&power));
            line = (line + 1) % LCD_LINES;
        }
    }
}
