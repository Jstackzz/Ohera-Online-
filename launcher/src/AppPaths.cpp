#include "AppPaths.h"

#include <QCoreApplication>
#include <QDateTime>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QJsonDocument>
#include <QJsonArray>
#include <QJsonObject>
#include <QCryptographicHash>
#include <QHash>
#include <QMutex>
#include <QRegularExpression>
#include <QStandardPaths>

#include <windows.h>
#include <shlobj.h>

#include "GameData.h"
#include "WinUtil.h"

namespace {
QString g_config;
QString g_dataDir;
QSettings* g_settings = nullptr;
QSettings* g_defaults = nullptr;  // defaults.ini beside the launcher: what a package sets up (the server), read only
QMutex g_logMutex;

bool writableDir(const QString& dir) {
    QDir().mkpath(dir);
    QFile probe(QDir(dir).filePath(QStringLiteral(".write-test")));
    if (!probe.open(QIODevice::WriteOnly)) return false;
    probe.close();
    probe.remove();
    return true;
}
}  // namespace

namespace paths {

void init(const QString& configOverride) {
    if (!configOverride.isEmpty()) {
        g_config = QFileInfo(configOverride).absoluteFilePath();
    } else {
        const QString exeDir = QCoreApplication::applicationDirPath();
        const QString dir = writableDir(exeDir)
                                ? exeDir
                                : QStandardPaths::writableLocation(QStandardPaths::AppLocalDataLocation);
        g_config = QDir(dir).filePath(QStringLiteral("opfg-launcher.ini"));
    }
    g_dataDir = QFileInfo(g_config).absolutePath();
    QDir().mkpath(g_dataDir);
    QDir().mkpath(sessionsDir());
    g_settings = new QSettings(g_config, QSettings::IniFormat);
    const QString defaults = QDir(QCoreApplication::applicationDirPath()).filePath(QStringLiteral("defaults.ini"));
    if (QFileInfo::exists(defaults)) g_defaults = new QSettings(defaults, QSettings::IniFormat);
}

QString configFile() { return g_config; }

QString clientFile() {
    const QString over = qEnvironmentVariable("OPFG_CLIENT_FILE");
    if (!over.isEmpty()) return QFileInfo(over).absoluteFilePath();
    PWSTR known = nullptr;  // the known folder, not %LOCALAPPDATA%: Play One Piece.cmd sets that to its own
    QString dir;
    if (SUCCEEDED(SHGetKnownFolderPath(FOLDERID_LocalAppData, 0, nullptr, &known))) dir = QString::fromWCharArray(known);
    CoTaskMemFree(known);
    return dir.isEmpty() ? QString() : QDir(dir).filePath(QStringLiteral("OPFG/client.txt"));
}

void writeClientFile(bool configGiven) {
    if (configGiven && !qEnvironmentVariableIsSet("OPFG_CLIENT_FILE")) return;
    const QString file = clientFile();
    if (file.isEmpty()) return;
    const QDir exeDir(QCoreApplication::applicationDirPath());
    const QString text = QStringLiteral("online=%1\nlauncher=%2\nconfig=%3\nsessions=%4\nversion=%5\n")
                             .arg(QDir::toNativeSeparators(exeDir.filePath(QStringLiteral("OPFGOnline.exe"))),
                                  QDir::toNativeSeparators(QCoreApplication::applicationFilePath()),
                                  QDir::toNativeSeparators(g_config), QDir::toNativeSeparators(sessionsDir()),
                                  QCoreApplication::applicationVersion());
    QDir().mkpath(QFileInfo(file).absolutePath());
    winutil::writeFileAtomic(file, text.toUtf8());
}
QString dataDir() { return g_dataDir; }
QString sessionsDir() { return QDir(g_dataDir).filePath(QStringLiteral("sessions")); }
QString logFile() { return QDir(g_dataDir).filePath(QStringLiteral("opfg-launcher.log")); }

QString detectedRepoRoot() {
    QDir dir(QCoreApplication::applicationDirPath());
    for (int i = 0; i < 8; ++i) {
        if (QFileInfo::exists(dir.filePath(QStringLiteral("tools/build/build.py")))) return dir.absolutePath();
        if (!dir.cdUp()) break;
    }
    return QCoreApplication::applicationDirPath();
}

bool isPackage() { return QFileInfo::exists(QDir(QCoreApplication::applicationDirPath()).filePath(QStringLiteral("package.json"))); }

QString packagedGameFolder(const QString& gameId) {
    const QString dir = QDir(QCoreApplication::applicationDirPath()).filePath(QStringLiteral("games/") + gameId);
    return QFileInfo(dir).isDir() ? dir : QString();
}

QString toolchainDir() { return QDir(QCoreApplication::applicationDirPath()).filePath(QStringLiteral("toolchain")); }

QString displayFile() { return QDir(g_dataDir).filePath(QStringLiteral("display.txt")); }

QString controlsFile() { return QDir(dataDir()).filePath(QStringLiteral("controls.toml")); }

}  // namespace paths

