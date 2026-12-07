cmake_minimum_required(VERSION 3.20)
project(vehicle_controller LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_library(vehicle_core
    core/src/core.cpp
)
target_include_directories(vehicle_core PUBLIC core/include)

include(CTest)
if(BUILD_TESTING)
    add_executable(test_core tests/cpp/test_core.cpp)
    target_link_libraries(test_core PRIVATE vehicle_core)
    add_test(NAME test_core COMMAND test_core)
endif()
