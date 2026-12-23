#include <stdlib.h>
#include "power.h"
#include "test.h"
static power_t p; static power_in_t in;
/* does what is asked, like the real hardware, and checks the one rule that protects ears and speakers */
static void ms(int n) {
    while (n--) {
        power_step(&p, &in, 1);
        if (p.set_volume) in.volume_set = true;
        if (p.set_codec) in.codec_set = true;
        if (p.unmute) CHECK(in.power_good && in.volume_set && in.link_alive && in.clocks_ok && in.codec_set && p.codec_run && !p.chip_reset);
    }
}
static void up(void) { power_init(&p); in = (power_in_t){0}; in.power_good = true; ms(300); in.link_alive = true; ms(5); in.clocks_ok = true; ms(1000); }
int main(void) {
    power_init(&p); CHECK(p.chip_reset && !p.codec_run && !p.unmute);
    in = (power_in_t){0}; ms(5000); EQ(p.state, PW_WAIT_POWER); CHECK(p.chip_reset);
    in.power_good = true; ms(50); in.power_good = false; ms(1); in.power_good = true; ms(150); CHECK(p.chip_reset);        /* the supply must hold still for a while */
    ms(100); CHECK(!p.chip_reset); CHECK(!p.unmute); EQ(p.state, PW_WAIT_CHIP);
    up(); EQ(p.state, PW_ON); CHECK(p.unmute);
    /* each thing that can fail silences the output at once, and it comes back by itself */
    up(); in.power_good = false; power_step(&p, &in, 1); CHECK(!p.unmute && p.chip_reset); in.power_good = true; in.volume_set = in.codec_set = in.link_alive = in.clocks_ok = false; ms(300); in.link_alive = in.clocks_ok = true; ms(1000); CHECK(p.unmute);
    up(); in.link_alive = false; power_step(&p, &in, 1); CHECK(!p.unmute); in.link_alive = true; ms(1000); CHECK(p.unmute);
    up(); in.clocks_ok = false; power_step(&p, &in, 1); CHECK(!p.unmute); CHECK(!p.codec_run); in.clocks_ok = true; ms(1000); CHECK(p.unmute);
    up(); in.volume_set = false; power_step(&p, &in, 1); CHECK(!p.unmute);
    /* codec that does not answer: stays quiet and says so */
    power_init(&p); in = (power_in_t){.power_good = true, .link_alive = true, .clocks_ok = true, .volume_set = true}; for (int i = 0; i < 3000; i++) { in.codec_set = false; power_step(&p, &in, 1); CHECK(!p.unmute); } CHECK(strstr(power_text(&p), "Codec") != NULL);
    /* silent sound chip: restarted now and then, not continuously */
    power_init(&p); in = (power_in_t){.power_good = true}; { int resets = 0, was = 1; for (int i = 0; i < 20000; i++) { ms(1); resets += p.chip_reset && !was; was = p.chip_reset; } CHECK(resets >= 3 && resets <= 7); }
    /* random trouble never opens the relays wrongly (checked in ms) */
    srand(2); power_init(&p); for (int i = 0; i < 20000; i++) { bool *b[] = {&in.power_good, &in.volume_set, &in.link_alive, &in.clocks_ok, &in.codec_set}; for (int k = 0; k < 5; k++) if (rand() % 400 == 0) *b[k] = !*b[k]; power_step(&p, &in, 1); if (p.unmute) CHECK(in.power_good && in.volume_set && in.link_alive && in.clocks_ok && in.codec_set); }
    for (int s = 0; s <= PW_ON; s++) { p.state = s; CHECK(strlen(power_text(&p)) > 0 && strlen(power_text(&p)) <= 26); }
    return DONE();
}
