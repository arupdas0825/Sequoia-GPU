#include <cuda_runtime.h>
#include "blur_detector.hpp"
#include "image_processor.hpp"
#include "histogram.hpp"

#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif

template<class T> struct Buffer {
    T* ptr = nullptr;
    ~Buffer() { if (ptr) cudaFree(ptr); }
    cudaError_t allocate(size_t n) { return cudaMalloc(&ptr, n * sizeof(T)); }
};
#define CHECK(call) do { cudaError_t err = (call); if (err != cudaSuccess) return err; } while (0)

// Caller supplies contiguous host arrays. Synchronous copies surface kernel errors.
API int sequoia_features(const uint8_t* rgb, int width, int height, uint8_t* gray,
                         float* laplacian, uint32_t* histogram) {
    if (!rgb || !gray || !laplacian || !histogram || width < 1 || height < 1 ||
        width > 2048 || height > 2048) return cudaErrorInvalidValue;
    CHECK(cudaSetDevice(0));
    const size_t n = width * height;
    Buffer<uint8_t> input, mono;
    Buffer<float> lap;
    Buffer<uint32_t> hist;
    CHECK(input.allocate(n * 3));
    CHECK(mono.allocate(n));
    CHECK(lap.allocate(n));
    CHECK(hist.allocate(256));
    CHECK(cudaMemcpy(input.ptr, rgb, n * 3, cudaMemcpyHostToDevice));
    CHECK(cudaMemset(hist.ptr, 0, 256 * sizeof(uint32_t)));
    sequoia::launch_rgb_to_grayscale(input.ptr, mono.ptr, width, height);
    CHECK(cudaGetLastError());
    sequoia::launch_laplacian_kernel(mono.ptr, lap.ptr, width, height);
    CHECK(cudaGetLastError());
    sequoia::launch_histogram_kernel(mono.ptr, width, height, hist.ptr);
    CHECK(cudaGetLastError());
    CHECK(cudaMemcpy(gray, mono.ptr, n, cudaMemcpyDeviceToHost));
    CHECK(cudaMemcpy(laplacian, lap.ptr, n * sizeof(float), cudaMemcpyDeviceToHost));
    CHECK(cudaMemcpy(histogram, hist.ptr, 256 * sizeof(uint32_t), cudaMemcpyDeviceToHost));
    return cudaSuccess;
}

API const char* sequoia_error(int code) {
    return cudaGetErrorString(static_cast<cudaError_t>(code));
}

API const char* sequoia_device() {
    static thread_local cudaDeviceProp info;
    return cudaGetDeviceProperties(&info, 0) == cudaSuccess ? info.name : nullptr;
}
