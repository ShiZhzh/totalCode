cmake_minimum_required(VERSION 3.20)
project(five_class LANGUAGES C CXX)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

set(BUILD_SHARED_LIBS OFF CACHE BOOL "" FORCE)
set(BUILD_EXAMPLES OFF CACHE BOOL "" FORCE)
set(BUILD_GAMES OFF CACHE BOOL "" FORCE)
set(USE_EXTERNAL_GLFW OFF CACHE STRING "" FORCE)

set(RAYLIB_VENDOR_DIR "${CMAKE_CURRENT_SOURCE_DIR}/win/third_party/raylib")

if(NOT EXISTS "${RAYLIB_VENDOR_DIR}/CMakeLists.txt")
    message(FATAL_ERROR
        "Vendored raylib was not found in win/third_party/raylib. "
        "Please restore that folder before configuring."
    )
endif()

add_subdirectory("${RAYLIB_VENDOR_DIR}" "${CMAKE_BINARY_DIR}/raylib")

add_executable(five_class
    main.cpp
    win/src/app.cpp
    win/src/game_state.cpp
    win/src/ai.cpp
    win/src/replay.cpp
)

target_include_directories(five_class PRIVATE
    win/src
)

target_link_libraries(five_class PRIVATE raylib)
