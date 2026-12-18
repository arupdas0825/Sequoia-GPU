#pragma once
#include <cstdint>

namespace sequoia {

/**
 * Computes a 256-bin histogram of an 8-bit image using shared memory atomics.
 */
void launch_histogram_kernel(
    const uint8_t* d_image,
    int width,
    int height,
    uint32_t* d_histogram,
    void* stream = nullptr
);

} // namespace sequoia
