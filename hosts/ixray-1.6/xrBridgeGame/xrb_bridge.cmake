# xrBridgeGame: замена xrGame.dll для IX-Ray 1.6. Включается в корень дерева движка через ../xrb_inject.cmake
# (отложенный include: текущий каталог — корень дерева, свой — XRB_BRIDGE_DIR).
# Выход — свой каталог (bridge/<конфигурация>/xrGame.dll), рядом с xrGame.dll движка не ложится:
# build.ps1 кладёт его в runtime вместо игры.
file(GLOB XRB_SRC "${XRB_BRIDGE_DIR}/*.cpp" "${XRB_BRIDGE_DIR}/*.h")
get_filename_component(XRB_HOSTS "${XRB_BRIDGE_DIR}/../.." ABSOLUTE)

add_library(xrBridgeGame SHARED ${XRB_SRC})
set_target_properties(xrBridgeGame PROPERTIES
	OUTPUT_NAME xrGame
	RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bridge"
	ARCHIVE_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bridge/lib"
	FOLDER "XRB")

target_include_directories(xrBridgeGame PRIVATE
	"${CMAKE_SOURCE_DIR}/src"
	"${XRB_HOSTS}")
target_compile_definitions(xrBridgeGame PRIVATE _USRDLL XRGAME_EXPORTS)

target_link_libraries(xrBridgeGame PRIVATE xrAbstractions xrScripts luabind ws2_32 winmm)
