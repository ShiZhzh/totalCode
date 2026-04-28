#include <iostream>
#include <cuda_runtime.h>
#include <chrono>
#include <algorithm> // 用于std::min

// 定义初始大小，但最终会根据GPU配置调整
#define N 1024
using namespace std;

// 获取最佳线程块大小与网格配置
void getOptimalConfig(dim3 &blocks, dim3 &threads) {
    cudaDeviceProp prop{};
    int deviceId;
    cudaGetDevice(&deviceId);
    cudaGetDeviceProperties(&prop, deviceId);
    
    // 输出GPU信息
    cout << "\nGPU信息:" << endl;
    cout << "  设备名称: " << prop.name << endl;
    cout << "  计算能力: " << prop.major << "." << prop.minor << endl;
    cout << "  多处理器数量: " << prop.multiProcessorCount << endl;
    cout << "  最大线程数/块: " << prop.maxThreadsPerBlock << endl;
    cout << "  最大线程维度: [" << prop.maxThreadsDim[0] << "," 
         << prop.maxThreadsDim[1] << "," << prop.maxThreadsDim[2] << "]" << endl;
    cout << "  Warp大小: " << prop.warpSize << endl;
    cout << "  全局内存: " << prop.totalGlobalMem / (1024 * 1024) << " MB" << endl;
    
    // 确定最佳线程块大小 - 通常是32的倍数，最大不超过1024
    int blockSize = min(32, prop.maxThreadsDim[0]); // 确保至少是一个warp
    
    // 针对不同架构优化
    if (prop.major >= 7) {      // Volta及以上架构
        blockSize = 256;
    } else if (prop.major >= 5) { // Maxwell及以上架构
        blockSize = 128;
    } else {
        blockSize = 64;          // 较旧架构
    }
    
    // 确保不超过最大线程数
    blockSize = min(blockSize, prop.maxThreadsPerBlock);
    
    // 计算最佳2D线程块配置
    int threadDim = static_cast<int>(sqrt(blockSize));
    threads = dim3(threadDim, threadDim);
    blocks = dim3((N + threads.x - 1) / threads.x,
                  (N + threads.y - 1) / threads.y);
    
    cout << "  选择的线程块配置: " << threads.x << "x" << threads.y << endl;
    cout << "  网格配置: " << blocks.x << "x" << blocks.y << endl;
}

// 优化的CUDA核函数：使用共享内存的矩阵乘法
__global__ void matrixMultiplyOptimized(const double* A, const double* B, double* C, const int dim) {
    // 定义共享内存
    extern __shared__ double shared[];
    double* tileA = shared;
    double* tileB = shared + blockDim.x * blockDim.y;

    const unsigned int bx = blockIdx.x;
    const unsigned int by = blockIdx.y;
    const unsigned int tx = threadIdx.x;
    const unsigned int ty = threadIdx.y;
    
    const unsigned int row = by * blockDim.y + ty;
    const unsigned int col = bx * blockDim.x + tx;
    
    double sum = 0.0f;
    
    // 分块计算
    for (int t = 0; t < (dim + blockDim.x - 1) / blockDim.x; t++) {
        // 加载数据到共享内存
        if (row < dim && t * blockDim.x + tx < dim)
            tileA[ty * blockDim.x + tx] = A[row * dim + t * blockDim.x + tx];
        else
            tileA[ty * blockDim.x + tx] = 0.0f;
            
        if (t * blockDim.y + ty < dim && col < dim)
            tileB[ty * blockDim.x + tx] = B[(t * blockDim.y + ty) * dim + col];
        else
            tileB[ty * blockDim.x + tx] = 0.0f;
            
        __syncthreads();
        
        // 计算局部乘积
        for (int k = 0; k < blockDim.x; k++) {
            sum += tileA[ty * blockDim.x + k] * tileB[k * blockDim.x + tx];
        }
        
        __syncthreads();
    }
    
    if (row < dim && col < dim) {
        C[row * dim + col] = sum;
    }
}

// 初始化矩阵为随机值
void initializeMatrix(double* matrix) {
    for (int i = 0; i < N * N; i++) {
        matrix[i] = 0.099999;
    }
}

// 打印矩阵一角用于验证（可选）
void printMatrixCorner(const double* matrix, const char* name = "Matrix", const int size = 3) {
    std::cout << "\n" << name << " 左上角 " << size << "x" << size << ":\n";
    for (int i = 0; i < size && i < N; i++) {
        for (int j = 0; j < size && j < N; j++) {
            std::cout << matrix[i * N + j] << "\t";
        }
        std::cout << "\n";
    }
}

