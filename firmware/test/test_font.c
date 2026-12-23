#include "font.h"
#include "test.h"
static unsigned long long bits(int c) { unsigned long long b = 0; for (int y = 0; y < 8; y++) for (int x = 0; x < 6; x++) b = b << 1 | font_pixel((char)c, x, y); return b; }
int main(int n, char **v) {
    for (int a = 32; a < 127; a++) { CHECK((bits(a) != 0) == (a != ' ')); for (int b = 32; b < a; b++) CHECK(bits(a) != bits(b)); for (int y = 0; y < 8; y++) CHECK(!font_pixel((char)a, 5, y)); }
    EQ(bits(7), bits(' ')); EQ(bits(200), bits(' '));
    if (n > 1) for (int row = 0; row < 95; row += 16) for (int y = 0; y < 8; y++) { for (int c = row; c < row + 16 && c < 95; c++) for (int x = 0; x < 6; x++) putchar(font_pixel((char)(32 + c), x, y) ? '#' : ' '); putchar('\n'); }
    (void)v; return DONE();
}
