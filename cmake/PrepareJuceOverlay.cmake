include("${CMAKE_CURRENT_LIST_DIR}/IsolateJuceGit.cmake")

# Hash paths and types as well as bytes. The receipt describes the inventory
# and is validated separately, so it is excluded from its own digest.
function(anamorph_juce_inventory source result)
    string(REGEX REPLACE "([][*?])" "[\\1]" glob_root "${source}")
    file(GLOB_RECURSE entries LIST_DIRECTORIES TRUE RELATIVE "${source}" "${glob_root}/*")
    if(NOT entries)
        message(FATAL_ERROR "Anamorph: empty JUCE source inventory at ${source}.")
    endif()
    list(SORT entries)
    set(manifest "")
    foreach(entry IN LISTS entries)
        if(entry STREQUAL "anamorph-effective-juce.txt")
            continue()
        endif()
        set(path "${source}/${entry}")
        if(IS_SYMLINK "${path}")
            file(READ_SYMLINK "${path}" target)
            string(SHA256 digest "${target}")
            set(kind symlink)
        elseif(IS_DIRECTORY "${path}")
            set(digest "")
            set(kind directory)
        else()
            file(SHA256 "${path}" digest)
            set(kind file)
        endif()
        string(SHA256 path_digest "${entry}")
        string(APPEND manifest "${kind} ${path_digest} ${digest}\n")
    endforeach()
    string(SHA256 sha "${manifest}")
    set(${result} "${sha}" PARENT_SCOPE)
endfunction()

function(anamorph_juce_check_staging verification operation code error)
    if(NOT code STREQUAL "0")
        file(REMOVE_RECURSE "${verification}")
        message(FATAL_ERROR "Anamorph: cannot ${operation} for effective JUCE source (${code}).\n${error}")
    endif()
endfunction()

