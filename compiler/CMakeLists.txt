cmake_minimum_required(VERSION 4.2)
project(compiler)

set(CMAKE_CXX_STANDARD 20)

add_executable(compiler main.cpp)

add_executable(1 1.cpp)
add_executable(2 2.cpp)
add_executable(3 3.cpp)
add_executable(3_ 3_.cpp)
add_executable(1_ 1_.cpp)