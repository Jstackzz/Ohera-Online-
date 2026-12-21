// OPFGOnline: the online client with no window (docs/ONLINE-IN-GAME.md section 2, item 3; docs/LAUNCHER.md 4.7).
// The same library as the launcher (opfg_online: Qt Core and Network only): it connects to the server, signs in,
// starts the player's own game with OPFG_MENUS=1 and serves its online menu through ui.json and ask.txt
// (LAUNCHER.md 4.5), exactly as the launcher does after PLAY. It ends when the game ends.
//
//     OPFGOnline --config <folder>\opfg-launcher.ini [--server 127.0.0.1:7877 --fingerprint <hex>]
//                [--game-exe <Play One Piece.cmd>] [--user <name> --password-env <VAR> [--register]] [--play op]
//                [--test-keys]
//
// Without --user it signs in with the token the launcher saved in that settings file (account/token).
// --test-keys (tests): each line on stdin that starts with `keys ` goes to the game's cmd.txt in the client's own queue,
// so a test presses the game's buttons (`keys seq=10:DOWN,40:A`) without racing the client for that file.
// --attach <session folder> --pid <pid> (LAUNCHER.md 4.8): the game, opened alone, started this client itself; it
// starts no game, serves that one through the folder the game made, says how it comes up in <session>\online.txt
// (starting, ready, error <why> text=<sentence>) and ends when that pid does.
#include <QCommandLineParser>
#include <QCoreApplication>
#include <QDir>
#include <QFileInfo>
#include <QUrl>
#include <QLockFile>
#include <QMetaEnum>
#include <QProcessEnvironment>
#include <QSslSocket>
#include <QTimer>

#include <cstdio>
#include <iostream>
#include <string>
#include <thread>

#include "AppPaths.h"
#include "AttachLink.h"
#include "GameData.h"
#include "GameProcess.h"
#include "MatchController.h"
#include "ServerClient.h"
#include "WinUtil.h"

namespace {
void say(const QString& line) {
    applog::write(QStringLiteral("online: ") + line);
    std::printf("%s\n", qPrintable(line));
    std::fflush(stdout);
}
}  // namespace

