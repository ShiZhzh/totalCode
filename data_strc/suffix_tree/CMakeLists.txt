cmake_minimum_required(VERSION 3.30)
project(suffix_tree)

set(CMAKE_CXX_STANDARD 20)

add_executable(suffix_tree main.cpp src/suffix_tree.h src/suffix_tree.cpp)
add_executable(test test.cpp src/suffix_tree.h src/suffix_tree.cpp)