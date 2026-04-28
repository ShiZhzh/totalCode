cmake_minimum_required(VERSION 3.31)
project(socket)

set(CMAKE_CXX_STANDARD 20)

add_executable(socket main.cpp)

add_executable(tcp tcp_srv.cpp)
add_executable(udp udp_srv.cpp)
add_executable(tcp_clt tcp_clt.cpp)
add_executable(udp_clt udp_clt.cpp)