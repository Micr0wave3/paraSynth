/* Messages between the RP2350 (bus master) and the XU316.
 *
 * Both sides exchange one 64-byte frame at the same moment, about once a millisecond. A frame is repeated until the
 * other side confirms it, so a damaged frame loses nothing. A side that restarts confirms frame 0, which never happens
 * otherwise; that tells the other side to send everything again.
 */
#ifndef LINK_H
#define LINK_H
#include <stdbool.h>
#include <stdint.h>

#define LINK_BYTES 64
#define LINK_MSGS 14
#define LINK_QUEUE 256
#define LINK_DEAD 100            /* bad frames in a row before the other side counts as gone */

typedef struct { uint8_t type, index; uint16_t value; } msg_t;

enum {
    MSG_PARAM = 1,               /* index = track * 64 + parameter */
    MSG_NOTE_ON,                 /* index = track * 16 + voice, value = note * 256 + velocity */
    MSG_NOTE_OFF,                /* index = voice */
    MSG_BEND,                    /* index = track, value 0..16383, middle 8192 */
    MSG_ALL_OFF,
    MSG_TEST_DAC,                /* bench test: index = voice * 8 + channel, value = code */
    MSG_TEST_SWITCH,             /* bench test: index = voice, value = switch bits */
    MSG_TEST_END,
    MSG_CLOCKS_OK = 128,         /* from the XU316: the codec's clocks are running */
    MSG_PEAK,                    /* index = codec input 0..5, value = peak level */
    MSG_USB_MIDI                 /* index = status byte, value = data1 * 256 + data2 */
};

typedef struct {
    uint8_t frame[LINK_BYTES];
    msg_t queue[LINK_QUEUE];
    uint16_t head, count;
    uint16_t bad;                /* bad frames in a row */
    uint8_t tx_seq, rx_seq;
    bool pending, confirmed, peer_restarted;
} link_t;

void link_init(link_t *l);
bool link_send(link_t *l, uint8_t type, uint8_t index, uint16_t value);      /* false if the queue is full */
void link_build(link_t *l, uint8_t out[LINK_BYTES]);
int link_receive(link_t *l, const uint8_t in[LINK_BYTES], msg_t out[LINK_MSGS]);   /* new messages, or -1 for a bad frame */
bool link_alive(const link_t *l);
uint16_t link_crc(const uint8_t *data, int n);
#endif
