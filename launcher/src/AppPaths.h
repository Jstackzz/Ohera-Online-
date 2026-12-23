#pragma once
// Where the launcher keeps its settings, logs and per-session folders, and typed settings access.

#include <QSettings>
#include <QString>
#include <QStringList>
#include <QVariant>

namespace paths {
// LAUNCHER.md 4.8: <Local AppData known folder>\OPFG\client.txt (or OPFG_CLIENT_FILE), where a game opened alone
// finds OPFGOnline.exe and the settings it uses. The launcher writes it at each start, unless it runs on a --config of
// its own and OPFG_CLIENT_FILE is not set (tests never move the player's file).
QString clientFile();
void writeClientFile(bool configGiven);
void init(const QString& configOverride);  // call once, before anything else
QString configFile();                        // opfg-launcher.ini
QString dataDir();                           // folder of the ini: sessions\, opfg-launcher.log
QString sessionsDir();
QString logFile();
QString detectedRepoRoot();                  // walks up from the exe looking for tools/build/build.py
bool isPackage();                            // a player package (tools\build\make_package.py): package.json beside the launcher
QString packagedGameFolder(const QString& gameId);  // games\<id> beside the launcher (a player package), or empty
QString toolchainDir();                      // toolchain\ beside the launcher: clang and lld, once for every game
QString controlsFile();                      // controls.toml beside the ini: the Controls page's file
QString displayFile();                       // display.txt beside the ini: the display settings for running games
}  // namespace paths

namespace cfg {
QSettings& store();
QVariant get(const QString& key, const QVariant& fallback = {});
void set(const QString& key, const QVariant& value);

QString serverAddress();
QString fingerprint();
QString repoRoot();
QString python();
QString gameFolder(const QString& gameId);
QString gameExe(const QString& gameId);
// the game is set up on this PC: its executable is there and its disc is extracted (or its image is) where the game
// looks for it (its code may still build on the first start). A stand-in game (a .py, launcher/tools/fake_game.py) needs no disc. With one game ready
// the app opens the new launcher; with none, the classic one for setting up (MainWindow)
bool gameReady(const QString& gameId);
// One Piece's built game has Dragon Ball's cards (build.py --dbz and --dbz_update): a cross battle's select can show them
bool crossReady();
// the title screen of One Piece, made on this PC from its own game (tools/build/title_picture.py), kept beside the build
QString titlePicture();
// what tools/build/build.py made for a game: build/<build game> (its recomp folder holds the recompiled library)
QString buildFolder(const QString& gameId);
bool gameBuilt(const QString& gameId);
// built, but not from this package's hand-written functions or recompiler: an update changed the game; press CHECK AND BUILD
bool libraryStale(const QString& gameId);
// the cross battle is ready but the folder of Dragon Ball's stage pictures is not there (0.1.6 adds it): CHECK AND BUILD once
bool crossPicturesMissing(const QString& gameId);
// the game build's id (decision 5 in docs/STATUS.md): OPFG_BUILD_ID (tests), else the "id" of build/<build game>/recomp/<title id>.buildid, else
// "" (no stamp: meets only other unstamped builds, the stand-in game among them)
QString buildId(const QString& gameId);
// the fixed netplay save (decision 9) handed to the game as save=: the setting games/<id>/netplay_save, else the
// build folder's netplay-save folder (tools\save makes it); "" when there is none (the game then uses its own)
QString netplaySave(const QString& gameId);
QString region();
int maxPing();
bool strict();
// the player picks their fighter on the game's own select screen in online matches, not in the launcher
bool pickInGame();
// a Ranked or Casual search starts the game's practice to play while it waits (MatchController::maybeStartPractice)
bool practiceWhileWaiting();
// once a Ranked set or a Casual series is over (not left by this player), the same search starts again by itself
// (MatchController::maybeSearchAfterSeries)
bool searchAgain();
bool deathTraps();  // the arenas' death traps in Casual matches (a search meets only the same choice; Ranked never)
bool matchSound();  // a chime when a Ranked or Casual match is found (the MATCH FOUND window comes up)
int inputDelay();
// a match's delay raised for its ping (MatchController autoDelayFor: about the one-way trip's frames but one, 6 at
// most), so a laggy match rolls back less; both games play the larger of their two
bool autoDelay();
int gamePort();
QString displayMode();
QString resolution();
bool vsync();
bool adaptiveSync();  // with vsync, a G-SYNC or FreeSync monitor: the games' frames may tear for it to follow them
// the games' picture fills the screen whatever its shape (else each keeps its own between bars): all three games, the
// key's name from when it was Deadly Alliance's 4:3 stretch alone
bool stretch4x3();
int brightness();   // percent, 100 as the games draw it
bool frameData();   // practice shows player 1's frame data (OPFG_FRAMEDATA); F7 in the game shows or hides it
// the games' sound levels, percent of the game's own (100), 0 to 150: "master", "music", "environment", "announcer",
// "effects", "voices" (OPFG_VOLUME_<NAME>; the display file's volume_<name>)
QStringList volumeNames();
int volume(const QString& name);
// paths::displayFile() written again from the display settings: a running game follows it (OPFG_DISPLAY_FILE). set()
// does it for every display/ key.
void writeDisplayFile();
int localTestPort(int instance);
bool udpLoopback();  // development: matches on loopback only (one-PC tests, no firewall prompt)
bool udpBlocked();   // development: nothing goes to the server's UDP port, as from a PC whose UDP never gets there
// development: the launcher's own online screens (Ranked, Casual, the lobbies, the leaderboard, single player's
// page) get a pill on the home again; the new layout leaves them out, online play being in the games' own menus.
// dev/online_pages in the settings, or OPFG_ONLINE_PAGES in the environment; by default off while a playable game has
// its own online menu (its JSON's "online_menu", step 8 of ONLINE-IN-GAME.md)
bool devOnlinePages();
// the build id the server pairs on: buildId plus ":mods-<hash>" once the game said its mods folder's hash (status
// mods=<hex>, LAUNCHER.md 4.4; "none" or never said: the build id alone). Different mods folders give different start
// states (rollback round 8), so only equal ones meet
QString matchBuild(const QString& gameId);
void setModsHash(const QString& gameId, const QString& hash);
void setStateHash(const QString& gameId, const QString& hash);  // status state=<hex>: the start state's hash
void setAppHash(const QString& gameId, const QString& hash);  // the app's own, status app=<hex>
// OPFGOnline (no window, so no pages): the game's own menu serves online whatever dev/online_pages says; the
// settings file is not changed, as the launcher shares it
void forceGameMenus();
bool devBackground();  // development: tests on a PC in use: games start minimized, no window comes to the front
bool upnp();         // open the game UDP port on the router (UPnP)
bool hideIp();       // matches through the server's relay: no opponent learns this player's address
bool hideIpAlways(); // ... even when the ping that way is high (else such a match tries a direct connection)
}  // namespace cfg

namespace applog {
void write(const QString& line);  // timestamped line in opfg-launcher.log
}
