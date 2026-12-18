#pragma once
#include <cstdint>
#include <cstddef>

namespace sequoia {

/**
 * Converts RGB packed image (3 channels, 8-bit per channel) to 8-bit grayscale on GPU.
 */
void launch_rgb_to_grayscale(
    const uint8_t* d_rgb,
    uint8_t* d_gray,
    int width,
    int height,
    void* stream = nullptr
);

}
