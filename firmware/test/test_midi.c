#include "midi.h"
#include "test.h"
static midi_t m; static midi_msg_t out[16];
static int feed(const char *hex) { int n = 0; unsigned b; int used; while (sscanf(hex, "%x%n", &b, &used) == 1) { hex += used; if (midi_byte(&m, (uint8_t)b, &out[n])) n++; } return n; }
#define IS(i, s, a, b) do { EQ(out[i].status, s); EQ(out[i].d1, a); EQ(out[i].d2, b); } while (0)
int main(void) {
    EQ(feed("90 3C 64"), 1); IS(0, 0x90, 0x3C, 0x64);
    EQ(feed("40 65 43 00"), 2); IS(0, 0x90, 0x40, 0x65); IS(1, 0x90, 0x43, 0);         /* running status */
    EQ(feed("91 3C F8 64"), 2); IS(0, 0xF8, 0, 0); IS(1, 0x91, 0x3C, 0x64);            /* clock inside a note */
    EQ(feed("C2 05 06"), 2); IS(0, 0xC2, 5, 0); IS(1, 0xC2, 6, 0);
    EQ(feed("F0 7E 01 02 F8 03 F7"), 1); IS(0, 0xF8, 0, 0); EQ(feed("3C 64"), 0);       /* sysex skipped and it ends running status */
    EQ(feed("90 3C E0 00 40"), 1); IS(0, 0xE0, 0, 0x40);                                /* cut-off message dropped */
    EQ(feed("F2 10 20"), 1); IS(0, 0xF2, 0x10, 0x20); EQ(feed("F3 04"), 1); IS(0, 0xF3, 4, 0); EQ(feed("05"), 0);
    EQ(feed("F6 FA FB FC FE"), 5);
    m = (midi_t){0}; EQ(feed("3C 64 10"), 0);                                          /* joined in the middle */
    return DONE();
}
