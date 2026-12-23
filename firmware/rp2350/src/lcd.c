#include "lcd.h"
#include <string.h>
#include "font.h"
#include "hardware/clocks.h"
#include "hardware/pio.h"
#include "panel.pio.h"
#include "pico/multicore.h"
#include "pico/stdlib.h"
#include "pico/sync.h"

#define DIRECTION 0x28           /* landscape, header on the right; 0xE8 if the first screen shows it upside down */
#define BIT_HZ 18750000
#define SCALE 2
#define CELL_W (6 * SCALE)
#define CELL_H (8 * SCALE)

static const struct { uint16_t y, colour; } row[LCD_LINES] = {{12, 0xFFFF}, {70, 0xFD20}, {96, 0x7BEF}, {150, 0xFFFF}, {212, 0x7BEF}};
static char wanted[LCD_LINES][TEXT_COLS + 1];
static critical_section_t lock;
static uint sm;

void lcd_text(int line, const char *text) {
    char padded[TEXT_COLS + 1];
    size_t n = strnlen(text, TEXT_COLS);
    memset(padded, ' ', TEXT_COLS);
    memcpy(padded, text, n);
    padded[TEXT_COLS] = 0;
    critical_section_enter_blocking(&lock);
    memcpy(wanted[line], padded, sizeof padded);
    critical_section_exit(&lock);
}

static void byte(uint8_t b) {
    while (pio_sm_is_tx_fifo_full(pio0, sm)) tight_loop_contents();
    *(volatile uint8_t *)&pio0->txf[sm] = b;     /* a byte write fills all four lanes, so the top one is right */
}

static void drain(void) {                        /* until the last bit has left */
    uint32_t stalled = 1u << (PIO_FDEBUG_TXSTALL_LSB + sm);
    pio0->fdebug = stalled;
    while (!(pio0->fdebug & stalled)) tight_loop_contents();
}

static void command(uint8_t c, const uint8_t *data, int n) {
    drain();
    gpio_put(PIN_LCD_DC, 0);
    byte(c);
    drain();
    gpio_put(PIN_LCD_DC, 1);
    while (n--) byte(*data++);
}

static void window(int x, int y, int w, int h) {
    int r = x + w - 1, b = y + h - 1;
    command(0x2A, (uint8_t[]){(uint8_t)(x >> 8), (uint8_t)x, (uint8_t)(r >> 8), (uint8_t)r}, 4);
    command(0x2B, (uint8_t[]){(uint8_t)(y >> 8), (uint8_t)y, (uint8_t)(b >> 8), (uint8_t)b}, 4);
    command(0x2C, NULL, 0);
}

static void letter(int line, int col, char c) {
    window(4 + col * CELL_W, row[line].y, CELL_W, CELL_H);
    for (int y = 0; y < CELL_H; y++) for (int x = 0; x < CELL_W; x++) {
        uint16_t p = font_pixel(c, x / SCALE, y / SCALE) ? row[line].colour : 0;
        byte((uint8_t)(p >> 8));
        byte((uint8_t)p);
    }
}

static void core1(void) {
    static char shown[LCD_LINES][TEXT_COLS];     /* zeros: nothing drawn yet */
    gpio_put(PIN_LCD_RST, 0);
    sleep_ms(10);
    gpio_put(PIN_LCD_RST, 1);
    sleep_ms(120);
    gpio_put(PIN_LCD_CS, 0);
    command(0x11, NULL, 0);                      /* wake */
    drain();
    sleep_ms(120);
    command(0x3A, (uint8_t[]){0x55}, 1);         /* 16 bits per pixel */
    command(0x36, (uint8_t[]){DIRECTION}, 1);
    window(0, 0, 320, 240);
    for (int i = 0; i < 320 * 240 * 2; i++) byte(0);
    command(0x29, NULL, 0);                      /* show */
    drain();
    gpio_put(PIN_LCD_BL, 1);
    for (;;) {
        for (int l = 0; l < LCD_LINES; l++) {
            char now[TEXT_COLS + 1];
            critical_section_enter_blocking(&lock);
            memcpy(now, wanted[l], sizeof now);
            critical_section_exit(&lock);
            for (int c = 0; c < TEXT_COLS; c++) if (now[c] != shown[l][c]) letter(l, c, shown[l][c] = now[c]);
        }
        sleep_ms(10);
    }
}

void lcd_start(void) {
    static const uint8_t outputs[] = {PIN_LCD_RST, PIN_LCD_DC, PIN_LCD_CS, PIN_LCD_BL};
    critical_section_init(&lock);
    for (int l = 0; l < LCD_LINES; l++) lcd_text(l, "");
    for (size_t i = 0; i < count_of(outputs); i++) {
        gpio_init(outputs[i]);
        gpio_put(outputs[i], outputs[i] == PIN_LCD_CS);
        gpio_set_dir(outputs[i], GPIO_OUT);
    }
    sm = (uint)pio_claim_unused_sm(pio0, true);
    uint at = (uint)pio_add_program(pio0, &lcd_program);
    pio_sm_config c = lcd_program_get_default_config(at);
    sm_config_set_out_pins(&c, PIN_LCD_MOSI, 1);
    sm_config_set_sideset_pins(&c, PIN_LCD_SCK);
    sm_config_set_out_shift(&c, false, true, 8);
    sm_config_set_fifo_join(&c, PIO_FIFO_JOIN_TX);
    sm_config_set_clkdiv(&c, (float)clock_get_hz(clk_sys) / (2 * BIT_HZ));
    pio_gpio_init(pio0, PIN_LCD_MOSI);
    pio_gpio_init(pio0, PIN_LCD_SCK);
    pio_sm_set_consecutive_pindirs(pio0, sm, PIN_LCD_SCK, 2, true);      /* clock and data are neighbours */
    pio_sm_init(pio0, sm, at, &c);
    pio_sm_set_enabled(pio0, sm, true);
    multicore_launch_core1(core1);
}
