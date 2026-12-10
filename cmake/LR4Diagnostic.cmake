# ADR-0009 HD-37. Plugin formats link AnamorphDSP. Only test and diagnostic
# targets can select the candidate crossover implementation.
option(ANAMORPH_LR4_DIAGNOSTIC_TESTS "Use the deferred LR4 candidate in the DSP, State and fuzz tests" OFF)
option(ANAMORPH_LR4_DIAGNOSTIC_TOOLS "Use the deferred LR4 candidate in the optional benchmark and DSP dump" OFF)

if(ANAMORPH_LR4_DIAGNOSTIC_TESTS OR ANAMORPH_LR4_DIAGNOSTIC_TOOLS)
    set(dsp_dir "${CMAKE_CURRENT_SOURCE_DIR}/src/dsp")
    get_target_property(diagnostic_sources AnamorphDSP INTERFACE_SOURCES)
    foreach(crossover IN ITEMS MonoMaker MultibandWidth SoloMonitor)
        list(REMOVE_ITEM diagnostic_sources "${dsp_dir}/lr4_production/${crossover}.cpp")
        list(APPEND diagnostic_sources "${dsp_dir}/${crossover}.cpp")
    endforeach()
    add_library(AnamorphLR4DiagnosticDSP INTERFACE)
    target_include_directories(AnamorphLR4DiagnosticDSP INTERFACE "${dsp_dir}")
    target_sources(AnamorphLR4DiagnosticDSP INTERFACE ${diagnostic_sources})
    target_compile_definitions(AnamorphLR4DiagnosticDSP INTERFACE ANAMORPH_LR4_DIAGNOSTIC=1)
endif()

set(anamorph_dsp_tests AnamorphDSP)
if(ANAMORPH_LR4_DIAGNOSTIC_TESTS)
    set(anamorph_dsp_tests AnamorphLR4DiagnosticDSP)
endif()

set(anamorph_dsp_tools AnamorphDSP)
if(ANAMORPH_LR4_DIAGNOSTIC_TOOLS)
    set(anamorph_dsp_tools AnamorphLR4DiagnosticDSP)
endif()
