# ADR-0083. Work from the immutable Git tree in a build-owned directory.
# Native JUCE sources and explicit comparison checkouts are never patched in place.
function(anamorph_prepare_juce_x11 upstream unpatched_binary source_result binary_result)
    set(${source_result} "${upstream}" PARENT_SCOPE)
    set(${binary_result} "${unpatched_binary}" PARENT_SCOPE)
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

    execute_process(COMMAND "${GIT_EXECUTABLE}" --no-optional-locks -C "${upstream}"
        status --porcelain=v1 --untracked-files=normal
        OUTPUT_VARIABLE changes OUTPUT_STRIP_TRAILING_WHITESPACE
        RESULT_VARIABLE status_code ERROR_QUIET TIMEOUT 10)
    if(NOT "${status_code}" STREQUAL "0" OR NOT changes STREQUAL "")
        message(FATAL_ERROR "Anamorph: the pinned Linux JUCE checkout must be clean before preparing the ordered X11 patch. Use a clean checkout or an explicitly committed alternative source for comparisons.")
    endif()

    set(patch "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/patches/juce-9.0.6-ordered-x11.patch")
    set(expected 58a72c28f96644358bccd10e852e2245f197e2bde1c8fd9f0dac3e23470549b7)
    file(SHA256 "${patch}" patch_hash)
    if(NOT patch_hash STREQUAL expected)
        message(FATAL_ERROR "Anamorph: ordered X11 patch checksum differs from ADR-0083")
    endif()
    # Keep the existing vendor-only sanitizer path classification.
    set(identity_dir "${CMAKE_BINARY_DIR}/juce-x11-${base}-${patch_hash}")
    set(effective "${identity_dir}/juce-src")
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
        "8b35a71b86e93ad5dbfcc394cf8105d1d5be53ff9f70ed4417e2cbef660a2305|modules/juce_gui_basics/native/juce_XWindowSystem_linux.cpp"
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
    set(${source_result} "${effective}" PARENT_SCOPE)
    # juceaide configures its tools against the same source in a nested cache.
    set(${binary_result} "${identity_dir}/juce-build" PARENT_SCOPE)
endfunction()
