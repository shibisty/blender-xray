# Подключается в дерево IX-Ray без правки его файлов: cmake -DCMAKE_PROJECT_IXRay_INCLUDE=<этот файл>.
# CMake включает файл сразу после project(IXRay) — цели движка ещё не объявлены, поэтому мост
# добавляется отложенно, в конце корневого CMakeLists.txt (там уже есть xrAbstractions, xrScripts, luabind…
# и все глобальные флаги MSVC дерева).
# add_subdirectory в отложенном вызове запрещён — откладывается include файла моста (цель объявляется прямо в
# корневом каталоге). Аргументы отложенного вызова раскрываются в момент вызова, а CMAKE_CURRENT_LIST_DIR тогда —
# уже корень дерева: путь моста запоминается в переменной сейчас.
set(XRB_BRIDGE_DIR "${CMAKE_CURRENT_LIST_DIR}/xrBridgeGame")
cmake_language(DEFER DIRECTORY "${CMAKE_SOURCE_DIR}" CALL include "${XRB_BRIDGE_DIR}/xrb_bridge.cmake")