int main(int argc, char** argv) {
    QCoreApplication app(argc, argv);
    QCoreApplication::setApplicationName(QStringLiteral("" OPFG_PRODUCT ""));  // the launcher's: the same settings folder
    QCoreApplication::setOrganizationName(QStringLiteral("OPFG"));
    QCoreApplication::setApplicationVersion(QStringLiteral(OPFG_LAUNCHER_VERSION));

    QCommandLineParser cli;
    cli.setApplicationDescription(QStringLiteral("" OPFG_PRODUCT " online client, no window"));
    cli.addHelpOption();
    cli.addVersionOption();
    const QCommandLineOption configOpt(QStringLiteral("config"), QStringLiteral("Settings file (the launcher's)."), QStringLiteral("ini"));
    const QCommandLineOption serverOpt(QStringLiteral("server"), QStringLiteral("Server address host:port (saved in the settings)."),
                                       QStringLiteral("address"));
    const QCommandLineOption fpOpt(QStringLiteral("fingerprint"), QStringLiteral("Pinned SHA-256 certificate fingerprint (saved)."),
                                   QStringLiteral("hex"));
    const QCommandLineOption exeOpt(QStringLiteral("game-exe"),
                                    QStringLiteral("The game's play command, e.g. dist\\Play One Piece.cmd (saved as games/<game>/exe)."),
                                    QStringLiteral("path"));
    const QCommandLineOption userOpt(QStringLiteral("user"), QStringLiteral("Sign in as this account."), QStringLiteral("name"));
    const QCommandLineOption pwEnvOpt(QStringLiteral("password-env"), QStringLiteral("Environment variable with the password."),
                                      QStringLiteral("var"), QStringLiteral("OPFG_DEV_PASSWORD"));
    const QCommandLineOption regOpt(QStringLiteral("register"), QStringLiteral("Create the --user account if needed."));
    const QCommandLineOption playOpt(QStringLiteral("play"), QStringLiteral("The game to start (default op)."), QStringLiteral("game"),
                                     QStringLiteral("op"));
    const QCommandLineOption attachOpt(QStringLiteral("attach"),
                                       QStringLiteral("Serve a game that started this client: its session folder (with --pid)."),
                                       QStringLiteral("folder"));
    const QCommandLineOption pidOpt(QStringLiteral("pid"), QStringLiteral("That game's process id."), QStringLiteral("pid"));
    const QCommandLineOption keysOpt(QStringLiteral("test-keys"), QStringLiteral("Tests: pass `keys ...` lines from stdin to the game."));
    for (const auto* o : {&configOpt, &serverOpt, &fpOpt, &exeOpt, &userOpt, &pwEnvOpt, &regOpt, &playOpt, &attachOpt, &pidOpt, &keysOpt}) cli.addOption(*o);
    cli.process(app);

    // attached: online.txt in the game's folder says how this client comes up (the game's cover reads it)
    const QString attachDir = cli.value(attachOpt);
    const qint64 attachPid = cli.value(pidOpt).toLongLong();
    const bool attach = !attachDir.isEmpty();
    const QString onlineFile = attach ? QDir(attachDir).filePath(QStringLiteral("online.txt")) : QString();
    auto online = [&](const QString& line) {
        if (attach) winutil::writeFileAtomic(onlineFile, line.toUtf8() + '\n');
    };
    auto fail = [&](const QString& why, const QString& text) {
        say(QStringLiteral("error: ") + text);
        online(QStringLiteral("error %1 text=%2").arg(why, QString::fromLatin1(QUrl::toPercentEncoding(text))));
    };
    if (attach) {
        QDir().mkpath(attachDir);
        online(QStringLiteral("starting"));
        if (attachPid <= 0) {
            fail(QStringLiteral("game"), QStringLiteral("The online client was started without the game's process id."));
            return 1;
        }
    }
    paths::init(cli.value(configOpt));
    cfg::forceGameMenus();
    const QString game = cli.value(playOpt);
    if (cli.isSet(serverOpt)) cfg::set(QStringLiteral("server/address"), cli.value(serverOpt));
    if (cli.isSet(fpOpt)) cfg::set(QStringLiteral("server/fingerprint"), cli.value(fpOpt));
    if (cli.isSet(exeOpt))
        cfg::set(QStringLiteral("games/%1/exe").arg(game), QDir::fromNativeSeparators(QDir().absoluteFilePath(cli.value(exeOpt))));
    say(QStringLiteral("OPFGOnline %1, settings %2").arg(QStringLiteral(OPFG_LAUNCHER_VERSION), paths::configFile()));

    // one client per settings file, the launcher included: both would write the same ui.json
    QLockFile lock(paths::configFile() + QStringLiteral(".instance"));
    lock.setStaleLockTime(0);
    if (!lock.tryLock(200)) {
        // the launcher is open: it serves the game itself (AttachLink); one too old to answer leaves the old refusal
        QString refusal;
        if (attach && attachlink::ask(game, attachDir, attachPid, &refusal)) {
            say(QStringLiteral("the open launcher serves the game: exiting"));
            return 0;
        }
        if (attach)
            fail(QStringLiteral("busy"), refusal.isEmpty() ? QStringLiteral("Ohera Online is open: close this game and choose PLAY there.") : refusal);
        else
            say(QStringLiteral("error: the launcher or another OPFGOnline runs with these settings"));
        return 2;
    }
    QString error;
    if (!GameData::instance().load(&error)) {
        fail(QStringLiteral("settings"), error);
        return 1;
    }
    if (QSslSocket::availableBackends().contains(QStringLiteral("schannel")))
        QSslSocket::setActiveBackend(QStringLiteral("schannel"));

    auto* server = new ServerClient(&app);
    auto* controller = new MatchController(server, &app);
    const QString user = cli.value(userOpt);
    const QString password = QProcessEnvironment::systemEnvironment().value(cli.value(pwEnvOpt));
    const bool registerFirst = cli.isSet(regOpt);
    int loginId = -1;
    bool triedLogin = !registerFirst;

    QObject::connect(server, &ServerClient::stateChanged, &app, [&](ServerClient::State st) {
        say(QStringLiteral("server: %1").arg(QString::fromLatin1(QMetaEnum::fromType<ServerClient::State>().valueToKey(int(st)))));
        if (st != ServerClient::State::Online || user.isEmpty() || loginId >= 0) return;
        if (password.isEmpty()) {
            say(QStringLiteral("error: %1 is not set; not signing in").arg(cli.value(pwEnvOpt)));
            return;
        }
        triedLogin = !registerFirst;
        loginId = registerFirst ? server->registerAccount(user, password) : server->login(user, password);
    });
    QObject::connect(server, &ServerClient::message, &app, [&](const QJsonObject& msg) {
        if (loginId < 0 || msg.value(QStringLiteral("id")).toInt(-2) != loginId) return;
        loginId = -1;
        if (msg.value(QStringLiteral("type")).toString() != QLatin1String("error")) return;
        const QString code = msg.value(QStringLiteral("code")).toString();
        say(QStringLiteral("login failed: %1: %2").arg(code, msg.value(QStringLiteral("message")).toString()));
        if (code == QLatin1String("name_taken") && !triedLogin) {  // registered before: sign in
            triedLogin = true;
            loginId = server->login(user, password);
        }
    });
    QObject::connect(server, &ServerClient::loggedIn, &app, [&](const QJsonObject& acc) {
        say(QStringLiteral("signed in as %1").arg(acc.value(QStringLiteral("name")).toString()));
        if (user.isEmpty()) cfg::set(QStringLiteral("account/token"), acc.value(QStringLiteral("token")).toString());
    });
    QObject::connect(server, &ServerClient::resumeFailed, &app, [] {
        cfg::set(QStringLiteral("account/token"), QString());
        say(QStringLiteral("the saved sign-in expired: sign in with the launcher or --user"));
    });
    QObject::connect(server, &ServerClient::untrustedCertificate, &app, [](const QString& fp) {
        say(QStringLiteral("error: the server's certificate %1 is not the pinned one (--fingerprint)").arg(fp));
    });
    QObject::connect(server, &ServerClient::connectionError, &app, [](const QString& text) { say(QStringLiteral("server error: ") + text); });
    QObject::connect(controller, &MatchController::logLine, &app, [](const QString& text) { say(text); });
    QObject::connect(controller, &MatchController::playerGameChanged, &app, [](bool running) {
        if (running) return;
        say(QStringLiteral("the game closed: exiting"));
        QTimer::singleShot(500, QCoreApplication::instance(), &QCoreApplication::quit);
    });

    server->setResumeToken(user.isEmpty() ? cfg::get(QStringLiteral("account/token")).toString() : QString());
    QTimer::singleShot(0, &app, [&] {
        server->connectTo(cfg::serverAddress(), cfg::fingerprint());
        QString err;
        if (attach) {
            if (!controller->attachPlayerGame(game, attachDir, attachPid, &err)) {
                fail(QStringLiteral("game"), err);
                QCoreApplication::exit(1);
                return;
            }
            say(QStringLiteral("game %1 attached: pid %2").arg(game).arg(attachPid));
            // ready once the first ui.json is out: from then on its t, account and server say the rest
            auto* ready = new QTimer(&app);
            QObject::connect(ready, &QTimer::timeout, &app, [&, ready] {
                if (!QFileInfo::exists(QDir(attachDir).filePath(QStringLiteral("ui.json")))) return;
                ready->stop();
                online(QStringLiteral("ready"));
                say(QStringLiteral("serving the game's menu"));
            });
            ready->start(200);
        } else if (!controller->startPlayerGame(game, &err)) {
            say(QStringLiteral("error: the game did not start: ") + err);
            QCoreApplication::exit(1);
            return;
        } else {
            say(QStringLiteral("game %1 started: %2").arg(game, cfg::gameExe(game)));
        }
        if (GameProcess* g = controller->game()) say(QStringLiteral("session %1").arg(QDir::toNativeSeparators(g->sessionDir())));
    });
    if (cli.isSet(keysOpt)) {
        std::thread([controller] {
            std::string line;
            while (std::getline(std::cin, line)) {
                const QString text = QString::fromStdString(line).trimmed();
                if (!text.startsWith(QLatin1String("keys "))) continue;
                QMetaObject::invokeMethod(controller, [controller, text] {
                    if (GameProcess* g = controller->game(); g && g->isRunning()) {
                        say(QStringLiteral("test: ") + text);
                        g->command(text);
                    }
                });
            }
        }).detach();
    }
    const int rc = app.exec();
    controller->shutdown();
    applog::write(QStringLiteral("OPFGOnline exiting (%1)").arg(rc));
    return rc;
}
