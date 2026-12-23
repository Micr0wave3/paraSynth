# Panel program for the RP2350B on the digital board.  Build with the Raspberry Pi Pico SDK 2.x:
#   cmake -B build -G Ninja -DPICO_SDK_PATH=<sdk>
#   cmake --build build                                 -> build/parasynth.uf2 and build/parasynth.elf
cmake_minimum_required(VERSION 3.13)
set(PICO_BOARD_HEADER_DIRS ${CMAKE_CURRENT_LIST_DIR}/boards)
set(PICO_BOARD parasynth CACHE STRING "Board type")
include(pico_sdk_import.cmake)
project(parasynth C CXX ASM)
set(CMAKE_C_STANDARD 11)
pico_sdk_init()

set(CORE ${CMAKE_CURRENT_LIST_DIR}/../core)
add_executable(parasynth src/main.c src/bus.c src/lcd.c
    ${CORE}/alloc.c ${CORE}/app.c ${CORE}/chips.c ${CORE}/cv.c ${CORE}/font.c ${CORE}/hw_map.c ${CORE}/link.c
    ${CORE}/midi.c ${CORE}/panel.c ${CORE}/params.c ${CORE}/power.c ${CORE}/seq.c ${CORE}/tempo.c)
pico_generate_pio_header(parasynth ${CMAKE_CURRENT_LIST_DIR}/src/panel.pio)
target_include_directories(parasynth PRIVATE ${CORE} src)
target_compile_options(parasynth PRIVATE -Wall -Wextra -Wno-unused-parameter -Wno-format-truncation)
target_link_libraries(parasynth pico_stdlib pico_multicore hardware_adc hardware_dma hardware_i2c hardware_pio hardware_spi hardware_uart hardware_watchdog)
pico_enable_stdio_usb(parasynth 0)
pico_enable_stdio_uart(parasynth 0)
pico_add_extra_outputs(parasynth)
