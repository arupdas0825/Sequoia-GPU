#include "blur_detector.hpp"
#include <cuda_runtime.h>
#include <device_launch_parameters.h>

namespace sequoia {

// Standard 3x3 discrete Laplacian kernel:
// [ 0  1  0 ]
// [ 1 -4  1 ]
// [ 0  1  0 ]
__global__ void laplacian_kernel(
    const uint8_t* __restrict__ d_gray,
    float* __restrict__ d_laplacian_out,
    int width,
    int height
) {
    int x = blockIdx.x * blockDim.x + threadIdx.x;
    int y = blockIdx.y * blockDim.y + threadIdx.y;

    if (x >= 1 && x < width - 1 && y >= 1 && y < height - 1) {
        int idx = y * width + x;
        float center = static_cast<float>(d_gray[idx]);
        float top    = static_cast<float>(d_gray[(y - 1) * width + x]);
        float bottom = static_cast<float>(d_gray[(y + 1) * width + x]);
        float left   = static_cast<float>(d_gray[y * width + (x - 1)]);
        float right  = static_cast<float>(d_gray[y * width + (x + 1)]);

        float lap = (top + bottom + left + right) - 4.0f * center;
        d_laplacian_out[idx] = lap;
    } else if (x < width && y < height) {
        d_laplacian_out[y * width + x] = 0.0f;
    }
}

void launch_laplacian_kernel(
    const uint8_t* d_gray,
    float* d_laplacian_output,
    int width,
    int height,
    void* stream
) {
    dim3 block(16, 16);
    dim3 grid((width + block.x - 1) / block.x, (height + block.y - 1) / block.y);
    cudaStream_t s = stream ? static_cast<cudaStream_t>(stream) : 0;
    laplacian_kernel<<<grid, block, 0, s>>>(d_gray, d_laplacian_output, width, height);
}

} // namespace sequoia