# ADR-0083. Work from the immutable Git tree in a build-owned directory.
# Native JUCE sources and explicit comparison checkouts are never patched in place.
function(anamorph_prepare_juce_overlay upstream unpatched_binary source_result binary_result)
    set(${source_result} "${upstream}" PARENT_SCOPE)
    set(${binary_result} "${unpatched_binary}" PARENT_SCOPE)
    if(CMAKE_SYSTEM_NAME STREQUAL "Linux")
        set(overlay x11)
        set(platform X11)
        set(host Linux)
        set(patch_name juce-9.0.6-ordered-x11.patch)
        set(patch_hash 7f2dfe7fad1668fd2c450c01847a1daddc1a84f5cd95fb4f5423263b0d3cb97d)
        set(marker modules/juce_gui_basics/native/juce_X11OrderedConfirmation_linux.h)
    elseif(CMAKE_SYSTEM_NAME STREQUAL "Darwin")
        set(overlay darwin)
        set(platform Darwin)
        set(host macOS)
        set(patch_name juce-9.0.6-darwin-ordered-confirmation.patch)
        set(patch_hash e07e6e2783c3d13dfc132a4dc4cb46fd2eec4943f3f0d7a56322db05633f1015)
        set(marker modules/juce_gui_basics/keyboard/juce_KeyPress.h)
        set(marker_definition "^[ 	]*#[ 	]*define[ 	]+JUCE_ANAMORPH_ORDERED_DARWIN_CONFIRMATION[ 	]+1[ 	]*$")
    elseif(CMAKE_SYSTEM_NAME STREQUAL "Windows")
        set(overlay windows)
        set(platform Windows)
        set(host Windows)
        set(patch_name juce-9.0.6-windows-ordered-confirmation.patch)
        set(patch_hash 66ea2d8f7a411514a59dc128c9f0a06bf7cc3a9ac8a987e976f75b6a543e7a45)
        set(marker modules/juce_gui_basics/keyboard/juce_KeyPress.h)
        set(marker_definition "^[ 	]*#[ 	]*define[ 	]+JUCE_ANAMORPH_ORDERED_WINDOWS_CONFIRMATION[ 	]+1[ 	]*$")
    else()
        return()
    endif()

    set(base 654bdbc7a9db0dae90849b44abe91f339e9f0768)
    file(REAL_PATH "${upstream}" upstream)
    if(EXISTS "${upstream}/anamorph-effective-juce.txt" OR IS_SYMLINK "${upstream}/anamorph-effective-juce.txt")
        message(FATAL_ERROR "Anamorph: select the original JUCE Git checkout when configuring this dependency.")
    endif()
    if(NOT EXISTS "${upstream}/.git" AND NOT IS_SYMLINK "${upstream}/.git")
        message(STATUS "Anamorph: non-Git JUCE source has no ordered ${platform} dispatch receipt")
        return()
    endif()
    find_package(Git QUIET)
    set(identity_failure "Anamorph: cannot verify JUCE source Git identity at ${upstream}.")
    if(NOT Git_FOUND)
        message(FATAL_ERROR "${identity_failure} Git is required to verify the JUCE checkout.")
    endif()
    anamorph_juce_git_environment(isolated_git_env)
    if(CMAKE_HOST_WIN32)
        # The complete staged inventory includes paths beyond Win32's default limit.
        set(git_path_options -c core.longpaths=true)
    endif()
    set(source_git ${isolated_git_env} GIT_NO_REPLACE_OBJECTS=1 "${GIT_EXECUTABLE}" ${git_path_options})
    execute_process(COMMAND ${source_git} -C "${upstream}" rev-parse --show-toplevel HEAD
        OUTPUT_VARIABLE identity OUTPUT_STRIP_TRAILING_WHITESPACE
        RESULT_VARIABLE result_code ERROR_VARIABLE identity_error TIMEOUT 10)
    if(result_code MATCHES "timeout")
        message(FATAL_ERROR "${identity_failure} JUCE checkout identity query timed out.")
    elseif(NOT result_code STREQUAL "0")
        message(FATAL_ERROR "${identity_failure} JUCE checkout identity query failed: ${result_code}\n${identity_error}")
    endif()
    string(FIND "${identity}" "\n" separator REVERSE)
    if(separator LESS 0)
        message(FATAL_ERROR "${identity_failure} incomplete JUCE checkout identity.")
    endif()
    math(EXPR head_start "${separator} + 1")
    string(SUBSTRING "${identity}" 0 "${separator}" git_root)
    string(SUBSTRING "${identity}" "${head_start}" -1 head)
    string(LENGTH "${head}" head_length)
    if(NOT git_root STREQUAL upstream OR NOT head MATCHES "^[0-9a-f]+$"
            OR (NOT head_length EQUAL 40 AND NOT head_length EQUAL 64))
        message(FATAL_ERROR "${identity_failure} invalid JUCE checkout identity.")
    endif()
    if(NOT head STREQUAL base)
        # FetchContent still applies the existing post-configuration
        # provenance gate to this path. Never patch an unverified source.
        message(STATUS "Anamorph: JUCE comparison source has no ordered ${platform} dispatch receipt")
        return()
    endif()

    # ls-files -v marks skipped paths with S and assume-unchanged paths
    # with lowercase tags. Status alone can miss edits to those paths.
    execute_process(COMMAND ${source_git} --no-optional-locks -C "${upstream}" ls-files -v
        OUTPUT_VARIABLE index_entries RESULT_VARIABLE index_code ERROR_VARIABLE index_error TIMEOUT 10)
    if(NOT index_code STREQUAL "0")
        message(FATAL_ERROR "Anamorph: cannot verify pinned JUCE index flags at ${upstream}: ${index_code}\n${index_error}")
    endif()
    if(index_entries MATCHES "(^|\n)[Sa-z] ")
        message(FATAL_ERROR "Anamorph: pinned JUCE index contains assume-unchanged or skip-worktree entries at ${upstream}. Use a complete, clean checkout with visible local edits.")
    endif()
    execute_process(COMMAND ${source_git} --no-optional-locks -C "${upstream}"
        status --porcelain=v1 --untracked-files=normal
        OUTPUT_VARIABLE changes OUTPUT_STRIP_TRAILING_WHITESPACE
        RESULT_VARIABLE status_code ERROR_QUIET TIMEOUT 10)
    if(NOT "${status_code}" STREQUAL "0" OR NOT changes STREQUAL "")
        message(FATAL_ERROR "Anamorph: the pinned ${host} JUCE checkout must be clean before preparing the ordered ${platform} patch. Use a clean checkout or an explicitly committed alternative source for comparisons.")
    endif()

    set(patch "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/patches/${patch_name}")
    # Visual Studio's nested helper and compiler probes need room for their
    # tracking paths. Bind both complete hashes while keeping the Windows root short.
    if(platform STREQUAL "Windows")
        string(SHA256 identity "${base}:${patch_hash}")
    else()
        set(identity "${base}-${patch_hash}")
    endif()
    # Keep the existing vendor-only sanitizer path classification.
    set(identity_dir "${CMAKE_BINARY_DIR}/juce-${overlay}-${identity}")
    set(effective "${identity_dir}/juce-src")
    if(IS_SYMLINK "${identity_dir}" OR IS_SYMLINK "${effective}"
            OR (EXISTS "${effective}" AND NOT IS_DIRECTORY "${effective}"))
        message(FATAL_ERROR "Anamorph: invalid prepared JUCE directory ${effective}. Move the affected identity directory aside and configure again.")
    endif()
    file(MAKE_DIRECTORY "${identity_dir}")
    file(LOCK "${identity_dir}/prepare.lock" GUARD FUNCTION TIMEOUT 30)

    # Derive the expectation independently on every configuration. In
    # particular, a receipt from a retained directory cannot bless its files.
    string(RANDOM LENGTH 12 ALPHABET 0123456789abcdef verification_id)
    set(verification "${identity_dir}/verify-${verification_id}")
    set(staging "${verification}/source")
    set(archive "${verification}/upstream.tar")
    set(staged_patch "${verification}/${patch_name}")
    file(MAKE_DIRECTORY "${staging}")
    # Apply exactly the bytes checked here even if a checkout changes the
    # project patch while this configuration is in progress.
    file(COPY_FILE "${patch}" "${staged_patch}")
    file(SHA256 "${staged_patch}" staged_patch_hash)
    if(NOT staged_patch_hash STREQUAL patch_hash)
        file(REMOVE_RECURSE "${verification}")
        message(FATAL_ERROR "Anamorph: ordered ${platform} patch checksum differs from ADR-0083")
    endif()
    # Git archive consults repository-local export attributes even when the
    # checkout is clean. Use only the verified object database in a repository
    # with its own empty attributes and configuration.
    execute_process(COMMAND ${source_git} -C "${upstream}" rev-parse --git-path objects
        OUTPUT_VARIABLE object_path OUTPUT_STRIP_TRAILING_WHITESPACE
        RESULT_VARIABLE stage_code ERROR_VARIABLE stage_error)
    anamorph_juce_check_staging("${verification}" "locate upstream Git objects" "${stage_code}" "${stage_error}")
    file(REAL_PATH "${object_path}" object_path BASE_DIRECTORY "${upstream}")
    set(archive_repo "${verification}/archive.git")
    set(archive_git ${isolated_git_env} --unset=GIT_DEFAULT_HASH GIT_NO_REPLACE_OBJECTS=1
        GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_ATTR_NOSYSTEM=1 "${GIT_EXECUTABLE}" ${git_path_options})
    execute_process(COMMAND ${archive_git} init --bare --quiet --object-format=sha1 --template= "${archive_repo}"
        RESULT_VARIABLE stage_code ERROR_VARIABLE stage_error)
    anamorph_juce_check_staging("${verification}" "initialize the Git archive repository" "${stage_code}" "${stage_error}")
    # Git's alternates parser treats a CR as part of the object path.
    file(CONFIGURE OUTPUT "${archive_repo}/objects/info/alternates"
        CONTENT "@object_path@\n" @ONLY NEWLINE_STYLE LF)
    execute_process(COMMAND ${archive_git} "--git-dir=${archive_repo}"
        -c core.attributesFile=/dev/null archive --format=tar --output=${archive} "${base}"
        RESULT_VARIABLE stage_code ERROR_VARIABLE stage_error)
    anamorph_juce_check_staging("${verification}" "archive the pinned Git tree" "${stage_code}" "${stage_error}")
    file(ARCHIVE_EXTRACT INPUT "${archive}" DESTINATION "${staging}")
    set(staging_git ${archive_git} "--git-dir=${archive_repo}" "--work-tree=${staging}" -c core.bare=false)
    execute_process(COMMAND ${staging_git}
        -c core.whitespace=cr-at-eol apply --unidiff-zero --whitespace=error "${staged_patch}"
        WORKING_DIRECTORY "${staging}" RESULT_VARIABLE stage_code ERROR_VARIABLE stage_error)
    anamorph_juce_check_staging("${verification}" "apply the ordered ${platform} patch" "${stage_code}" "${stage_error}")
    if(NOT EXISTS "${staging}/${marker}" OR IS_SYMLINK "${staging}/${marker}"
            OR IS_DIRECTORY "${staging}/${marker}")
        file(REMOVE_RECURSE "${verification}")
        message(FATAL_ERROR "Anamorph: the ordered ${platform} patch did not produce its staging source.")
    endif()
    if(DEFINED marker_definition)
        file(STRINGS "${staging}/${marker}" definition REGEX "${marker_definition}" LIMIT_COUNT 1)
        if(NOT definition)
            file(REMOVE_RECURSE "${verification}")
            message(FATAL_ERROR "Anamorph: the ordered ${platform} patch did not install its staging source marker.")
        endif()
    endif()
    anamorph_juce_inventory("${staging}" expected_inventory)
    file(WRITE "${staging}/anamorph-effective-juce.txt" "${base}\n${patch_hash}\n${expected_inventory}\n")

    if(EXISTS "${effective}")
        # Compare file modes as well, and reject non-regular files before
        # hashing the retained inventory. No project diff drivers are used.
        execute_process(COMMAND ${staging_git}
            -c core.autocrlf=false diff --no-index --no-ext-diff --no-textconv
            --no-renames --name-status -- "${staging}" "${effective}"
            WORKING_DIRECTORY "${verification}"
            RESULT_VARIABLE compare_code OUTPUT_VARIABLE differences ERROR_VARIABLE compare_error)
        if(compare_code STREQUAL "0")
            anamorph_juce_inventory("${effective}" retained_inventory)
        endif()
        file(REMOVE_RECURSE "${verification}")
        if(NOT compare_code STREQUAL "0" OR NOT retained_inventory STREQUAL expected_inventory)
            message(FATAL_ERROR "Anamorph: effective JUCE source integrity mismatch at ${effective}. Move the affected identity directory aside and configure again.\n${differences}${compare_error}")
        endif()
    else()
        # The identity lock serializes preparation of this source directory.
        if(EXISTS "${effective}" OR IS_SYMLINK "${effective}")
            file(REMOVE_RECURSE "${verification}")
            message(FATAL_ERROR "Anamorph: prepared JUCE source appeared during preparation at ${effective}. Reconfigure to verify it.")
        endif()
        file(RENAME "${staging}" "${effective}" RESULT published)
        file(REMOVE_RECURSE "${verification}")
        if(NOT published STREQUAL "0")
            message(FATAL_ERROR "Anamorph: unable to publish the prepared JUCE source at ${effective}: ${published}")
        endif()
    endif()
    message(STATUS "Anamorph: effective JUCE ${platform} source ${base} plus SHA-256 ${patch_hash}, inventory ${expected_inventory}")
    set(${source_result} "${effective}" PARENT_SCOPE)
    # juceaide configures its tools against the same source in a nested cache.
    set(${binary_result} "${identity_dir}/juce-build" PARENT_SCOPE)
endfunction()
