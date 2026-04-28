cmake_minimum_required(VERSION 3.30)
project(week8)

set(CMAKE_CXX_STANDARD 20)

add_executable(week8 main.cpp)

add_executable(vegetable_vendor vegetable_vendor.cpp)
add_executable(buy_veg buy_veg.cpp)
add_executable(wormhole wormhole.cpp)
add_executable(trip_cost trip_cost.cpp)
add_executable(cargo_trans cargo_trans.cpp)