#include "histogram.hpp"
#include <cuda_runtime.h>
#include <device_launch_parameters.h>

namespace sequoia {

__global__ void histogram_256_shared_kernel(
    const uint8_t* __restrict__ d_image,
    int width,
    int height,
    uint32_t* __restrict__ d_histogram
) {
    __shared__ uint32_t local_hist[256];
    int tid = threadIdx.y * blockDim.x + threadIdx.x;

    // Initialize shared memory
    if (tid < 256) {
        local_hist[tid] = 0;
    }
    __syncthreads();

    int x = blockIdx.x * blockDim.x + threadIdx.x;
    int y = blockIdx.y * blockDim.y + threadIdx.y;

    if (x < width && y < height) {
        uint8_t val = d_image[y * width + x];
        atomicAdd(&local_hist[val], 1);
    }
    __syncthreads();

    // Accumulate to global histogram
    if (tid < 256) {
        atomicAdd(&d_histogram[tid], local_hist[tid]);
    }
}

void launch_histogram_kernel(
    const uint8_t* d_image,
    int width,
    int height,
    uint32_t* d_histogram,
    void* stream
) {
    dim3 block(16, 16);
    dim3 grid((width + block.x - 1) / block.x, (height + block.y - 1) / block.y);
    cudaStream_t s = stream ? static_cast<cudaStream_t>(stream) : 0;
    histogram_256_shared_kernel<<<grid, block, 0, s>>>(d_image, width, height, d_histogram);
}

} // namespace sequoia
