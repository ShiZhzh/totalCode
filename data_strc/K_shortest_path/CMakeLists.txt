cmake_minimum_required(VERSION 3.31)
project(K_shortest_path)

set(CMAKE_CXX_STANDARD 26)

add_executable(K_shortest_path main.cpp run.cpp
        src/solve.cpp
        src/solve.h)