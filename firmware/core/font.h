/* The classic 5 x 7 screen font, one byte per column, top pixel in bit 0. */
#ifndef FONT_H
#define FONT_H
#include <stdbool.h>
bool font_pixel(char c, int x, int y);       /* x 0..5, y 0..7: a 6 x 8 cell */
#endif
