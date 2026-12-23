/* The RP2350B on the paraSynth digital board. Also read by the assembler and CMake: preprocessor lines only. */
#ifndef _BOARDS_PARASYNTH_H
#define _BOARDS_PARASYNTH_H
pico_board_cmake_set(PICO_PLATFORM, rp2350)
#define PARASYNTH_DIGITAL_A
#define PICO_RP2350A 0                          /* the 80-pin chip: GPIO 0 to 47 */
#define PICO_BOOT_STAGE2_CHOOSE_W25Q080 1       /* W25Q128JV answers the same commands */
#ifndef PICO_FLASH_SPI_CLKDIV
#define PICO_FLASH_SPI_CLKDIV 2
#endif
pico_board_cmake_set_default(PICO_FLASH_SIZE_BYTES, (16 * 1024 * 1024))
#ifndef PICO_FLASH_SIZE_BYTES
#define PICO_FLASH_SIZE_BYTES (16 * 1024 * 1024)
#endif
pico_board_cmake_set_default(PICO_RP2350_A2_SUPPORTED, 1)
#ifndef PICO_RP2350_A2_SUPPORTED
#define PICO_RP2350_A2_SUPPORTED 1
#endif
#endif
