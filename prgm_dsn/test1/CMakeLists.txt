cmake_minimum_required(VERSION 3.30)
project(test1)

set(CMAKE_CXX_STANDARD 20)

add_executable(test1 main.cpp)

add_executable(play_now play_now.cpp)
add_executable(maze maze.cpp)
add_executable(calculate calculate.cpp)
add_executable(round round.cpp)
add_executable(T1 T1.cpp)
add_executable(T2 T2.cpp)
add_executable(T3 T3.cpp)
add_executable(T4 T4.cpp)