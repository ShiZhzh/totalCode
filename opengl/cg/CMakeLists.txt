cmake_minimum_required(VERSION 3.10)
project(cg)

set(CMAKE_CXX_STANDARD 20)
INCLUDE_DIRECTORIES(${PROJECT_SOURCE_DIR}/include)

add_executable(main  main.cpp src/glad.c)
target_link_libraries(main ${PROJECT_SOURCE_DIR}/lib/glfw3.dll)

add_executable(test_gpu  test_gpu.cpp src/glad.c)
target_link_libraries(test_gpu  ${CMAKE_CURRENT_SOURCE_DIR}/lib/libglfw3.a opengl32 gdi32 user32 kernel32)

add_executable(exp0_test  exp0/text.cpp src/glad.c)
target_link_libraries(exp0_test ${PROJECT_SOURCE_DIR}/lib/glfw3.dll)

add_executable(exp0  ./exp0/exp0.cpp src/glad.c)
target_link_libraries(exp0  ${CMAKE_CURRENT_SOURCE_DIR}/lib/libglfw3.a opengl32 gdi32 user32 kernel32)

add_executable(exp0_glad exp0/exp0_glad.cpp src/glad.c)
target_link_libraries(exp0_glad  ${CMAKE_CURRENT_SOURCE_DIR}/lib/libglfw3.a opengl32 gdi32 user32 kernel32)

add_executable(exp0_template  ./exp0/exp0_template.cpp src/glad.c)
target_link_libraries(exp0_template ${CMAKE_CURRENT_SOURCE_DIR}/lib/libglfw3.a opengl32 gdi32 user32 kernel32)

add_executable(exp1  ./exp1/exp1.cpp src/glad.c)
target_link_libraries(exp1  ${CMAKE_CURRENT_SOURCE_DIR}/lib/libglfw3.a opengl32 gdi32 user32 kernel32)

add_executable(exp1_template  ./exp1/exp1_template.cpp src/glad.c)
target_link_libraries(exp1_template ${CMAKE_CURRENT_SOURCE_DIR}/lib/libglfw3.a opengl32 gdi32 user32 kernel32)

add_executable(exp1_test  ./exp1/test.cpp src/glad.c)
target_link_libraries(exp1_test  ${CMAKE_CURRENT_SOURCE_DIR}/lib/libglfw3.a opengl32 gdi32 user32 kernel32)

add_executable(exp2  ./exp2/exp2.cpp src/glad.c exp2/exp2.h)
target_link_libraries(exp2  ${CMAKE_CURRENT_SOURCE_DIR}/lib/libglfw3.a opengl32 gdi32 user32 kernel32)

add_executable(exp2_template  ./exp2/exp2_template.cpp src/glad.c)
target_link_libraries(exp2_template ${CMAKE_CURRENT_SOURCE_DIR}/lib/libglfw3.a opengl32 gdi32 user32 kernel32)

add_executable(exp2_test  ./exp2/test.cpp src/glad.c)
target_link_libraries(exp2_test  ${CMAKE_CURRENT_SOURCE_DIR}/lib/libglfw3.a opengl32 gdi32 user32 kernel32)

add_executable(exp3 ./exp3/exp3.cpp src/glad.c)
target_link_libraries(exp3  ${CMAKE_CURRENT_SOURCE_DIR}/lib/libglfw3.a opengl32 gdi32 user32 kernel32)

add_executable(exp4 ./exp4/exp4.cpp src/glad.c)
target_link_libraries(exp4  ${CMAKE_CURRENT_SOURCE_DIR}/lib/libglfw3.a opengl32 gdi32 user32 kernel32)

add_executable(exp5 ./exp5/exp5.cpp src/glad.c)
target_link_libraries(exp5  ${CMAKE_CURRENT_SOURCE_DIR}/lib/libglfw3.a opengl32 gdi32 user32 kernel32)

add_executable(exp5_0 ./exp5/exp5_0.cpp src/glad.c)
target_link_libraries(exp5_0  ${CMAKE_CURRENT_SOURCE_DIR}/lib/libglfw3.a opengl32 gdi32 user32 kernel32 )
