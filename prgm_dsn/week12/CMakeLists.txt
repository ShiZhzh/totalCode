cmake_minimum_required(VERSION 3.31)
project(week12)

set(CMAKE_CXX_STANDARD 20)

add_executable(week12 main.cpp)

add_executable(01_bag 01_bag.cpp)
add_executable(full_bag full_bag.cpp)
add_executable(multi_bag multi_bag.cpp)
add_executable(group_bag group_bag.cpp)
add_executable(large_bag large_bag.cpp)