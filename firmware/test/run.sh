#!/bin/sh
# Builds and runs every test. Needs gcc, cmake and ninja; on Windows it looks for them in MSYS2.
cd "$(dirname "$0")" || exit 1
command -v ninja >/dev/null || export PATH="/c/msys64/ucrt64/bin:/c/Program Files/CMake/bin:$PATH"
CC=gcc cmake -B build -G Ninja >/dev/null && cmake --build build && ctest --test-dir build --output-on-failure
