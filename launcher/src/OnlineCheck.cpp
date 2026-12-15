// opfg_online_check: links the online library alone (Qt Core and Network, no Widgets, no Gui) and makes the client's
// objects, to show that the library needs no windows (docs/ONLINE-IN-GAME.md section 2). Not shipped.
//
//     opfg_online_check <folder for a throwaway opfg-launcher.ini>
#include <QCoreApplication>
#include <QDir>
#include <QTimer>

#include <cstdio>

#include "AppPaths.h"
#include "MatchController.h"
#include "MenuBridge.h"
#include "ServerClient.h"

int main(int argc, char** argv) {
    QCoreApplication app(argc, argv);
    const QString dir = argc > 1 ? QString::fromLocal8Bit(argv[1]) : QDir::temp().filePath(QStringLiteral("opfg-online-check"));
    QDir().mkpath(dir);
    paths::init(QDir(dir).filePath(QStringLiteral("opfg-launcher.ini")));
    auto* server = new ServerClient(&app);
    auto* controller = new MatchController(server, &app);
    const bool ok = controller->menuBridge() != nullptr && !server->isOnline();
    QTimer::singleShot(200, &app, &QCoreApplication::quit);  // one turn of the event loop with the timers running
    app.exec();
    std::printf("opfg_online: %s (ServerClient, MatchController, MenuBridge made without Qt Widgets)\n", ok ? "ok" : "FAILED");
    return ok ? 0 : 1;
}
