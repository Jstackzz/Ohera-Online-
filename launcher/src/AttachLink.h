#pragma once
// The game went to Grand Online while the launcher is open (docs/LAUNCHER.md 4.8): the client the game started
// (OPFGOnline --attach) cannot take the settings file's lock, which the launcher holds, so it hands the game to the
// launcher over a local socket named after that settings file, and the launcher serves it as its own player's game.
//
//     client:   attach <game> <pid> <session folder, percent-encoded>
//     launcher: ok                      (it serves the game: online.txt and ui.json are its own from then on)
//               no <sentence, percent-encoded>
#include <QString>

class MatchController;
class QObject;

namespace attachlink {
// The local socket's name for this settings file (paths::configFile())
QString serverName();
// OPFGOnline --attach, the lock refused: true when the open launcher took the game. Otherwise `refusal` holds the
// launcher's reason, or nothing when no launcher answered (an older one)
bool ask(const QString& gameId, const QString& sessionDir, qint64 pid, QString* refusal);
// The launcher, once it holds the lock: answers ask() with MatchController::adoptPlayerGame and says `ready` in the
// game's online.txt once its first ui.json is out
void serve(MatchController* controller, QObject* parent);
}  // namespace attachlink
