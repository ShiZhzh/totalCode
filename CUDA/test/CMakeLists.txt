cmake_minimum_required(VERSION 3.31)
project(test CUDA)

set(CMAKE_CUDA_STANDARD 20)
set(CMAKE_CUDA_ARCHITECTURES 75 80 86)
add_executable(test main.cu)

set_target_properties(test PROPERTIES
        CUDA_SEPARABLE_COMPILATION ON)
