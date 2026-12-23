#include "alloc.h"
#include "test.h"
static alloc_t a;
#define FRESH() (a = (alloc_t){0})
static unsigned bits(unsigned m) { unsigned n = 0; for (; m; m >>= 1) n += m & 1; return n; }
int main(void) {
    FRESH(); { unsigned used = 0; for (int i = 0; i < 4; i++) used |= 1u << alloc_on(&a, 0, 60 + i); EQ(used, 15); }
    { int v = alloc_on(&a, 0, 70); EQ(a.v[v].note, 70); EQ(alloc_off(&a, 0, 60), 0); }          /* a fifth note takes the oldest; its key does nothing now */
    FRESH(); { int v0 = alloc_on(&a, 0, 60); alloc_on(&a, 0, 61); int v2 = alloc_on(&a, 0, 62); alloc_on(&a, 0, 63);
        EQ(alloc_off(&a, 0, 62), 1 << v2); EQ(alloc_off(&a, 0, 60), 1 << v0);
        EQ(alloc_on(&a, 0, 72), v2); EQ(alloc_on(&a, 0, 73), v0); }                              /* fading voices go first, longest-released first */
    FRESH(); { int v = alloc_on(&a, 0, 60); EQ(alloc_on(&a, 0, 60), v); EQ(alloc_off(&a, 0, 60), 1 << v); EQ(alloc_off(&a, 0, 60), 0); }    /* same key again */
    FRESH(); { int v = alloc_on(&a, 0, 60), w = alloc_on(&a, 1, 60); CHECK(v != w); EQ(alloc_off(&a, 1, 60), 1 << w); }                     /* tracks are separate */
    FRESH(); { alloc_sustain(&a, 0, true); alloc_on(&a, 0, 60); alloc_on(&a, 0, 64); int k = alloc_on(&a, 0, 67);
        EQ(alloc_off(&a, 0, 60), 0); EQ(alloc_off(&a, 0, 64), 0); unsigned m = alloc_sustain(&a, 0, false); EQ(bits(m), 2); EQ(m >> k & 1, 0); }
    FRESH(); alloc_on(&a, 0, 1); alloc_on(&a, 1, 2); EQ(bits(alloc_all_off(&a, 1)), 1); EQ(bits(alloc_all_off(&a, -1)), 1); EQ(alloc_all_off(&a, -1), 0);
    return DONE();
}
