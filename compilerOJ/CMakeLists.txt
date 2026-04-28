cmake_minimum_required(VERSION 3.14)
project(compiler)

set(CMAKE_CXX_STANDARD 14)

add_executable(1 1.cpp)
add_executable(3 3.cpp)
add_executable(2 2.cpp 2.1.cpp 2.2.cpp)
add_executable(1_ds 1_ds.cpp)
