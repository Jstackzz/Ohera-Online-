#include "AttachLink.h"

#include <QCryptographicHash>
#include <QDir>
#include <QElapsedTimer>
#include <QFileInfo>
#include <QLocalServer>
#include <QLocalSocket>
#include <QTimer>
#include <QUrl>

#include "AppPaths.h"
#include "MatchController.h"
#include "WinUtil.h"

namespace attachlink {

QString serverName() {
    const QString config = QDir::cleanPath(QDir::fromNativeSeparators(QFileInfo(paths::configFile()).absoluteFilePath())).toLower();
    return QStringLiteral("OheraOnline-attach-") +
           QString::fromLatin1(QCryptographicHash::hash(config.toUtf8(), QCryptographicHash::Sha1).toHex().left(20));
}

bool ask(const QString& gameId, const QString& sessionDir, qint64 pid, QString* refusal) {
    if (refusal) refusal->clear();
    QLocalSocket socket;
    socket.connectToServer(serverName());
    if (!socket.waitForConnected(1500)) return false;
    socket.write(QStringLiteral("attach %1 %2 %3\n")
                     .arg(gameId)
                     .arg(pid)
                     .arg(QString::fromLatin1(QUrl::toPercentEncoding(sessionDir)))
                     .toUtf8());
    socket.flush();
    QElapsedTimer t;
    t.start();
    while (!socket.canReadLine() && t.elapsed() < 8000)
        if (!socket.waitForReadyRead(500) && socket.state() != QLocalSocket::ConnectedState) break;
    if (!socket.canReadLine()) return false;
    const QString line = QString::fromUtf8(socket.readLine()).trimmed();
    if (line == QLatin1String("ok")) return true;
    if (line.startsWith(QLatin1String("no ")) && refusal) *refusal = QUrl::fromPercentEncoding(line.mid(3).toUtf8());
    return false;
}

namespace {
// the game's cover waits for `ready` in online.txt, as OPFGOnline --attach writes it: once the first ui.json is out
void sayReadyWhenServed(const QString& sessionDir, QObject* parent) {
    const QString dir = sessionDir;
    auto* timer = new QTimer(parent);
    auto* clock = new QElapsedTimer;
    clock->start();
    QObject::connect(timer, &QTimer::timeout, timer, [timer, clock, dir] {
        const bool served = QFileInfo::exists(QDir(dir).filePath(QStringLiteral("ui.json")));
        if (!served && clock->elapsed() < 30000) return;
        timer->stop();
        timer->deleteLater();
        delete clock;
        const QString line = served ? QStringLiteral("ready")
                                    : QStringLiteral("error game text=") + QString::fromLatin1(QUrl::toPercentEncoding(
                                          QStringLiteral("Ohera Online did not answer the game. Close the game and choose PLAY there.")));
        winutil::writeFileAtomic(QDir(dir).filePath(QStringLiteral("online.txt")), line.toUtf8() + '\n');
        applog::write(QStringLiteral("attach: online.txt %1").arg(served ? QStringLiteral("ready") : QStringLiteral("error: no ui.json in 30 s")));
    });
    timer->start(200);
}
}  // namespace

void serve(MatchController* controller, QObject* parent) {
    auto* server = new QLocalServer(parent);
    server->setSocketOptions(QLocalServer::UserAccessOption);
    if (!server->listen(serverName())) {
        applog::write(QStringLiteral("attach: cannot listen for games going online: %1").arg(server->errorString()));
        return;
    }
    QObject::connect(server, &QLocalServer::newConnection, server, [server, controller] {
        while (QLocalSocket* socket = server->nextPendingConnection()) {
            QObject::connect(socket, &QLocalSocket::disconnected, socket, &QObject::deleteLater);
            QObject::connect(socket, &QLocalSocket::readyRead, socket, [socket, controller] {
                if (!socket->canReadLine()) return;
                const QStringList words = QString::fromUtf8(socket->readLine()).trimmed().split(QLatin1Char(' '), Qt::SkipEmptyParts);
                QString error;
                bool ok = false;
                if (words.size() == 4 && words[0] == QLatin1String("attach")) {
                    const QString dir = QUrl::fromPercentEncoding(words[3].toUtf8());
                    ok = controller->adoptPlayerGame(words[1], dir, words[2].toLongLong(), &error);
                    applog::write(QStringLiteral("attach: game %1, pid %2, session %3: %4")
                                      .arg(words[1], words[2], QDir::toNativeSeparators(dir), ok ? QStringLiteral("served") : error));
                    if (ok) sayReadyWhenServed(dir, controller);
                } else {
                    error = QStringLiteral("Ohera Online did not understand the game's request.");
                }
                socket->write(ok ? QByteArray("ok\n") : QByteArray("no ") + QUrl::toPercentEncoding(error) + '\n');
                socket->flush();
                socket->disconnectFromServer();
            });
        }
    });
    applog::write(QStringLiteral("attach: games going online find this launcher at %1").arg(server->fullServerName()));
}

}  // namespace attachlink
