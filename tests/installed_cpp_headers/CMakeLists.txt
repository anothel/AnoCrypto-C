cmake_minimum_required(VERSION 3.16)
project(AnoCryptoCInstalledCppHeaders LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_NO_SYSTEM_FROM_IMPORTED ON)

foreach(input IN ITEMS ANO_CRYPTO_SDK_PREFIX AnoCryptoC_DIR)
    if(NOT IS_ABSOLUTE "${${input}}" OR NOT IS_DIRECTORY "${${input}}")
        message(FATAL_ERROR "${input} must name an existing absolute directory")
    endif()
endforeach()

get_filename_component(sdk_prefix "${ANO_CRYPTO_SDK_PREFIX}" REALPATH)
get_filename_component(config_dir "${AnoCryptoC_DIR}" REALPATH)
set(expected_config "${config_dir}/AnoCryptoCConfig.cmake")
set(version_config "${config_dir}/AnoCryptoCConfigVersion.cmake")
set(expected_include_root "${sdk_prefix}/include")
set(public_headers_dir "${expected_include_root}/anocrypto")
foreach(config IN ITEMS "${expected_config}" "${version_config}")
    if(NOT EXISTS "${config}" OR IS_DIRECTORY "${config}")
        message(FATAL_ERROR "Missing installed package file: ${config}")
    endif()
endforeach()
if(NOT IS_DIRECTORY "${public_headers_dir}")
    message(FATAL_ERROR "Missing installed public header directory: ${public_headers_dir}")
endif()

foreach(path IN ITEMS "${expected_config}" "${version_config}" "${public_headers_dir}")
    get_filename_component(resolved_path "${path}" REALPATH)
    file(RELATIVE_PATH relative_path "${sdk_prefix}" "${resolved_path}")
    if(NOT resolved_path STREQUAL path OR
       relative_path MATCHES "^\\.\\.(/|$)" OR IS_ABSOLUTE "${relative_path}")
        message(FATAL_ERROR "Package path must resolve inside the installed SDK: ${path}")
    endif()
endforeach()

find_package(AnoCryptoC 0.1.0 EXACT CONFIG REQUIRED
    CONFIGS AnoCryptoCConfig.cmake
    PATHS "${config_dir}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
get_filename_component(resolved_config "${AnoCryptoC_CONFIG}" REALPATH)
if(NOT resolved_config STREQUAL expected_config)
    message(FATAL_ERROR "Expected config '${expected_config}', got '${resolved_config}'")
endif()

if(NOT TARGET AnoCryptoC::AnoCryptoC)
    message(FATAL_ERROR "Missing installed target AnoCryptoC::AnoCryptoC")
endif()
get_target_property(imported AnoCryptoC::AnoCryptoC IMPORTED)
get_target_property(library_type AnoCryptoC::AnoCryptoC TYPE)
get_target_property(include_roots AnoCryptoC::AnoCryptoC INTERFACE_INCLUDE_DIRECTORIES)
get_filename_component(resolved_include_root "${include_roots}" REALPATH)
if(NOT imported OR NOT library_type STREQUAL "SHARED_LIBRARY" OR
   NOT resolved_include_root STREQUAL expected_include_root)
    message(FATAL_ERROR "Expected the installed shared target with include root '${expected_include_root}'")
endif()

message(STATUS "AnoCrypto-C package config: ${resolved_config}")
message(STATUS "AnoCrypto-C public include root: ${resolved_include_root}")

set(public_headers
    anocrypto.h
    ac_status.h
    ac_version.h
    ac_build.h
    ac_module.h
    ac_selftest.h
    ac_hash.h
    ac_ocsp_certid_hash.h
    ac_hmac.h
    ac_kdf.h
    ac_aead.h
    ac_drbg.h
    ac_random.h
    ac_csp.h
    ac_key.h
    ac_signature.h
    ac_cipher.h
    ac_cmac.h)

foreach(header IN LISTS public_headers)
    set(installed_header "${public_headers_dir}/${header}")
    if(NOT EXISTS "${installed_header}" OR IS_DIRECTORY "${installed_header}")
        message(FATAL_ERROR "Missing installed public header: ${installed_header}")
    endif()
    get_filename_component(resolved_header "${installed_header}" REALPATH)
    if(NOT resolved_header STREQUAL installed_header)
        message(FATAL_ERROR "Public header must resolve at its installed path: ${installed_header}")
    endif()

    get_filename_component(header_stem "${header}" NAME_WE)
    set(probe_name "${header_stem}_cpp_header_probe")
    set(probe_source "${CMAKE_CURRENT_BINARY_DIR}/${probe_name}.cpp")
    file(GENERATE OUTPUT "${probe_source}" CONTENT
        "#include <anocrypto/${header}>\n#include <anocrypto/${header}>\nusing ${probe_name}_t = int;\n")
    add_library("${probe_name}" OBJECT "${probe_source}")
    target_link_libraries("${probe_name}" PRIVATE AnoCryptoC::AnoCryptoC)
endforeach()
