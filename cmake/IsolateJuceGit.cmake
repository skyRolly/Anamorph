include_guard(GLOBAL)

# Git hooks and commands such as rebase export routing for the caller.
# Queries must use the selected JUCE checkout and its immutable objects.
function(anamorph_juce_git_environment result)
    set(${result} "${CMAKE_COMMAND}" -E env --unset=GIT_DIR --unset=GIT_COMMON_DIR
        --unset=GIT_WORK_TREE --unset=GIT_IMPLICIT_WORK_TREE --unset=GIT_INDEX_FILE
        --unset=GIT_PREFIX --unset=GIT_CEILING_DIRECTORIES --unset=GIT_NAMESPACE
        --unset=GIT_OBJECT_DIRECTORY --unset=GIT_ALTERNATE_OBJECT_DIRECTORIES
        --unset=GIT_GRAFT_FILE --unset=GIT_SHALLOW_FILE --unset=GIT_REPLACE_REF_BASE
        --unset=GIT_ATTR_SOURCE --unset=GIT_CONFIG --unset=GIT_CONFIG_PARAMETERS
        --unset=GIT_CONFIG_COUNT PARENT_SCOPE)
endfunction()
