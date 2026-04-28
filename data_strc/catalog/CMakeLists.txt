cmake_minimum_required(VERSION 3.30)
project(catalog)

set(CMAKE_CXX_STANDARD 20)

add_executable(catalog main.cpp
        src/catalog.h
        src/catalog.cpp
        tool/error.h
        tool/tool.h
        run.cpp)