// 优化的矩阵幂计算
double matrixPowerCUDA(const double* h_input, double* h_output, const int n) {
    // 记录开始时间
    const auto start_time = std::chrono::high_resolution_clock::now();
    
    // 获取最佳线程块和网格配置
    dim3 blocks, threads;
    getOptimalConfig(blocks, threads);
    
    // 分配设备内存
    double* d_input, *d_output, *d_temp;
    cudaMalloc(&d_input, N*N*sizeof(double));
    cudaMalloc(&d_output, N*N*sizeof(double));
    cudaMalloc(&d_temp, N*N*sizeof(double));
    
    // 复制数据到设备
    cudaMemcpy(d_input, h_input, N*N*sizeof(double), cudaMemcpyHostToDevice);
    
    // 初始化结果为单位矩阵
    auto* h_identity = new double[N*N]();
    for (int i = 0; i < N; i++) h_identity[i*N + i] = 1.0f;
    cudaMemcpy(d_output, h_identity, N*N*sizeof(double), cudaMemcpyHostToDevice);
    delete[] h_identity;
    
    // 计算共享内存大小
    size_t sharedMemSize = 2 * threads.x * threads.y * sizeof(double);
    
    // 迭代计算幂次，减少不必要的内存拷贝
    for (int i = 0; i < n; i++) {
        matrixMultiplyOptimized<<<blocks, threads, sharedMemSize>>>(d_output, d_input, d_temp, N);
        
        // 交换指针而不是复制内存
        double* temp_ptr = d_output;
        d_output = d_temp;
        d_temp = temp_ptr;
    }
    
    // 如果n是奇数，最终结果在d_output，否则在d_temp
    const double* d_final = n % 2 == 0 ? d_temp : d_output;
    
    // 确保所有GPU操作完成
    cudaDeviceSynchronize();
    
    // 复制结果回主机
    cudaMemcpy(h_output, d_final, N*N*sizeof(double), cudaMemcpyDeviceToHost);
    
    // 释放设备内存
    cudaFree(d_input);
    cudaFree(d_output);
    cudaFree(d_temp);
    
    // 记录结束时间
    const auto end_time = std::chrono::high_resolution_clock::now();
    const auto duration = std::chrono::duration_cast<std::chrono::milliseconds>(end_time - start_time).count();
    
    return static_cast<double>(duration) / 1000.0;
}

// 根据RTX 3050规格进行线程块和网格优化
void optimizeForRTX3050(dim3 &blocks, dim3 &threads) {
    // RTX 3050 Ampere架构 - SM 8.6
    // 对矩阵乘法，32的倍数效果好（与warp大小对齐）
    
    // 使用32x32=1024线程块以达到每块最大线程数
    // 或者使用32x16=512线程块以增加寄存器可用性和占用率
    threads = dim3(32, 16);
    
    // 动态计算网格大小
    blocks = dim3((N + threads.x - 1) / threads.x, 
                  (N + threads.y - 1) / threads.y);
                  
    // 确保网格大小足够充分利用20个SMs
    if (constexpr int minBlocks = 20 * 2; blocks.x * blocks.y < minBlocks) {
        // 如果总块数不足，可以考虑减少线程块大小
        threads = dim3(16, 16);
        blocks = dim3((N + threads.x - 1) / threads.x,
                     (N + threads.y - 1) / threads.y);
    }
    
    cout << "\nRTX 3050优化配置:" << endl;
    cout << "  线程块配置: " << threads.x << "x" << threads.y 
         << " (每块" << threads.x * threads.y << "线程)" << endl;
    cout << "  网格配置: " << blocks.x << "x" << blocks.y 
         << " (总计" << blocks.x * blocks.y << "块)" << endl;
    cout << "  估计占用率: " << min(100.0, blocks.x * blocks.y * threads.x * threads.y /
                                   (20.0 * 1024) * 100) << "%" << endl;
}

int main() {
    std::cout << "Matrix size: " << N << "x" << N << std::endl;
    
    // 测试不同的矩阵大小
    constexpr int sizes[] = {1024, 2048, 4096};
    int selectedSize = sizes[0]; // 默认使用1024大小
    
    // 询问用户是否要测试不同大小
    char testDifferentSizes;
    cout << "Would you like to test different matrix sizes? (y/n): ";
    cin >> testDifferentSizes;
    
    if (testDifferentSizes == 'y' || testDifferentSizes == 'Y') {
        cout << "Select matrix size:" << endl;
        cout << "1) 1024x1024 (default)" << endl;
        cout << "2) 2048x2048" << endl;
        cout << "3) 4096x4096" << endl;
        int choice;
        cout << "Enter choice (1-3): ";
        cin >> choice;
        if (choice >= 1 && choice <= 3) {
            selectedSize = sizes[choice-1];
            cout << "Selected size: " << selectedSize << "x" << selectedSize << endl;
        }
    }
    
    // 使用RTX 3050优化配置
    dim3 blocks, threads;
    optimizeForRTX3050(blocks, threads);
    
    // 动态分配内存处理特大矩阵
    auto* h_A = new double[N*N];
    auto* h_result = new double[N*N]();
    
    // 初始化矩阵 A
    initializeMatrix(h_A);
    
    // 输入幂次
    int n;
    cout << "\nEnter power n: ";
    cin >> n;
    
    // 统计多次运行的平均时间以获得稳定性能评估
    constexpr int runs = 3;
    double total_time = 0.0;
    
    for (int i = 0; i < runs; i++) {
        const double exec_time = matrixPowerCUDA(h_A, h_result, n);
        total_time += exec_time;
        cout << "Run " << (i+1) << ": " << exec_time << " seconds" << endl;
    }

    const double avg_time = total_time / runs;
    std::cout << "Average time over " << runs << " runs: " << avg_time << " seconds" << std::endl;
    
    // 计算并显示性能
    const double gflops = 2.0 * N * N * N * n / (avg_time * 1e9);
    std::cout << "Performance: " << gflops << " TFLOPS" << std::endl;
    
    // 释放内存
    delete[] h_A;
    delete[] h_result;

    // 检查 CUDA 错误
    if (const cudaError_t error = cudaGetLastError(); error != cudaSuccess) {
        cerr << "CUDA error: " << cudaGetErrorString(error) << endl;
        return 1;
    }

    return 0;
}