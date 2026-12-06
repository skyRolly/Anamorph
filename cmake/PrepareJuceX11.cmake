# ADR-0083. Work from the immutable Git tree in a build-owned directory.
# Native JUCE sources and explicit comparison checkouts are never patched in place.
function(anamorph_prepare_juce_x11 upstream result)
    set(${result} "${upstream}" PARENT_SCOPE)
    if(NOT CMAKE_SYSTEM_NAME STREQUAL "Linux")
        return()
    endif()

    set(base 654bdbc7a9db0dae90849b44abe91f339e9f0768)
    file(REAL_PATH "${upstream}" upstream)
    find_package(Git QUIET)
    if(Git_FOUND)
        execute_process(COMMAND "${GIT_EXECUTABLE}" -C "${upstream}" rev-parse --show-toplevel HEAD
            OUTPUT_VARIABLE identity OUTPUT_STRIP_TRAILING_WHITESPACE
            RESULT_VARIABLE result_code ERROR_QUIET TIMEOUT 10)
    endif()
    if(NOT Git_FOUND OR NOT "${result_code}" STREQUAL "0" OR NOT identity STREQUAL "${upstream}\n${base}")
        # FetchContent still applies the existing post-configuration
        # provenance gate to this path. Never patch an unverified source.
        message(STATUS "Anamorph: JUCE comparison source has no ordered X11 dispatch receipt")
        return()
    endif()

    set(patch "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/patches/juce-9.0.6-ordered-x11.patch")
    set(expected 499005b2736623bfeddde6efab3186feb9c606eaf01cd168735397f425525d52)
    file(SHA256 "${patch}" patch_hash)
    if(NOT patch_hash STREQUAL expected)
        message(FATAL_ERROR "Anamorph: ordered X11 patch checksum differs from ADR-0083")
    endif()
    set(effective "${CMAKE_BINARY_DIR}/juce-x11-${base}-${patch_hash}")
    if(NOT EXISTS "${effective}/anamorph-effective-juce.txt")
        set(staging "${effective}.staging")
        set(archive "${effective}.tar")
        file(REMOVE_RECURSE "${staging}")
        file(MAKE_DIRECTORY "${staging}")
        execute_process(COMMAND "${GIT_EXECUTABLE}" -C "${upstream}" archive --format=tar --output=${archive} "${base}"
            COMMAND_ERROR_IS_FATAL ANY)
        file(ARCHIVE_EXTRACT INPUT "${archive}" DESTINATION "${staging}")
        file(REMOVE "${archive}")
        execute_process(COMMAND "${CMAKE_COMMAND}" -E env "GIT_CEILING_DIRECTORIES=${CMAKE_BINARY_DIR}"
            "${GIT_EXECUTABLE}" -c core.whitespace=cr-at-eol apply --unidiff-zero --whitespace=error "${patch}"
            WORKING_DIRECTORY "${staging}" COMMAND_ERROR_IS_FATAL ANY)
        file(WRITE "${staging}/anamorph-effective-juce.txt" "${base}\n${patch_hash}\n")
        file(RENAME "${staging}" "${effective}")
    endif()
    file(READ "${effective}/anamorph-effective-juce.txt" receipt)
    if(NOT receipt STREQUAL "${base}\n${patch_hash}\n")
        message(FATAL_ERROR "Anamorph: unexpected effective JUCE X11 receipt")
    endif()
    # Verify the applied bytes, including on an existing configured build.
    foreach(source_receipt IN ITEMS
        "1b052da7f76a04a0c3e634e32e39fb1a1e66074a867393034f299691177bf774|modules/juce_gui_basics/keyboard/juce_KeyPress.h"
        "f033946c841561436e4d4dae97e236594bd8ae1d8105dab875fd312ca6386f07|modules/juce_gui_basics/native/juce_XWindowSystem_linux.cpp"
        "f43d5aef8607ac695299bdf745bc27e1d28fd9776b298365daf889970d2e0480|modules/juce_gui_basics/native/juce_XWindowSystem_linux.h"
    )
        string(REPLACE "|" ";" source_receipt "${source_receipt}")
        list(GET source_receipt 0 expected_hash)
        list(GET source_receipt 1 relative_source)
        file(SHA256 "${effective}/${relative_source}" source_hash)
        if(NOT source_hash STREQUAL expected_hash)
            message(FATAL_ERROR "Anamorph: invalid effective JUCE source ${relative_source}")
        endif()
    endforeach()
    message(STATUS "Anamorph: effective JUCE X11 source ${base} plus SHA-256 ${patch_hash}")
    set(${result} "${effective}" PARENT_SCOPE)
endfunction()
