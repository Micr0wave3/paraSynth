/* Control voltages of one voice card: what to write to its DAC80508 and its switch register. */
#ifndef CV_H
#define CV_H
#include <stdbool.h>
#include <stdint.h>

enum { CV_F1_CUTOFF, CV_F1_RESO, CV_F2_CUTOFF, CV_F2_RESO, CV_F1_L, CV_F1_R, CV_F2_L, CV_F2_R, CV_COUNT };

typedef struct { uint16_t dac[CV_COUNT]; uint8_t sw; } cv_t;

/* Pitches are octaves above 1 kHz. The defaults are nominal; calibration replaces them card by card. */
typedef struct { float f1_mid, f1_volts_per_oct, f2_top, f2_volts_per_oct; } cv_cal_t;
extern const cv_cal_t cv_nominal;

enum { F2_LP3, F2_LP2, F2_HP3, F2_HP2, F2_BP, F2_NOTCH, F2_BP_LOW, F2_BP_HIGH, F2_ALLPASS, F2_NOTCH_HP, F2_NOTCH_LP, F2_MODES };
extern const char *const f2_mode_name[F2_MODES];

uint16_t cv_volts(float volts);                               /* 0..5 V */
uint16_t cv_f1_cutoff(const cv_cal_t *cal, float oct);
uint16_t cv_f2_cutoff(const cv_cal_t *cal, float oct);
uint16_t cv_f1_reso(float amount);                            /* 0..1 */
uint16_t cv_f2_reso(float amount);
uint16_t cv_level(float gain);                                /* 1 = full, 0 = closed */
uint8_t cv_switches(int f2_mode, bool series);
void cv_silent(cv_t *cv);
void cv_words(const cv_t *cv, uint32_t out[CV_COUNT]);        /* 24-bit writes, first bit at bit 23 */
void cv_nibbles(const uint32_t word[4], uint8_t out[24]);     /* four cards side by side: bit n of each entry is card n's data line */
#endif