namespace cfg {

QSettings& store() { return *g_settings; }
QVariant get(const QString& key, const QVariant& fallback) {
    return g_settings->value(key, g_defaults ? g_defaults->value(key, fallback) : fallback);
}
void set(const QString& key, const QVariant& value) {
    g_settings->setValue(key, value);
    g_settings->sync();
    if (key.startsWith(QLatin1String("display/"))) writeDisplayFile();  // a running game takes it from there
}

QString serverAddress() { return get(QStringLiteral("server/address"), QStringLiteral("127.0.0.1:7777")).toString(); }
QString fingerprint() { return get(QStringLiteral("server/fingerprint")).toString(); }

QString repoRoot() {
    const QString v = get(QStringLiteral("tools/repo_root")).toString();
    return v.isEmpty() ? paths::detectedRepoRoot() : v;
}

QString python() {
    const QString own = QDir(QCoreApplication::applicationDirPath()).filePath(QStringLiteral("python/python.exe"));
    if (paths::isPackage() && QFileInfo::exists(own)) return own;
    return get(QStringLiteral("tools/python"), QStringLiteral("python")).toString();
}

QString gameFolder(const QString& gameId) {
    const QString v = get(QStringLiteral("games/%1/folder").arg(gameId)).toString();
    if (!v.isEmpty()) return v;
    const QString packaged = paths::packagedGameFolder(gameId);
    return packaged.isEmpty() ? repoRoot() : packaged;
}

QString buildFolder(const QString& gameId) {
    const Game* g = GameData::instance().game(gameId);
    const QString b = g && !g->buildGame.isEmpty() ? g->buildGame : QString();
    return b.isEmpty() ? QString() : QDir(gameFolder(gameId)).filePath(QStringLiteral("build/") + b);
}

bool gameBuilt(const QString& gameId) {
    const QString folder = buildFolder(gameId);
    if (folder.isEmpty()) return false;
    return !QDir(QDir(folder).filePath(QStringLiteral("recomp"))).entryList({QStringLiteral("*.dll")}, QDir::Files).isEmpty();
}

bool libraryStale(const QString& gameId) {
    // a package only: a checkout builds from its own tree and its developer knows
    if (!paths::isPackage() || !gameBuilt(gameId)) return false;
    const Game* g = GameData::instance().game(gameId);
    if (!g || g->buildGame.isEmpty()) return false;
    const QDir recomp(QDir(buildFolder(gameId)).filePath(QStringLiteral("recomp")));
    QStringList made;
    for (const QString& name : recomp.entryList({QStringLiteral("*.buildid")}, QDir::Files)) {
        QFile f(recomp.filePath(name));
        if (!f.open(QIODevice::ReadOnly)) continue;
        for (const QJsonValue& v : QJsonDocument::fromJson(f.readAll()).object().value(QStringLiteral("made_of")).toArray())
            made << v.toString();
        break;
    }
    if (made.isEmpty()) return false;  // no stamp to compare: leave it as it was
    // what build.py's build_id() hashes from the package: one "override <name> <sha256>" line per .c and .h file of
    // overrides\<game> (line ends made \n), and the package's own "3dsrecomp <tree>" line
    QStringList want;
    const QDir ov(QDir(gameFolder(gameId)).filePath(QStringLiteral("overrides/") + g->buildGame));
    for (const QString& name : ov.entryList({QStringLiteral("*.c"), QStringLiteral("*.h")}, QDir::Files)) {
        QFile f(ov.filePath(name));
        if (!f.open(QIODevice::ReadOnly)) return false;
        const QByteArray hash = QCryptographicHash::hash(f.readAll().replace("\r\n", "\n"), QCryptographicHash::Sha256).toHex();
        want << QStringLiteral("override %1 %2").arg(name, QString::fromLatin1(hash));
    }
    QFile pj(QDir(QCoreApplication::applicationDirPath()).filePath(QStringLiteral("package.json")));
    if (pj.open(QIODevice::ReadOnly))
        for (const QJsonValue& v : QJsonDocument::fromJson(pj.readAll()).object().value(QStringLiteral("3dsrecomp")).toArray())
            want << v.toString();
    QStringList have;
    for (const QString& line : made)
        if (line.startsWith(QLatin1String("override ")) || line.startsWith(QLatin1String("3dsrecomp "))) have << line;
    want.sort(); have.sort();
    return want != have;
}

QString buildId(const QString& gameId) {
    const Game* g = GameData::instance().game(gameId);
    // a cross battle plays on the One Piece build (the first game they need)
    const QString base = g && g->buildGame.isEmpty() && !g->needs.isEmpty() ? g->needs.first() : gameId;
    if (const QString forced = qEnvironmentVariable("OPFG_BUILD_ID"); !forced.isEmpty()) return forced.left(64);  // tests
    if (!buildFolder(base).isEmpty()) {
        // build.py stamps <title id>.buildid beside the library: JSON, its "id" is what both players compare
        const QDir recomp(QDir(buildFolder(base)).filePath(QStringLiteral("recomp")));
        for (const QString& name : recomp.entryList({QStringLiteral("*.buildid")}, QDir::Files)) {
            QFile f(recomp.filePath(name));
            if (!f.open(QIODevice::ReadOnly)) continue;
            const QString id = QJsonDocument::fromJson(f.readAll()).object().value(QStringLiteral("id")).toString();
            if (!id.isEmpty()) return id.left(64);
        }
    }
    return {};
}

static QHash<QString, QString> g_mods, g_state, g_app;
void setModsHash(const QString& gameId, const QString& hash) { g_mods.insert(gameId, hash); }
void setStateHash(const QString& gameId, const QString& hash) { g_state.insert(gameId, hash); }
void setAppHash(const QString& gameId, const QString& hash) { g_app.insert(gameId, hash); }
QString matchBuild(const QString& gameId) {
    const Game* g = GameData::instance().game(gameId);
    const QString base = g && g->buildGame.isEmpty() && !g->needs.isEmpty() ? g->needs.first() : gameId;
    const QString id = buildId(gameId);
    static const QRegularExpression hex(QStringLiteral("^[0-9a-fA-F]{1,16}$"));
    QString key = id;
    // the start state's hash decides (rollback round 9); the mods hash says why two keys differ
    if (const QString st = g_state.value(base); hex.match(st).hasMatch()) key += QStringLiteral(":state-") + st.toLower();
    if (const QString mods = g_mods.value(base); hex.match(mods).hasMatch()) key += QStringLiteral(":mods-") + mods.toLower();
    // the app itself: two versions of it refuse each other before a match, so the server never pairs them
    if (const QString app = g_app.value(base); hex.match(app).hasMatch()) key += QStringLiteral(":app-") + app.toLower();
    return key.left(96);
}

QString netplaySave(const QString& gameId) {
    if (const QString v = get(QStringLiteral("games/%1/netplay_save").arg(gameId)).toString(); !v.isEmpty())
        return QFileInfo::exists(v) ? QDir::toNativeSeparators(QFileInfo(v).absoluteFilePath()) : QString();
    const Game* g = GameData::instance().game(gameId);
    const QString base = g && g->buildGame.isEmpty() && !g->needs.isEmpty() ? g->needs.first() : gameId;
    if (buildFolder(base).isEmpty()) return {};
    const QString folder = QDir(buildFolder(base)).filePath(QStringLiteral("netplay-save"));
    return QFileInfo(folder).isDir() ? QDir::toNativeSeparators(folder) : QString();
}

QString gameExe(const QString& gameId) {
    const QString v = get(QStringLiteral("games/%1/exe").arg(gameId)).toString();
    if (!v.isEmpty()) return v;
    const Game* g = GameData::instance().game(gameId);
    if (g && g->playCommand.isEmpty() && !g->needs.isEmpty() && g->needs.first() != gameId)
        return gameExe(g->needs.first());  // a cross battle: the One Piece game
    return g && !g->playCommand.isEmpty() ? QDir(gameFolder(gameId)).filePath(g->playCommand) : QString();
}

bool gameReady(const QString& gameId) {
    const Game* g = GameData::instance().game(gameId);
    if (!g || !g->available) return false;
    const QFileInfo exe(gameExe(gameId));
    if (!exe.isFile()) return false;
    if (exe.suffix().compare(QLatin1String("py"), Qt::CaseInsensitive) == 0) return true;  // the stand-in game
    for (const QString& need : g->needs)
        if (!gameBuilt(need) || libraryStale(need) || crossPicturesMissing(need)) return false;
    return true;
}

bool crossReady() {
    const QString folder = buildFolder(QStringLiteral("op"));
    if (folder.isEmpty()) return false;
    // build.py's step english lays Dragon Ball's bottom-screen cards under One Piece's title id when it was given the files
    const QDir cards(QDir(folder).filePath(QStringLiteral("english/000400000018EA00/romfs/data_n3ds/Bottom/char")));
    return !cards.entryList(QDir::Files).isEmpty();
}

bool crossPicturesMissing(const QString& gameId) {
    // a package only; One Piece's build only; a player without Dragon Ball's files has nothing to lay
    if (!paths::isPackage() || gameId != QLatin1String("op") || !gameBuilt(gameId) || !crossReady()) return false;
    // build.py's cross_cards.py copies Dragon Ball's thirteen stage pictures into the mods folder of One Piece's title id.
    // The folder is asked for, not the thirteen: Build game makes it whatever the dump holds, so a dump that lacks a
    // picture keeps that row's plain plate and is never asked to build for ever
    const QDir pics(QDir(gameFolder(gameId)).filePath(QStringLiteral("dist/op-jp/appdata/zakuro/mods/000400000018EA00/cross-stage-pictures")));
    return !pics.exists();
}

QString titlePicture() { return QDir(gameFolder(QStringLiteral("op"))).filePath(QStringLiteral("dist/title-op.png")); }

QString region() { return get(QStringLiteral("online/region"), QStringLiteral("eu")).toString(); }
int maxPing() { return get(QStringLiteral("online/max_ping"), 150).toInt(); }
bool strict() { return get(QStringLiteral("online/strict"), false).toBool(); }
bool pickInGame() { return get(QStringLiteral("online/pick_in_game"), true).toBool(); }
bool practiceWhileWaiting() { return get(QStringLiteral("online/practice_while_waiting"), true).toBool(); }
bool searchAgain() { return get(QStringLiteral("online/search_again"), true).toBool(); }
bool matchSound() { return get(QStringLiteral("online/match_sound"), true).toBool(); }
bool deathTraps() { return get(QStringLiteral("online/death_traps"), true).toBool(); }
// 1 frame unless changed: rollback covers the rest of a match's ping, and every frame of it is felt
int inputDelay() { return qBound(0, get(QStringLiteral("online/delay"), 1).toInt(), 4); }
bool autoDelay() { return get(QStringLiteral("online/auto_delay"), true).toBool(); }
int gamePort() { return get(QStringLiteral("online/game_port"), 7001).toInt(); }
// as a game the launcher does not start: borderless at the monitor's own resolution
QString displayMode() { return get(QStringLiteral("display/mode"), QStringLiteral("borderless")).toString(); }
QString resolution() { return get(QStringLiteral("display/resolution"), QStringLiteral("desktop")).toString(); }
bool vsync() { return get(QStringLiteral("display/vsync"), true).toBool(); }
bool adaptiveSync() { return get(QStringLiteral("display/adaptive_sync"), false).toBool(); }
bool stretch4x3() { return get(QStringLiteral("display/stretch_4x3"), true).toBool(); }
int brightness() { return qBound(50, get(QStringLiteral("display/brightness"), 100).toInt(), 200); }
bool frameData() { return get(QStringLiteral("display/frame_data"), true).toBool(); }
QStringList volumeNames() {
    return {QStringLiteral("master"),   QStringLiteral("music"),   QStringLiteral("environment"),
            QStringLiteral("announcer"), QStringLiteral("effects"), QStringLiteral("voices")};
}
int volume(const QString& name) { return qBound(0, get(QStringLiteral("display/volume_") + name, 100).toInt(), 150); }

// key=value lines, the keys as the games' OPFG_ variables name them (recomp/common link.cpp, docs/PROTOCOL.md 3.1)
void writeDisplayFile() {
    const QString text = QStringLiteral("mode=%1\nresolution=%2\nvsync=%3\nadaptive_sync=%4\nstretch_4x3=%5\n"
                                        "brightness=%6\nframe_data=%7\n")
                             .arg(displayMode(), resolution())
                             .arg(vsync() ? 1 : 0)
                             .arg(adaptiveSync() ? 1 : 0)
                             .arg(stretch4x3() ? 1 : 0)
                             .arg(brightness())
                             .arg(frameData() ? 1 : 0);
    QString volumes;
    for (const QString& name : volumeNames()) volumes += QStringLiteral("volume_%1=%2\n").arg(name).arg(volume(name));
    winutil::writeFileAtomic(paths::displayFile(), (text + volumes).toLatin1());
}
bool udpLoopback() { return get(QStringLiteral("dev/udp_loopback"), false).toBool(); }
bool udpBlocked() { return get(QStringLiteral("dev/udp_blocked"), false).toBool(); }
static bool g_gameMenus = false;
void forceGameMenus() { g_gameMenus = true; }
bool devOnlinePages() {
    if (g_gameMenus) return false;
    // step 8 of ONLINE-IN-GAME.md: with a playable game that has its own online menu the pages are hidden by default
    bool menuGame = false;
    for (const Game& g : GameData::instance().games()) menuGame = menuGame || (g.available && g.onlineMenu);
    return get(QStringLiteral("dev/online_pages"), !menuGame).toBool() || qEnvironmentVariableIsSet("OPFG_ONLINE_PAGES");
}
bool devBackground() { return get(QStringLiteral("dev/background"), false).toBool(); }
bool upnp() { return get(QStringLiteral("online/upnp"), true).toBool(); }
bool hideIp() { return get(QStringLiteral("online/hide_ip"), false).toBool(); }
bool hideIpAlways() { return get(QStringLiteral("online/hide_ip_always"), false).toBool(); }
int localTestPort(int instance) {
    return get(QStringLiteral("dev/local_port%1").arg(instance), instance == 1 ? 7001 : 7002).toInt();
}

}  // namespace cfg

namespace applog {

void write(const QString& line) {
    QMutexLocker lock(&g_logMutex);
    QFile f(paths::logFile());
    if (!f.open(QIODevice::Append | QIODevice::Text)) return;
    const QString stamp = QDateTime::currentDateTime().toString(QStringLiteral("yyyy-MM-dd hh:mm:ss.zzz"));
    f.write((stamp + QLatin1Char(' ') + line + QLatin1Char('\n')).toUtf8());
}

}  // namespace applog
