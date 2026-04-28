cmake_minimum_required(VERSION 4.1)
project(algorithm)

set(CMAKE_CXX_STANDARD 20)

add_executable(algorithm main.cpp)

add_executable(quick_sort basic/quick_sort.cpp)
add_executable(merge_sort basic/merge_sort.cpp)
add_executable(count_inversions basic/count_inversions.cpp)
add_executable(binary_search basic/binary_search.cpp)
add_executable(quick_read_print basic/quick_read_print.cpp)