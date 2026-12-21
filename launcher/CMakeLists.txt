cmake_minimum_required(VERSION 3.21)
project(opfg_launcher VERSION 0.1.3 LANGUAGES CXX)

# The product's name, in one place: the window titles, messages and the exe's details (the owner chooses the real one;
# the server's is PRODUCT_NAME in server/protocol.py)
set(OPFG_PRODUCT_NAME "Ohera Online")

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

find_package(Qt6 6.5 REQUIRED COMPONENTS Widgets Network)
qt_standard_project_setup()

# SDL3 for controllers (GamepadNav), static so it links into the exe
include(FetchContent)
set(SDL_SHARED OFF CACHE BOOL "" FORCE)
set(SDL_STATIC ON CACHE BOOL "" FORCE)
set(SDL_TEST_LIBRARY OFF CACHE BOOL "" FORCE)
set(SDL_RENDER OFF CACHE BOOL "" FORCE)
set(SDL_GPU OFF CACHE BOOL "" FORCE)
set(SDL_CAMERA OFF CACHE BOOL "" FORCE)
FetchContent_Declare(SDL3 GIT_REPOSITORY https://github.com/libsdl-org/SDL.git GIT_TAG release-3.4.16 GIT_SHALLOW TRUE)
FetchContent_MakeAvailable(SDL3)

# The online client apart from the windows (docs/ONLINE-IN-GAME.md section 2): the server connection, accounts, the
# match's network setup, the game link and the game's own online menu (MenuBridge). Qt Core and Network only, so a
# program without windows can link it; the launcher links it too.
qt_add_library(opfg_online STATIC
    src/AppPaths.cpp src/AppPaths.h
    src/WinUtil.cpp src/WinUtil.h
    src/GameData.cpp src/GameData.h
    src/RankKey.cpp src/RankKey.h
    src/ServerClient.cpp src/ServerClient.h
    src/UdpRendezvous.cpp src/UdpRendezvous.h
    src/TunnelBridge.cpp src/TunnelBridge.h
    src/GameProcess.cpp src/GameProcess.h
    src/MatchController.cpp src/MatchController.h
    src/MenuBridge.cpp src/MenuBridge.h
    src/FeedLink.cpp src/FeedLink.h
    src/Updater.cpp src/Updater.h
    src/AttachLink.cpp src/AttachLink.h
)
target_include_directories(opfg_online PUBLIC src)
target_compile_definitions(opfg_online PUBLIC
    OPFG_LAUNCHER_VERSION="${PROJECT_VERSION}"
    UNICODE _UNICODE NOMINMAX WIN32_LEAN_AND_MEAN
    "OPFG_PRODUCT=\"${OPFG_PRODUCT_NAME}\""
)
target_link_libraries(opfg_online PUBLIC Qt6::Core Qt6::Network advapi32 winmm shell32 ole32)
if(MSVC)
    target_compile_options(opfg_online PRIVATE /W4 /permissive- /utf-8 /Zc:__cplusplus /EHsc)
endif()

# The check that the library needs no windows: a console program that links it alone (no Qt Widgets or Gui) and
# makes the client's objects. Built with the launcher, not shipped.
qt_add_executable(opfg_online_check src/OnlineCheck.cpp)
target_link_libraries(opfg_online_check PRIVATE opfg_online)
if(MSVC)
    target_compile_options(opfg_online_check PRIVATE /W4 /permissive- /utf-8 /Zc:__cplusplus /EHsc)
endif()

# The online client with no window (docs/LAUNCHER.md 4.7): the library, a console and the player's game. For the
# game's own tests of its online menu; not shipped yet.
qt_add_executable(OPFGOnline src/OnlineMain.cpp)
target_link_libraries(OPFGOnline PRIVATE opfg_online)
if(MSVC)
    target_compile_options(OPFGOnline PRIVATE /W4 /permissive- /utf-8 /Zc:__cplusplus /EHsc)
endif()

qt_add_executable(OPFGLauncher WIN32
    src/main.cpp
    src/Style.cpp src/Style.h
    src/WinUtilGui.cpp
    src/ReportSender.cpp src/ReportSender.h
    src/GamepadNav.cpp src/GamepadNav.h
    src/Widgets.cpp src/Widgets.h
    src/Dialogs.cpp src/Dialogs.h
    src/PlayPages.cpp src/PlayPages.h
    src/LobbyPage.cpp src/LobbyPage.h
    src/ToolPages.cpp src/ToolPages.h
    src/SupportPage.cpp src/SupportPage.h
    src/Controls.cpp src/Controls.h
    src/ControlsPage.cpp src/ControlsPage.h
    src/Upnp.cpp src/Upnp.h
    src/Scene.cpp src/Scene.h
    src/Theme.cpp src/Theme.h
    src/Rows.cpp src/Rows.h
    src/Shell.cpp src/Shell.h
    src/GameArt.cpp src/GameArt.h
    src/HomeScreen.cpp src/HomeScreen.h
    src/OnlinePage.cpp src/OnlinePage.h
    src/MainWindow.cpp src/MainWindow.h
    data/logo/OPFGLauncher.rc  # the exe's icon
)
qt_add_resources(opfg_online "gamedata"  # GameData reads them: in the library, for OPFGOnline too
    PREFIX "/data"
    BASE data
    FILES data/op.json data/dbz.json data/cross.json
)

# the stand-in logo: the header and dialogs (opfg-logo.png) and the window icon (icon-N.png); launcher/tools/make_logo.py draws
# them and opfg.ico from the logo art
qt_add_resources(OPFGLauncher "logo"
    PREFIX "/logo"
    BASE data/logo
    FILES data/logo/opfg-logo.png data/logo/icon-16.png data/logo/icon-24.png data/logo/icon-32.png
          data/logo/icon-48.png data/logo/icon-64.png data/logo/icon-128.png data/logo/icon-256.png
)

qt_add_resources(OPFGLauncher "sounds"
    PREFIX "/sounds"
    BASE data/sounds
    FILES data/sounds/match-found.wav  # tools/py/make_chime.py
)

target_compile_definitions(OPFGLauncher PRIVATE
    OPFG_LAUNCHER_VERSION="${PROJECT_VERSION}"
    UNICODE _UNICODE NOMINMAX WIN32_LEAN_AND_MEAN
    "OPFG_PRODUCT=\"${OPFG_PRODUCT_NAME}\""
)
target_link_libraries(OPFGLauncher PRIVATE opfg_online Qt6::Widgets Qt6::Network SDL3::SDL3-static dwmapi advapi32 winmm ole32)
set_target_properties(OPFGLauncher PROPERTIES OUTPUT_NAME "Ohera Online")

if(MSVC)
    target_compile_options(OPFGLauncher PRIVATE /W4 /permissive- /utf-8 /Zc:__cplusplus /EHsc)
endif()

# Copy the Qt runtime next to the exe:  cmake --build <dir> --target deploy
find_program(WINDEPLOYQT windeployqt HINTS "${Qt6_DIR}/../../../bin")
if(WINDEPLOYQT)
    add_custom_target(deploy
        COMMAND "${WINDEPLOYQT}" --no-translations --no-system-d3d-compiler --no-opengl-sw
                --no-compiler-runtime "$<TARGET_FILE:OPFGLauncher>"
        DEPENDS OPFGLauncher
        COMMENT "windeployqt OPFGLauncher"
        VERBATIM)
endif()
