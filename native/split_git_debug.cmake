cmake_minimum_required(VERSION 3.24)

# Use the installed tree so contrib helpers undergo the same processing as Git.
# GNU objcopy's in-place operation retains executable modes and hard links.
file(GLOB_RECURSE installed LIST_DIRECTORIES false RELATIVE "${runtime}" "${runtime}/*")
foreach(relative IN LISTS installed)
  set(binary "${runtime}/${relative}")
  if(IS_SYMLINK "${binary}")
    continue()
  endif()
  file(READ "${binary}" magic LIMIT 4 HEX)
  if(NOT magic STREQUAL "7f454c46")
    continue()
  endif()
  execute_process(COMMAND "${readelf}" --wide --section-headers "${binary}"
    OUTPUT_VARIABLE sections COMMAND_ERROR_IS_FATAL ANY)
  # A hard-linked name or a retried install step may already be stripped.
  if(NOT sections MATCHES "[ \t]\\.(z?debug|stab)")
    continue()
  endif()
  set(debug "${symbols}/${relative}.debug")
  get_filename_component(debug_dir "${debug}" DIRECTORY)
  file(MAKE_DIRECTORY "${debug_dir}")
  execute_process(COMMAND "${objcopy}" --only-keep-debug "${binary}" "${debug}"
    COMMAND_ERROR_IS_FATAL ANY)
  execute_process(COMMAND "${objcopy}" --strip-debug "--add-gnu-debuglink=${debug}" "${binary}"
    COMMAND_ERROR_IS_FATAL ANY)
endforeach()
