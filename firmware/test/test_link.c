#include "link.h"
#include "test.h"
static link_t a, b;
static msg_t got[LINK_MSGS];
/* one exchange, as the bus does it: both frames are built before either is read */
static int swap(int hurt) {
    uint8_t fa[LINK_BYTES], fb[LINK_BYTES];
    msg_t back[LINK_MSGS];
    link_build(&a, fa); link_build(&b, fb);
    if (hurt) fa[10] ^= 4;
    link_receive(&a, fb, back);
    return link_receive(&b, fa, got);
}
static void fresh(void) { link_init(&a); link_init(&b); }
int main(void) {
    EQ(link_crc((const uint8_t *)"123456789", 9), 0x29B1);           /* published check value of CRC-16/CCITT-FALSE */
    /* a message arrives once, unchanged */
    fresh(); link_send(&a, MSG_NOTE_ON, 2, 0x3C64);
    EQ(swap(0), 1); EQ(got[0].type, MSG_NOTE_ON); EQ(got[0].index, 2); EQ(got[0].value, 0x3C64);
    for (int i = 0; i < 5; i++) EQ(swap(0), 0);
    /* a damaged frame is refused, then arrives */
    fresh(); link_send(&a, MSG_NOTE_OFF, 1, 0);
    EQ(swap(1), -1); EQ(swap(0), 1); EQ(got[0].type, MSG_NOTE_OFF); EQ(swap(0), 0);
    /* a lost confirmation does not play the note twice */
    fresh(); link_send(&a, MSG_NOTE_ON, 0, 1);
    { uint8_t fa[LINK_BYTES], fb[LINK_BYTES]; msg_t m[LINK_MSGS];
      link_build(&a, fa); EQ(link_receive(&b, fa, m), 1);
      link_build(&b, fb); fb[5] ^= 1; EQ(link_receive(&a, fb, m), -1);
      link_build(&a, fa); EQ(link_receive(&b, fa, m), 0); }
    /* order is kept across many frames, both ways round the sequence numbers */
    fresh(); { int next = 0, sent = 0;
      for (int t = 0; t < 2000; t++) {
          while (sent < 5000 && link_send(&a, MSG_NOTE_ON, 0, (uint16_t)sent)) sent++;
          int n = swap(t % 7 == 3);
          for (int i = 0; i < n; i++) { if (got[i].value != (uint16_t)next) CHECK(!"out of order"); next++; }
      }
      EQ(next, 5000); }
    /* turning a knob fast sends only its newest position, and does not fill the queue */
    fresh(); for (int i = 0; i < 1000; i++) CHECK(link_send(&a, MSG_PARAM, 7, (uint16_t)i));
    EQ(swap(0), 1); EQ(got[0].value, 999);
    /* but notes are never merged */
    fresh(); link_send(&a, MSG_NOTE_ON, 0, 5); link_send(&a, MSG_NOTE_ON, 0, 6); EQ(swap(0), 2);
    /* a knob change must not jump ahead of a note that was sent after the earlier change */
    fresh(); link_send(&a, MSG_PARAM, 7, 1); link_send(&a, MSG_NOTE_ON, 0, 5); link_send(&a, MSG_PARAM, 7, 2);
    EQ(swap(0), 3); EQ(got[0].value, 1); EQ(got[1].type, MSG_NOTE_ON); EQ(got[2].value, 2);
    /* full queue says so */
    fresh(); { int n = 0; while (link_send(&a, MSG_NOTE_ON, 0, 0)) n++; EQ(n, LINK_QUEUE); }
    /* the other side restarts: noticed once, and the first message after it is not mistaken for an old one */
    fresh(); link_send(&a, MSG_PARAM, 1, 1); link_send(&b, MSG_PEAK, 0, 1); swap(0); swap(0); swap(0);
    CHECK(!a.peer_restarted);
    link_init(&b); link_send(&b, MSG_CLOCKS_OK, 0, 0);
    { uint8_t fa[LINK_BYTES], fb[LINK_BYTES]; msg_t m[LINK_MSGS];
      link_build(&a, fa); link_build(&b, fb);
      EQ(link_receive(&a, fb, m), 1); EQ(m[0].type, MSG_CLOCKS_OK); CHECK(a.peer_restarted); }
    /* nobody there: an idle bus reads all ones or all zeros */
    fresh(); { uint8_t f[LINK_BYTES]; msg_t m[LINK_MSGS];
      CHECK(!link_alive(&a));
      swap(0); CHECK(link_alive(&a));
      memset(f, 0xFF, sizeof f); for (int i = 0; i < LINK_DEAD; i++) EQ(link_receive(&a, f, m), -1);
      CHECK(!link_alive(&a));
      memset(f, 0, sizeof f); EQ(link_receive(&a, f, m), -1); }
    return DONE();
}
