/* Just enough of the Pico SDK to run ../rp2350/src/main.c and bus.c on a PC. The board behind it is ../sim_board.c. */
#ifndef FAKE_H
#define FAKE_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
typedef unsigned uint;
enum { GPIO_OUT = 1, GPIO_FUNC_I2C, GPIO_FUNC_SPI, GPIO_FUNC_UART, GPIO_IRQ_EDGE_FALL = 4, clk_sys = 0, PIO_FIFO_JOIN_TX = 1 };
#define i2c0 0
#define spi0 0
#define uart1 1
#define tight_loop_contents() ((void)0)
#define count_of(a) (sizeof(a) / sizeof *(a))

/* the board */
void gpio_put(uint pin, bool level);
bool gpio_get(uint pin);
uint32_t time_us_32(void);
void busy_wait_us(uint32_t us);
uint16_t adc_read(void);
void adc_select_input(uint n);
int spi_write_read_blocking(int bus, const uint8_t *out, uint8_t *in, size_t n);
int i2c_write_timeout_us(int bus, uint8_t address, const uint8_t *data, size_t n, bool nostop, uint us);
bool uart_is_readable(int port);
char uart_getc(int port);
void watchdog_update(void);
void dma_channel_set_read_addr(uint channel, const void *data, bool start);
void gpio_set_irq_enabled_with_callback(uint pin, uint32_t events, bool on, void (*callback)(uint, uint32_t));
static inline void gpio_put_masked(uint32_t mask, uint32_t value) { for (uint i = 0; i < 32; i++) if (mask >> i & 1) gpio_put(i, value >> i & 1); }

/* set-up calls with nothing to simulate */
static inline void gpio_init(uint p) { (void)p; }
static inline void gpio_set_dir(uint p, bool d) { (void)p; (void)d; }
static inline void gpio_pull_up(uint p) { (void)p; }
static inline void gpio_disable_pulls(uint p) { (void)p; }
static inline void gpio_set_function(uint p, int f) { (void)p; (void)f; }
static inline void adc_init(void) {}
static inline void adc_gpio_init(uint p) { (void)p; }
static inline void spi_init(int b, uint hz) { (void)b; (void)hz; }
static inline void i2c_init(int b, uint hz) { (void)b; (void)hz; }
static inline void uart_init(int b, uint hz) { (void)b; (void)hz; }
static inline void watchdog_enable(uint ms, bool d) { (void)ms; (void)d; }
static inline uint32_t clock_get_hz(int c) { (void)c; return 150000000; }
static inline uint32_t save_and_disable_interrupts(void) { return 0; }
static inline void restore_interrupts(uint32_t s) { (void)s; }

typedef struct { uint32_t txf[4]; } fake_pio_t;
typedef int pio_sm_config, dma_channel_config;
static fake_pio_t fake_pio;
static const int lights_program;
#define pio0 (&fake_pio)
#define pio_claim_unused_sm(p, r) 0
#define pio_add_program(p, x) ((void)(x), 0)
#define lights_program_get_default_config(at) 0
#define sm_config_set_sideset_pins(c, p) ((void)(c))
#define sm_config_set_out_shift(c, a, b, n) ((void)(c))
#define sm_config_set_fifo_join(c, j) ((void)(c))
#define sm_config_set_clkdiv(c, d) ((void)(c))
#define pio_gpio_init(p, n) ((void)0)
#define pio_sm_set_consecutive_pindirs(p, s, n, c, o) ((void)0)
#define pio_sm_init(p, s, a, c) ((void)0)
#define pio_sm_set_enabled(p, s, e) ((void)0)
#define pio_set_gpio_base(p, b) ((void)0)
#define pio_get_dreq(p, s, t) 0
#define dma_claim_unused_channel(r) 0
#define dma_channel_get_default_config(c) 0
#define channel_config_set_dreq(d, q) ((void)(d))
#define dma_channel_configure(c, d, w, r, n, s) ((void)(w))
#define dma_channel_is_busy(c) false
#endif
