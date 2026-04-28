cmake_minimum_required(VERSION 3.20)
project(five_class_raylib LANGUAGES CXX)

set(CMAKE_C_STANDARD 11)
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

set(RAYLIB_VENDOR_DIR "${CMAKE_CURRENT_SOURCE_DIR}/third_party/raylib")

if(EXISTS "${RAYLIB_VENDOR_DIR}/CMakeLists.txt")
    set(BUILD_SHARED_LIBS OFF CACHE BOOL "" FORCE)
    set(BUILD_EXAMPLES OFF CACHE BOOL "" FORCE)
    set(BUILD_GAMES OFF CACHE BOOL "" FORCE)
    set(USE_EXTERNAL_GLFW OFF CACHE STRING "" FORCE)
    add_subdirectory("${RAYLIB_VENDOR_DIR}" "${CMAKE_BINARY_DIR}/raylib")
endif()

add_executable(five_class_raylib
    src/main.cpp
    src/app.cpp
    src/game_state.cpp
    src/ai.cpp
    src/replay.cpp
)

target_include_directories(five_class_raylib PRIVATE src)

if(NOT TARGET raylib AND NOT TARGET raylib::raylib)
    find_package(raylib CONFIG QUIET)
endif()

if(NOT TARGET raylib AND NOT TARGET raylib::raylib)
    find_package(raylib QUIET)
endif()

if(NOT TARGET raylib AND NOT TARGET raylib::raylib)
    find_package(PkgConfig QUIET)
    if(PkgConfig_FOUND)
        pkg_check_modules(RAYLIB QUIET IMPORTED_TARGET raylib)
    endif()
endif()

if(TARGET raylib)
    target_link_libraries(five_class_raylib PRIVATE raylib)
elseif(TARGET raylib::raylib)
    target_link_libraries(five_class_raylib PRIVATE raylib::raylib)
elseif(TARGET raylib_static)
    target_link_libraries(five_class_raylib PRIVATE raylib_static)
elseif(TARGET PkgConfig::RAYLIB)
    target_link_libraries(five_class_raylib PRIVATE PkgConfig::RAYLIB)
else()
    set(RAYLIB_INCLUDE_DIR "" CACHE PATH "Path to the raylib include directory")
    set(RAYLIB_LIBRARY "" CACHE FILEPATH "Path to the raylib library file")

    if(NOT RAYLIB_INCLUDE_DIR OR NOT RAYLIB_LIBRARY)
        message(FATAL_ERROR
            "raylib was not found automatically. "
            "Either install it so CMake/pkg-config can find it, or set "
            "RAYLIB_INCLUDE_DIR and RAYLIB_LIBRARY manually."
        )
    endif()

    target_include_directories(five_class_raylib PRIVATE "${RAYLIB_INCLUDE_DIR}")
    target_link_libraries(five_class_raylib PRIVATE "${RAYLIB_LIBRARY}")
endif()
