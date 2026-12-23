/* Text on the MSP2807 screen (ILI9341, 320 x 240). Drawn by core 1, so it never holds up the panel. */
#ifndef LCD_H
#define LCD_H
#include "app.h"
#define LCD_LINES (TEXT_LINES + 1)               /* the instrument's lines, then the state of the power-up */
void lcd_start(void);                            /* PIO 0 must already have GPIO base 16 */
void lcd_text(int line, const char *text);       /* from core 0 */
#endif
