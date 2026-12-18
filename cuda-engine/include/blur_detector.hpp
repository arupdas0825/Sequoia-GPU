#pragma once
#include <cstdint>
#include <vector>

namespace sequoia {


/**
 * Executes a 3x3 discrete Laplacian operator over an 8-bit grayscale image,
 * leaving the interior values for host-side variance.
 */
void launch_laplacian_kernel(
    const uint8_t* d_gray,
    float* d_laplacian_output,
    int width,
    int height,
    void* stream = nullptr
);

}
