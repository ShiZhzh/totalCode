#include <iostream>
#include <cstring>
#include <chrono>
#include <algorithm>

// 可调整的矩阵大小
#define N 1024      // 默认矩阵大小

using namespace std;

// 矩阵乘法 C = A * B
void matrixMultiply(const double* A, const double* B, double* C, int dim) {
    // 清零结果矩阵
    memset(C, 0, dim * dim * sizeof(double));
    
    // 基本矩阵乘法实现
    for (int row = 0; row < dim; ++row) {
        for (int col = 0; col < dim; ++col) {
            double sum = 0.0;
            for (int k = 0; k < dim; ++k) {
                sum += A[row * dim + k] * B[k * dim + col];
            }
            C[row * dim + col] = sum;
        }
    }
}

// 初始化矩阵为固定值
void initializeMatrix(double* matrix, int dim) {
    for (int i = 0; i < dim * dim; i++) {
        matrix[i] = 0.099999;
    }
}

// 打印矩阵角落用于验证
void printMatrixCorner(const double* matrix, int dim, const char* name = "Matrix", int size = 3) {
    cout << "\n" << name << " 左上角 " << size << "x" << size << ":\n";
    for (int i = 0; i < size && i < dim; i++) {
        for (int j = 0; j < size && j < dim; j++) {
            cout << matrix[i * dim + j] << "\t";
        }
        cout << "\n";
    }
}

// 计算矩阵的 n 次幂（优化CPU版本）
double matrixPowerCPU(const double* h_input, double* h_output, int dim, int n) {
    // 记录开始时间
    auto start_time = chrono::high_resolution_clock::now();
    
    // 初始化临时矩阵
    double* temp1 = new double[dim * dim]();
    double* temp2 = new double[dim * dim]();
    
    // 初始化单位矩阵
    double* identity = new double[dim * dim]();
    for (int i = 0; i < dim; i++) {
        identity[i * dim + i] = 1.0; // 对角线为1
    }
    
    // 迭代计算
    double* result = identity;
    double* input_copy = new double[dim * dim];
    memcpy(input_copy, h_input, dim * dim * sizeof(double));
    
    // 模拟CUDA矩阵幂计算
    for (int i = 0; i < n; i++) {
        matrixMultiply(result, input_copy, temp1, dim);
        
        // 交换指针以避免不必要的复制
        double* temp_ptr = result;
        result = temp1;
        temp1 = temp_ptr;
    }
    
    // 复制结果
    memcpy(h_output, result, dim * dim * sizeof(double));
    
    // 释放内存
    if (result != identity) delete[] result;
    else delete[] temp1;
    
    delete[] identity;
    delete[] temp2;
    delete[] input_copy;
    
    // 计算用时
    auto end_time = chrono::high_resolution_clock::now();
    auto duration = chrono::duration_cast<chrono::milliseconds>(end_time - start_time).count();
    
    return static_cast<double>(duration) / 1000.0; // 转换为秒
}

int main() {
    cout << "CPU版本矩阵幂计算" << endl;
    
    // 测试不同的矩阵大小
    int sizes[] = {256, 512, 1024};  // CPU计算更大尺寸会非常慢
    int selectedSize = sizes[0];     // 默认使用较小的矩阵
    
    // 询问用户是否要测试不同大小
    char testDifferentSizes;
    cout << "Would you like to test different matrix sizes? (y/n): ";
    cin >> testDifferentSizes;
    
    if (testDifferentSizes == 'y' || testDifferentSizes == 'Y') {
        cout << "Select matrix size:" << endl;
        cout << "1) 256x256 (default)" << endl;
        cout << "2) 512x512" << endl;
        cout << "3) 1024x1024 (警告：CPU计算可能很慢)" << endl;
        int choice;
        cout << "Enter choice (1-3): ";
        cin >> choice;
        if (choice >= 1 && choice <= 3) {
            selectedSize = sizes[choice-1];
            cout << "Selected size: " << selectedSize << "x" << selectedSize << endl;
        }
    }
    
    cout << "Matrix size: " << selectedSize << "x" << selectedSize << endl;
    
    // 动态分配内存
    double* h_A = new double[selectedSize * selectedSize];
    double* h_result = new double[selectedSize * selectedSize]();
    
    // 初始化矩阵 A
    initializeMatrix(h_A, selectedSize);
    
    // 输入幂次
    int n;
    cout << "\nEnter power n: ";
    cin >> n;
    
    // 统计多次运行的平均时间以获得稳定性能评估
    int runs = 1; // CPU版本运行一次即可，因为很慢
    double total_time = 0.0;
    
    for (int i = 0; i < runs; i++) {
        cout << "Computing matrix power..." << endl;
        double exec_time = matrixPowerCPU(h_A, h_result, selectedSize, n);
        total_time += exec_time;
        cout << "Run " << (i+1) << ": " << exec_time << " seconds" << endl;
    }
    
    double avg_time = total_time / runs;
    cout << "Average time over " << runs << " runs: " << avg_time << " seconds" << endl;
    
    // 计算并显示性能
    double gflops = (2.0 * selectedSize * selectedSize * selectedSize * n) / (avg_time * 1e9);
    cout << "Performance: " << gflops << " TFLOPS" << endl;
    
    // 可选：打印结果矩阵的一小角进行验证
    //printMatrixCorner(h_result, selectedSize, "Result Matrix");
    
    // 释放内存
    delete[] h_A;
    delete[] h_result;
    
    return 0;
}