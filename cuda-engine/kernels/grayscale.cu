#include "image_processor.hpp"
#include <cuda_runtime.h>
#include <device_launch_parameters.h>

namespace sequoia {

__global__ void rgb_to_gray_kernel(
    const uint8_t* __restrict__ d_rgb,
    uint8_t* __restrict__ d_gray,
    int width,
    int height
) {
    int x = blockIdx.x * blockDim.x + threadIdx.x;
    int y = blockIdx.y * blockDim.y + threadIdx.y;

    if (x < width && y < height) {
        int idx = (y * width + x);
        int rgb_idx = idx * 3;
        // Standard ITU-R BT.601 coefficients: 0.299 R + 0.587 G + 0.114 B
        float r = static_cast<float>(d_rgb[rgb_idx]);
        float g = static_cast<float>(d_rgb[rgb_idx + 1]);
        float b = static_cast<float>(d_rgb[rgb_idx + 2]);
        float gray = 0.299f * r + 0.587f * g + 0.114f * b;
        d_gray[idx] = static_cast<uint8_t>(gray + 0.5f);
    }
}

void launch_rgb_to_grayscale(
    const uint8_t* d_rgb,
    uint8_t* d_gray,
    int width,
    int height,
    void* stream
) {
    dim3 block(16, 16);
    dim3 grid((width + block.x - 1) / block.x, (height + block.y - 1) / block.y);
    cudaStream_t s = stream ? static_cast<cudaStream_t>(stream) : 0;
    rgb_to_gray_kernel<<<grid, block, 0, s>>>(d_rgb, d_gray, width, height);
}

} // namespace sequoia
