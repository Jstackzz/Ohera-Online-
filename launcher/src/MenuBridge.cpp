#include "MenuBridge.h"

#include <QDateTime>
#include <QDir>
#include <QFileInfo>
#include <QJsonDocument>
#include <QRandomGenerator>
#include <QRegularExpression>

#include <algorithm>

#include <windows.h>

#include "AppPaths.h"
#include "GameData.h"
#include "GameProcess.h"
#include "MatchController.h"
#include "ServerClient.h"
#include "RankKey.h"
#include "Updater.h"
#include "WinUtil.h"

namespace {
QString s(const QJsonObject& o, const char* k) { return o.value(QLatin1String(k)).toString(); }

qint64 now() { return QDateTime::currentMSecsSinceEpoch(); }

const QString kOn = QStringLiteral("On"), kOff = QStringLiteral("Off");
// the game's word for online training in its menu and in lobby_create: the lobby-only mode's own id (LAUNCHER.md 4.5)
const QString kPractice = QStringLiteral("training");

// The game draws ui.json's words in its menu font: printable ASCII only (anything else shows as '?')
QString plain(const QString& text) {
    QString out;
    out.reserve(text.size());
    for (const QChar c : text) out += (c.unicode() >= 0x20 && c.unicode() < 0x7F) ? c : QLatin1Char('?');
    return out;
}

// "ask n=3 lobby_create mode=battle koth=On": the verb and its keys, values percent-decoded (3.6)
QString parseAsk(const QString& line, QHash<QString, QString>* keys) {
    QStringList tokens = line.split(QLatin1Char(' '), Qt::SkipEmptyParts);
    if (!tokens.isEmpty() && tokens.first() == QLatin1String("ask")) tokens.removeFirst();
    if (!tokens.isEmpty() && tokens.first().startsWith(QLatin1String("n="))) tokens.removeFirst();
    if (tokens.isEmpty()) return {};
    const QString verb = tokens.takeFirst();
    for (const QString& t : std::as_const(tokens)) {
        const qsizetype eq = t.indexOf(QLatin1Char('='));
        if (eq <= 0) continue;
        keys->insert(t.left(eq), QString::fromUtf8(QByteArray::fromPercentEncoding(t.mid(eq + 1).toLatin1())));
    }
    return verb;
}

bool on(const QString& v) {
    return v.compare(kOn, Qt::CaseInsensitive) == 0 || v == QLatin1String("1") || v == QLatin1String("true");
}

QJsonObject row(const QString& key, const QString& name, const QString& value, const QStringList& values) {
    return {{QStringLiteral("key"), key}, {QStringLiteral("name"), name}, {QStringLiteral("value"), value},
            {QStringLiteral("values"), QJsonArray::fromStringList(values)}};
}

QJsonObject action(const QString& key, const QString& name, bool enabled = true) {
    QJsonObject a{{QStringLiteral("key"), key}, {QStringLiteral("name"), name}};
    if (!enabled) a.insert(QStringLiteral("enabled"), false);
    return a;
}

// the title a rating holds on the server's ladder (welcome's ranks, lowest first), "" without one
QString ladderTitle(const QJsonArray& ranks, int elo) {
    QString title;
    for (const QJsonValue& v : ranks) {
        const QJsonValue from = v.toObject().value(QStringLiteral("from"));
        if (!from.isDouble() || from.toInt() <= elo) title = v.toObject().value(QStringLiteral("title")).toString();
    }
    return title;
}

const QList<int> kMaxPings = {60, 100, 150, 200, 0};  // as ui::fillMaxPing: 0 is Any
QString pingName(int ms) { return ms > 0 ? QStringLiteral("%1 ms").arg(ms) : QStringLiteral("Any"); }
QString delayName(int frames) { return frames == 1 ? QStringLiteral("1 frame") : QStringLiteral("%1 frames").arg(frames); }

// the lobby's after-match menu: this long to choose (LAUNCHER.md 4.5), as Casual's rematch time
constexpr int kLobbyChoiceSeconds = 60;

int secondsLeft(qint64 atMs) { return atMs > 0 ? int(std::max<qint64>(0, (atMs - now() + 999) / 1000)) : 0; }
}  // namespace

MenuBridge::MenuBridge(ServerClient* server, MatchController* controller, QObject* parent)
    : QObject(parent), server_(server), controller_(controller) {
    // what the game writes is taken within a tenth of a second; ui.json goes out once a second at least, and at once
    // (within 50 ms, several changes together) whenever anything in it changes
    askTimer_.setInterval(100);
    connect(&askTimer_, &QTimer::timeout, this, &MenuBridge::pollAsk);
    askTimer_.start();
    writeTimer_.setInterval(1000);
    connect(&writeTimer_, &QTimer::timeout, this, &MenuBridge::writeUi);
    writeTimer_.start();
    dirtyTimer_.setSingleShot(true);
    dirtyTimer_.setInterval(50);
    connect(&dirtyTimer_, &QTimer::timeout, this, &MenuBridge::writeUi);
    // the open lobbies, kept current while the game's lobby menu wants them (a minute after its last `lobbies`)
    listTimer_.setInterval(4000);
    connect(&listTimer_, &QTimer::timeout, this, [this] {
        if (!listWanted_.isValid() || listWanted_.elapsed() > 60000) {
            listTimer_.stop();
            return;
        }
        if (server_->isLoggedIn() && !controller_->inMatch())
            server_->send({{QStringLiteral("type"), QStringLiteral("lobby_list")}, {QStringLiteral("game"), gameId()}});
    });
    // a spectator's dropped connection: the server keeps the place for 60 s, and the game watches on meanwhile
    rejoinGrace_.setSingleShot(true);
    rejoinGrace_.setInterval(70000);
    connect(&rejoinGrace_, &QTimer::timeout, this, [this] {
        if (lobby_.isEmpty()) controller_->stopWatching();
    });

    // the lobby's after-match menu runs out: back to the room, not ready (its `default`)
    lobbyAskTimer_.setSingleShot(true);
    connect(&lobbyAskTimer_, &QTimer::timeout, this, [this] {
        if (lobbyAskKey_.isEmpty()) return;
        sendReady(false, QStringLiteral("room"));
        closeLobbyMenu(tr("No rematch in time: back to the room."), true);
    });

    connect(server_, &ServerClient::message, this, &MenuBridge::onServerMessage);
    connect(server_, &ServerClient::stateChanged, this, [this](ServerClient::State st) {
        if (st == ServerClient::State::LoggedIn) {
            accountError_.clear();
        } else if (!lobby_.isEmpty()) {
            // signed out or offline: the server took this player out of the lobby (a dropped connection gets the place
            // back at the next login within its 60 s; a spectator's game keeps watching meanwhile)
            const bool dropped = st == ServerClient::State::Offline && watchingHere_;
            leftLobby();
            if (dropped) rejoinGrace_.start();
            else controller_->stopWatching();
        }
        if (st != ServerClient::State::LoggedIn) {
            series_ = {};
            board_ = {};
        }
        markDirty();
    });
    connect(server_, &ServerClient::loggedIn, this, [this](const QJsonObject& account) {
        stats_ = account.value(QStringLiteral("profile")).toObject().value(QStringLiteral("stats")).toObject();
        markDirty();
    });
    connect(server_, &ServerClient::connectionError, this, [this](const QString& text) {
        accountError_ = text;
        markDirty();
    });
    connect(server_, &ServerClient::kicked, this, [this](const QString& text) {
        accountError_ = text;
        markDirty();
    });

    connect(controller_, &MatchController::phaseChanged, this, &MenuBridge::markDirty);
    connect(controller_, &MatchController::gameStatusChanged, this, &MenuBridge::onGameStatus);
    connect(controller_, &MatchController::matchFound, this, [this](const QJsonObject& found) {
        // a series' next match or a lobby's needs no accept: it is connecting from the start
        accepted_ = !found.value(QStringLiteral("accept_required")).toBool();
        peerSeen_ = accepted_;
        acceptTimeout_ = found.value(QStringLiteral("accept_timeout")).toInt(15);
        foundClock_.start();
        // the launcher's MATCH FOUND window stays away from the player's own game (its menu asks), but not its chime
        if (!accepted_ && controller_->playerGameRunning() && cfg::matchSound())
            winutil::playWav(QStringLiteral(":/sounds/match-found.wav"));
        markDirty();
    });
    connect(controller_, &MatchController::matchCancelled, this, [this](const QString& reason, bool requeued) {
        if (reason == QLatin1String("declined") && !accepted_) return;  // this player's own decline
        static const QHash<QString, QString> why = {
            {QStringLiteral("declined"), QStringLiteral("the other player declined")},
            {QStringLiteral("accept_timeout"), QStringLiteral("not accepted in time")},
            {QStringLiteral("punch_failed"), QStringLiteral("no connection")},
            {QStringLiteral("ping_too_high"), QStringLiteral("ping too high")},
            {QStringLiteral("ping_timeout"), QStringLiteral("ping test too slow")},
            {QStringLiteral("no_udp"), QStringLiteral("no UDP from your game port")},
            {QStringLiteral("peer_left"), QStringLiteral("the other player left")},
        };
        const QString w = why.value(reason, QString(reason).replace(QLatin1Char('_'), QLatin1Char(' ')));
        showMessage(requeued ? tr("Match called off (%1): searching again.").arg(w) : tr("Match called off (%1).").arg(w),
                    !requeued);
    });
    connect(controller_, &MatchController::matchFinished, this, [this](const QJsonObject& r) {
        const QString opp = s(r, "opponent"), status = s(r, "status");
        QString text;
        if (status == QLatin1String("agreed") && r.contains(QStringLiteral("you_won")))
            text = r.value(QStringLiteral("you_won")).toBool() ? tr("You beat %1, %2.").arg(opp, s(r, "score"))
                                                                : tr("You lost to %1, %2.").arg(opp, s(r, "score"));
        else if (status == QLatin1String("abandoned"))
            text = r.value(QStringLiteral("left_side")).toInt() == r.value(QStringLiteral("side")).toInt()
                       ? tr("You left the match against %1.").arg(opp)
                       : tr("%1 left the match.").arg(opp);
        else if (status == QLatin1String("disputed"))
            text = tr("The two games disagreed: the match does not count.");
        else if (!status.isEmpty() && status != QLatin1String("agreed"))
            text = tr("The match against %1 does not count (%2).").arg(opp, QString(status).replace(QLatin1Char('_'), QLatin1Char(' ')));
        showMessage(text);
        server_->send({{QStringLiteral("type"), QStringLiteral("profile")}});  // the record, a set's Elo
        // a lobby match (LAUNCHER.md 4.5): the room's score and line, then the after-match menu over the select of
        // the result's `hold` (the controller sends that right after this)
        const QString lobbyId = s(controller_->currentFound(), "lobby");
        if (lobbyId.isEmpty() || lobbyId != s(lobby_, "id")) return;
        if (opp != lobbyScoreOpp_) {
            lobbyScoreOpp_ = opp;
            lobbyWinsMine_ = lobbyWinsTheirs_ = 0;
        }
        lobbyMatches_++;
        if (status == QLatin1String("agreed") && r.contains(QStringLiteral("you_won"))) {
            if (r.value(QStringLiteral("you_won")).toBool()) lobbyWinsMine_++;
            else lobbyWinsTheirs_++;
            addChat(tr("%1 won. You %2, %3 %4.")
                        .arg(r.value(QStringLiteral("you_won")).toBool() ? tr("You") : opp)
                        .arg(lobbyWinsMine_).arg(opp).arg(lobbyWinsTheirs_));
        } else if (status == QLatin1String("draw")) {
            addChat(tr("Draw. You %1, %2 %3.").arg(lobbyWinsMine_).arg(opp).arg(lobbyWinsTheirs_));
        }
        if (!r.value(QStringLiteral("hold")).toBool() || !controller_->playerGameRunning()) return;
        lobbyAskKey_ = QStringLiteral("lobby-%1/%2").arg(lobbyId).arg(lobbyMatches_);
        lobbyAskLine_.clear();
        lobbyChoice_.clear();
        lobbyAskClock_.start();
        lobbyAskTimer_.start(kLobbyChoiceSeconds * 1000);
        QTimer::singleShot(0, this, &MenuBridge::lobbyAsk);  // after the controller's `hold`
        markDirty();
    });
    connect(controller_, &MatchController::seriesChanged, this, [this](const QJsonObject& series) {
        if (s(series, "state") == QLatin1String("over")) {
            series_ = {};
            seriesOver_ = series;
            seriesOverClock_.start();
            showMessage(seriesOverText(series));
            server_->send({{QStringLiteral("type"), QStringLiteral("profile")}});
        } else {
            series_ = series;
            seriesClock_.start();
            seriesOver_ = {};
        }
        markDirty();
    });
    // what the launcher had to do by itself (a match that could not be played, the menu left during a search)
    connect(controller_, &MatchController::notice, this, [this](const QString& text) { showMessage(text, true); });
    connect(controller_, &MatchController::playerGameChanged, this, [this](bool running) {
        if (running && controller_->game()) gameId_ = controller_->game()->gameId();
        if (!running) onGameEnded();
        markDirty();
    });
}

// --- ui.json ---------------------------------------------------------------------------------------

void MenuBridge::markDirty() {
    if (!dirtyTimer_.isActive()) dirtyTimer_.start();
    emit changed();
}

QString MenuBridge::gameId() const {
    return controller_->playerGameRunning() ? controller_->game()->gameId() : gameId_;
}

QString MenuBridge::sessionDir() const {
    return controller_->playerGameRunning() ? controller_->game()->sessionDir() : QString();
}

QString MenuBridge::mode() const {
    const Game* g = GameData::instance().game(gameId());
    const QString saved = cfg::get(QStringLiteral("ui/%1/online_mode").arg(gameId()), QStringLiteral("battle")).toString();
    const GameMode* m = g ? g->mode(saved) : nullptr;
    return m && m->online && !m->lobbyOnly ? saved : QStringLiteral("battle");
}

// what this game can search: its online modes but Online Training (a lobby's), Ranked where the mode is ranked
QJsonArray MenuBridge::modesJson() const {
    QJsonArray out;
    if (const Game* g = GameData::instance().game(gameId()))
        for (const GameMode& m : g->onlineModes())
            if (!m.lobbyOnly)
                out.append(QJsonObject{{QStringLiteral("id"), m.id}, {QStringLiteral("name"), plain(m.name)},
                                       {QStringLiteral("ranked"), m.ranked}});
    return out;
}

// ONLINE SETTINGS (LAUNCHER.md 4.5): the queue pages' and Settings' online choices, saved under their own keys. No
// practice while searching (the OPFG game goes to its select during a search, decision 18) and no death traps (MK's)
QJsonArray MenuBridge::settingsJson() const {
    QJsonArray out;
    QStringList regions;
    QString region;
    for (const auto& [id, name] : GameData::regions()) {
        regions << name;
        if (id == cfg::region()) region = name;
    }
    out.append(row(QStringLiteral("region"), QStringLiteral("Region"), region, regions));
    QStringList pings;
    for (const int ms : kMaxPings) pings << pingName(ms);
    out.append(row(QStringLiteral("max_ping"), QStringLiteral("Max ping"), pingName(cfg::maxPing()), pings));
    out.append(row(QStringLiteral("strict"), QStringLiteral("Strict ranked search"), cfg::strict() ? kOn : kOff, {kOn, kOff}));
    out.append(row(QStringLiteral("search_again"), QStringLiteral("Search again"), cfg::searchAgain() ? kOn : kOff,
                   {kOn, kOff}));
    QStringList delays;
    for (int f = 0; f <= 4; f++) delays << delayName(f);
    out.append(row(QStringLiteral("delay"), QStringLiteral("Input delay"), delayName(cfg::inputDelay()), delays));
    out.append(row(QStringLiteral("auto_delay"), QStringLiteral("Auto delay for ping"), cfg::autoDelay() ? kOn : kOff,
                   {kOn, kOff}));
    out.append(row(QStringLiteral("match_sound"), QStringLiteral("Match found sound"), cfg::matchSound() ? kOn : kOff,
                   {kOn, kOff}));
    return out;
}

// a roster's words on the game's pages; rosterId takes them or the id back (anything else: "")
QString MenuBridge::rosterName(const QString& id) {
    if (id == QLatin1String("cross")) return QStringLiteral("Cross battle");
    return QStringLiteral("One Piece");
}

QString MenuBridge::rosterId(const QString& value) {
    for (const char* id : {"op", "cross"}) {
        const QString r = QString::fromLatin1(id);
        if (value.compare(r, Qt::CaseInsensitive) == 0 || value.compare(rosterName(r), Qt::CaseInsensitive) == 0) return r;
    }
    return QString();
}

// CREATE LOBBY: what the launcher's Create lobby window offers (its name is the player's: the game has no keyboard)
QJsonArray MenuBridge::lobbyOptionsJson() const {
    // CREATE LOBBY in the game (LAUNCHER.md 4.5): one mode, battle; private or not, its password 4 digits the game asks
    // the host for on the pad. Its name is the player's (the game has no keyboard)
    // Watchers (round 12): others may join to watch (up to 6), the game playing the fight from its feed
    // Roster (LAUNCHER.md 4.9): One Piece's fighters, or a cross battle of both games'. A game that cannot play the
    // second has it in `off` with the reason; Dragon Ball's game has no such row
    QJsonArray out{row(QStringLiteral("private"), QStringLiteral("Private"), kOff, {kOff, kOn}),
                   row(QStringLiteral("watchers"), QStringLiteral("Watchers"), kOff, {kOff, kOn})};
    const QJsonArray offered = rosterJson().value(QStringLiteral("values")).toArray();
    if (!offered.isEmpty()) {
        QStringList names, off;
        QString why;
        for (const auto& v : offered) {
            const QJsonObject r = v.toObject();
            names << s(r, "name");
            if (!r.value(QStringLiteral("grey")).toBool()) continue;
            off << s(r, "name");
            why = s(r, "why");
        }
        QJsonObject o = row(QStringLiteral("roster"), QStringLiteral("Roster"), names.first(), names);
        o.insert(QStringLiteral("off"), QJsonArray::fromStringList(off));
        o.insert(QStringLiteral("why"), why);
        out.append(o);
    }
    return out;
}

// the rosters of a Casual search (contract/link.json `roster`): the game's menu steps through `values` on its CASUAL
// row; one this game cannot play is grey and says why. Only One Piece's game has a choice
QJsonObject MenuBridge::rosterJson() const {
    QJsonArray values;
    if (gameId() == QLatin1String("op")) {
        const QStringList can = controller_->rosters();
        for (const char* id : {"op", "cross"}) {
            const QString r = QString::fromLatin1(id);
            const bool grey = !can.contains(r);
            values.append(QJsonObject{{QStringLiteral("key"), r}, {QStringLiteral("name"), rosterName(r)},
                                      {QStringLiteral("grey"), grey},
                                      {QStringLiteral("why"), grey ? plain(noCross()) : QString()}});
        }
    }
    return {{QStringLiteral("value"), QStringLiteral("op")}, {QStringLiteral("values"), values}};
}

QString MenuBridge::noCross() { return tr("Needs Dragon Ball's files."); }

// the player's record in this game's chosen mode: ranked in a ranked mode (its title, from the ladder when never
// played), Casual's wins and losses in the others
QJsonObject MenuBridge::accountJson() const {
    QString state;
    switch (server_->state()) {
    case ServerClient::State::Offline: state = QStringLiteral("offline"); break;
    case ServerClient::State::Connecting: state = QStringLiteral("connecting"); break;
    case ServerClient::State::Online: state = QStringLiteral("signed_out"); break;
    case ServerClient::State::LoggedIn: state = QStringLiteral("signed_in"); break;
    }
    const bool in = server_->isLoggedIn();
    const Game* g = GameData::instance().game(gameId());
    const GameMode* m = g ? g->mode(mode()) : nullptr;
    const bool ranked = m && m->ranked;
    const QJsonObject entry = stats_.value(gameId()).toObject().value(mode()).toObject()
                                  .value(ranked ? QStringLiteral("ranked") : QStringLiteral("casual")).toObject();
    QString title;
    int elo = 0;
    if (in && ranked) {
        elo = entry.value(QStringLiteral("elo")).toInt(1500);
        title = entry.contains(QStringLiteral("title")) ? s(entry, "title")
                                                         : ladderTitle(server_->welcome().value(QStringLiteral("ranks")).toArray(), elo);
    }
    return {{QStringLiteral("state"), state},
            {QStringLiteral("name"), in ? plain(server_->accountName()) : QString()},
            {QStringLiteral("rank"), plain(title)},
            {QStringLiteral("badge"), style::rankKey(title)},
            {QStringLiteral("elo"), elo},
            {QStringLiteral("wins"), in ? entry.value(QStringLiteral("wins")).toInt() : 0},
            {QStringLiteral("losses"), in ? entry.value(QStringLiteral("losses")).toInt() : 0},
            {QStringLiteral("error"), in ? QString() : plain(accountError_)}};
}

QJsonObject MenuBridge::serverJson() const {
    const bool online = server_->isOnline();
    const QJsonObject game = online_.value(QStringLiteral("games")).toObject().value(gameId()).toObject();
    return {{QStringLiteral("online"), online ? online_.value(QStringLiteral("count")).toInt() : 0},
            {QStringLiteral("in_matches"),
             online ? game.value(QStringLiteral("matches")).toInt(online_.value(QStringLiteral("playing")).toInt()) : 0},
            {QStringLiteral("notice"),
             noticeClock_.isValid() && noticeClock_.elapsed() < 120000 ? plain(notice_) : QString()}};
}

QJsonObject MenuBridge::queueJson() const {
    using P = MatchController::Phase;
    const P p = controller_->phase();
    const QJsonObject found = controller_->currentFound();
    const bool queueMatch = found.isEmpty() || s(found, "lobby").isEmpty();
    QString state = QStringLiteral("idle");
    if (p == P::Searching) state = QStringLiteral("searching");
    else if (queueMatch && p == P::Found) state = QStringLiteral("found");
    else if (queueMatch && p == P::Connecting) state = peerSeen_ ? QStringLiteral("connecting") : QStringLiteral("accepted");
    else if (queueMatch && p == P::Starting) state = QStringLiteral("starting");
    const bool active = state != QLatin1String("idle");
    const QueueRequest req = controller_->lastRequest();
    const bool ranked = !found.isEmpty() ? found.value(QStringLiteral("ranked")).toBool() : req.ranked;
    const QString mode = !found.isEmpty() ? s(found, "mode") : req.mode;
    const QJsonObject opp = found.value(QStringLiteral("opponent")).toObject();
    const QJsonObject conn = found.value(QStringLiteral("connection")).toObject();
    const int ping = conn.value(QStringLiteral("estimate")).toInt(-1) >= 0 ? conn.value(QStringLiteral("estimate")).toInt()
                                                                          : conn.value(QStringLiteral("ping")).toInt(0);
    const int left = state == QLatin1String("found") && foundClock_.isValid()
                         ? std::max(0, acceptTimeout_ - int(foundClock_.elapsed() / 1000))
                         : 0;
    const QString name = s(opp, "name").isEmpty() ? tr("your opponent") : s(opp, "name");
    QString text;
    if (state == QLatin1String("searching")) {
        text = ranked ? tr("Searching for a ranked match.") : tr("Searching for a Casual match.");
        if (const int raised = controller_->raisedMaxPing()) text += tr(" Ping limit now %1 ms.").arg(raised);
    } else if (state == QLatin1String("found")) {
        text = tr("Match found: accept within %1 s.").arg(left);
    } else if (state == QLatin1String("accepted")) {
        text = tr("Accepted. Waiting for %1.").arg(name);
    } else if (state == QLatin1String("connecting")) {
        text = tr("Connecting to %1.").arg(name);
    } else if (state == QLatin1String("starting")) {
        text = tr("Starting the match against %1.").arg(name);
    }
    return {{QStringLiteral("state"), state},
            {QStringLiteral("kind"), active ? (ranked ? QStringLiteral("ranked") : QStringLiteral("casual")) : QString()},
            {QStringLiteral("mode"), active ? mode : QString()},
            {QStringLiteral("secs"), state == QLatin1String("searching") ? controller_->searchSeconds() : 0},
            {QStringLiteral("accept_left"), left},
            {QStringLiteral("opponent"), active ? plain(s(opp, "name")) : QString()},
            {QStringLiteral("opponent_rank"), active ? plain(s(opp, "title")) : QString()},
            {QStringLiteral("ping"), active && state != QLatin1String("searching") ? ping : 0},
            {QStringLiteral("text"), plain(text)}};
}

QString MenuBridge::seriesOverText(const QJsonObject& series) const {
    const QString me = server_->accountName();
    const QString opp = s(series, "opponent"), outcome = s(series, "outcome");
    const QString score = QStringLiteral("%1-%2").arg(series.value(QStringLiteral("you")).toInt())
                              .arg(series.value(QStringLiteral("them")).toInt());
    const bool iLeft = s(series, "left") == me;
    QString text;
    if (!series.value(QStringLiteral("ranked")).toBool()) {
        if (outcome == QLatin1String("left"))
            text = iLeft ? tr("You left the series with %1, %2.").arg(opp, score) : tr("%1 left the series, %2.").arg(opp, score);
        else if (outcome == QLatin1String("disconnected"))
            text = tr("Lost the connection to %1: series over, %2.").arg(opp, score);
        else
            text = tr("No rematch with %1, %2.").arg(opp, score);
    } else if (outcome == QLatin1String("won")) {
        text = s(series, "winner") == me ? tr("You won the set against %1, %2!").arg(opp, score)
                                         : tr("%1 won the set, %2.").arg(opp, score);
    } else if (outcome == QLatin1String("forfeit")) {
        text = iLeft ? tr("You left the set at %1: a loss.").arg(score) : tr("%1 left the set at %2: you win.").arg(opp, score);
    } else {
        text = tr("The set with %1 ended without a result.").arg(opp);
    }
    const QJsonObject e = series.value(QStringLiteral("elo")).toObject().value(me).toObject();
    if (!e.isEmpty()) {
        const int delta = e.value(QStringLiteral("delta")).toInt();
        text += tr(" Elo %1 (%2%3).").arg(e.value(QStringLiteral("after")).toInt())
                    .arg(delta >= 0 ? QStringLiteral("+") : QString()).arg(delta);
        const QString was = s(e, "title_before"), rank = s(e, "title_after");
        if (!rank.isEmpty() && was != rank) text += (delta > 0 ? tr(" Up to %1!") : tr(" Down to %1.")).arg(rank);
    }
    return text;
}

QString MenuBridge::seriesText() const {
    const QString opp = s(series_, "opponent");
    const bool ranked = series_.value(QStringLiteral("ranked")).toBool();
    const int you = series_.value(QStringLiteral("you")).toInt(), them = series_.value(QStringLiteral("them")).toInt();
    const QString score = tr("You %1, %2 %3.").arg(you).arg(opp).arg(them);
    if (s(series_, "state") != QLatin1String("between"))
        return ranked ? tr("Set against %1, first to %2. %3").arg(opp).arg(series_.value(QStringLiteral("need")).toInt()).arg(score)
                      : tr("Casual against %1. %2").arg(opp, score);
    const int left = std::max(0, series_.value(QStringLiteral("seconds_left")).toInt() -
                                     int(seriesClock_.isValid() ? seriesClock_.elapsed() / 1000 : 0));
    if (ranked) return tr("%1 Next match once both games are ready.").arg(score);
    if (series_.value(QStringLiteral("you_ready")).toBool()) return tr("%1 Waiting for %2 (%3 s).").arg(score, opp).arg(left);
    if (series_.value(QStringLiteral("them_ready")).toBool()) return tr("%1 %2 wants a rematch (%3 s).").arg(score, opp).arg(left);
    return tr("%1 Rematch? (%2 s)").arg(score).arg(left);
}

QJsonObject MenuBridge::seriesJson() const {
    QJsonObject out{{QStringLiteral("kind"), QString()}, {QStringLiteral("opponent"), QString()},
                    {QStringLiteral("mine"), 0}, {QStringLiteral("theirs"), 0}, {QStringLiteral("to"), 0},
                    {QStringLiteral("state"), QString()}, {QStringLiteral("text"), QString()},
                    {QStringLiteral("secs"), 0}, {QStringLiteral("match"), 0}, {QStringLiteral("them_choice"), QString()},
                    {QStringLiteral("outcome"), QString()}, {QStringLiteral("elo"), 0}, {QStringLiteral("elo_delta"), 0},
                    {QStringLiteral("rank"), QString()}};
    const QJsonObject& sr = !series_.isEmpty() ? series_ : seriesOver_;
    if (sr.isEmpty() || (series_.isEmpty() && !(seriesOverClock_.isValid() && seriesOverClock_.elapsed() < 30000)))
        return out;
    const bool ranked = sr.value(QStringLiteral("ranked")).toBool();
    const QString st = s(sr, "state");
    const bool over = st == QLatin1String("over"), between = st == QLatin1String("between");
    const QString me = server_->accountName();
    // the end, from this player's side (LAUNCHER.md 4.5): won, lost, left, they_left, timeout, void, disconnected
    QString outcome;
    if (over) {
        const QString how = s(sr, "outcome");
        if (how == QLatin1String("won")) outcome = s(sr, "winner") == me ? QStringLiteral("won") : QStringLiteral("lost");
        else if (how == QLatin1String("forfeit") || how == QLatin1String("left"))
            outcome = s(sr, "left") == me ? QStringLiteral("left") : QStringLiteral("they_left");
        else outcome = how;
    }
    const QJsonObject e = over ? sr.value(QStringLiteral("elo")).toObject().value(me).toObject() : QJsonObject();
    const QString them = between && sr.value(QStringLiteral("them_ready")).toBool() &&
                                 sr.value(QStringLiteral("them_can_choose")).toBool(true)
                             ? s(sr, "them_choice") : QString();
    const int played = sr.value(QStringLiteral("played")).toInt();
    out = {{QStringLiteral("kind"), ranked ? QStringLiteral("ranked") : QStringLiteral("casual")},
           {QStringLiteral("opponent"), plain(s(sr, "opponent"))},
           {QStringLiteral("mine"), sr.value(QStringLiteral("you")).toInt()},
           {QStringLiteral("theirs"), sr.value(QStringLiteral("them")).toInt()},
           {QStringLiteral("to"), ranked ? sr.value(QStringLiteral("need")).toInt() : 0},
           {QStringLiteral("state"), over ? QStringLiteral("over")
                                     : between ? (sr.value(QStringLiteral("you_ready")).toBool() ? QStringLiteral("waiting")
                                                                                                  : QStringLiteral("choosing"))
                                               : QStringLiteral("playing")},
           {QStringLiteral("text"), plain(over ? seriesOverText(sr) : seriesText())},
           {QStringLiteral("secs"), between ? controller_->choiceSecondsLeft() : 0},
           {QStringLiteral("match"), over ? played : played + 1},
           {QStringLiteral("them_choice"), them == QLatin1String("rematch") || them == QLatin1String("select") ? them : QString()},
           {QStringLiteral("outcome"), outcome},
           {QStringLiteral("elo"), e.value(QStringLiteral("after")).toInt()},
           {QStringLiteral("elo_delta"), e.value(QStringLiteral("delta")).toInt()},
           {QStringLiteral("rank"), plain(s(e, "title_after"))}};
    return out;
}

QJsonObject MenuBridge::me() const {
    for (const auto& v : lobby_.value(QStringLiteral("members")).toArray())
        if (s(v.toObject(), "name") == server_->accountName()) return v.toObject();
    return {};
}

QString MenuBridge::lobbyOpponent() const {
    const QString mine = server_->accountName();
    for (const auto& v : lobby_.value(QStringLiteral("members")).toArray()) {
        const QJsonObject m = v.toObject();
        if (!m.value(QStringLiteral("spectator")).toBool() && s(m, "name") != mine) return s(m, "name");
    }
    return {};
}

bool MenuBridge::lobbyOnly() const {
    const Game* g = GameData::instance().game(s(lobby_, "game"));
    const GameMode* m = g ? g->mode(s(lobby_, "mode")) : nullptr;
    return m && m->lobbyOnly;
}

// the last match's spectators rate its winner, once each, while the rating is open (LobbyPage::updateRating)
bool MenuBridge::mayRate() const {
    const QJsonObject r = lobby_.value(QStringLiteral("rating")).toObject();
    const QString mine = server_->accountName();
    return !r.isEmpty() && rateEndsMs_ > now() && s(r, "match") != ratedMatch_ &&
           r.value(QStringLiteral("raters")).toArray().contains(mine) &&
           !r.value(QStringLiteral("rated")).toArray().contains(mine);
}

// the room from this player's side (LAUNCHER.md 4.5 lobby.state): waiting (alone), open, starting, match, after
QString MenuBridge::lobbyState() const {
    if (lobby_.isEmpty()) return {};
    if (!lobbyAskKey_.isEmpty()) return QStringLiteral("after");
    if (s(lobby_, "state") == QLatin1String("in_match")) return QStringLiteral("match");
    if (startsAtMs_) return QStringLiteral("starting");
    return lobbyOpponent().isEmpty() ? QStringLiteral("waiting") : QStringLiteral("open");
}

QJsonObject MenuBridge::member(const QString& name) const {
    for (const auto& v : lobby_.value(QStringLiteral("members")).toArray())
        if (s(v.toObject(), "name") == name) return v.toObject();
    return {};
}

// whom the room waits for: the one not ready yet, or the one still picking ("" for nobody)
QString MenuBridge::lobbyTurn() const {
    const QString st = lobbyState(), opp = lobbyOpponent(), mine = server_->accountName();
    if (st == QLatin1String("open")) {
        const bool meReady = me().value(QStringLiteral("ready")).toBool();
        const bool themReady = member(opp).value(QStringLiteral("ready")).toBool();
        if (meReady && !themReady) return opp;
        if (themReady && !meReady) return mine;
    } else if (st == QLatin1String("match")) {
        const QString pick = controller_->pickState();
        if (pick == QLatin1String("picking")) return mine;
        if (pick == QLatin1String("waiting")) return opp;
    }
    return {};
}

QString MenuBridge::lobbyText() const {
    const QString st = lobbyState(), opp = lobbyOpponent(), code = s(lobby_, "id");
    if (st == QLatin1String("after")) return tr("Rematch, pick again or back to the room?");
    if (st == QLatin1String("match")) {
        const QString pick = controller_->pickState();
        if (pick == QLatin1String("picking")) return tr("Pick your team: %1 s.").arg(controller_->pickSecondsLeft());
        if (pick == QLatin1String("waiting")) return tr("Waiting for %1 to pick: %2 s.").arg(opp).arg(controller_->pickSecondsLeft());
        return tr("Match against %1.").arg(opp);
    }
    if (st == QLatin1String("starting")) return tr("Both ready: starting in %1 s.").arg(secondsLeft(startsAtMs_));
    if (st == QLatin1String("waiting"))
        return lobby_.value(QStringLiteral("locked")).toBool() ? tr("Waiting for a player. Share the code %1 and the password.").arg(code)
                                                               : tr("Waiting for a player. Share the code %1.").arg(code);
    if (controller_->inMatch()) return tr("Your game still shows the last match.");
    if (me().value(QStringLiteral("ready")).toBool()) return tr("You are ready. Waiting for %1.").arg(opp);
    if (member(opp).value(QStringLiteral("ready")).toBool()) return tr("%1 is ready: Ready, and the match starts.").arg(opp);
    return tr("%1 is here: Ready, and the match starts.").arg(opp);
}

// what the player may do in the lobby now, in order (LobbyPage::updateControls' buttons, and its rating row)
QJsonArray MenuBridge::lobbyActions() const {
    // the room in the game (LAUNCHER.md 4.5): Ready or Not ready (greyed while a match is on or its end still plays),
    // and always Leave lobby. No watching, no line, no rating: those are the launcher's own lobby pages
    QJsonArray out;
    if (me().value(QStringLiteral("spectator")).toBool()) {  // a watcher: nothing to ready, only leave
        out.append(action(QStringLiteral("leave"), tr("Leave lobby")));
        return out;
    }
    const QString st = lobbyState();
    const bool busy = st == QLatin1String("match") || st == QLatin1String("after") || controller_->inMatch();
    if (me().value(QStringLiteral("ready")).toBool()) out.append(action(QStringLiteral("unready"), tr("Not ready"), !busy));
    else out.append(action(QStringLiteral("ready"), tr("Ready"), !busy));
    out.append(action(QStringLiteral("leave"), tr("Leave lobby")));
    return out;
}

QJsonObject MenuBridge::lobbyJson() const {
    if (lobby_.isEmpty()) return {};
    const QString mine = server_->accountName(), opp = lobbyOpponent();
    QJsonArray list, watchers;
    for (const auto& v : lobby_.value(QStringLiteral("members")).toArray()) {
        const QJsonObject m = v.toObject();
        if (m.value(QStringLiteral("spectator")).toBool()) {  // the room's watchers, apart from its two players
            watchers.append(QJsonObject{{QStringLiteral("name"), plain(s(m, "name"))},
                                        {QStringLiteral("me"), s(m, "name") == mine}});
            continue;
        }
        const QString name = s(m, "name");
        const bool host = m.value(QStringLiteral("host")).toBool() || name == s(lobby_, "host");
        const bool ready = m.value(QStringLiteral("ready")).toBool();
        // this room's wins between the two (counted here, from the results; a new opponent starts at 0)
        const bool counted = !opp.isEmpty() && opp == lobbyScoreOpp_;
        const int wins = !counted ? 0 : name == mine ? lobbyWinsMine_ : lobbyWinsTheirs_;
        QStringList words;
        if (host) words << tr("Host");
        words << (ready ? tr("Ready") : tr("Not ready"));
        list.append(QJsonObject{{QStringLiteral("name"), plain(name)},
                                {QStringLiteral("me"), name == mine},
                                {QStringLiteral("host"), host},
                                {QStringLiteral("ready"), ready},
                                {QStringLiteral("wins"), wins},
                                {QStringLiteral("text"), plain(words.join(QStringLiteral(", ")))}});
    }
    const QString st = lobbyState();
    return {{QStringLiteral("code"), s(lobby_, "id")},
            {QStringLiteral("name"), plain(s(lobby_, "name"))},
            {QStringLiteral("host"), plain(s(lobby_, "host"))},
            {QStringLiteral("state"), st},
            {QStringLiteral("starts_in"), st == QLatin1String("starting") ? secondsLeft(startsAtMs_) : 0},
            {QStringLiteral("turn"), plain(lobbyTurn())},
            {QStringLiteral("text"), plain(lobbyText())},
            {QStringLiteral("lines"), QJsonArray::fromStringList(chat_.mid(std::max<qsizetype>(0, chat_.size() - 4)))},
            {QStringLiteral("locked"), lobby_.value(QStringLiteral("locked")).toBool()},
            {QStringLiteral("password"), s(lobby_, "host") == mine ? plain(lobbyPassword_) : QString()},
            {QStringLiteral("members"), list},
            {QStringLiteral("watchers"), watchers},
            {QStringLiteral("watching"), me().value(QStringLiteral("spectator")).toBool()},
            {QStringLiteral("roster"), s(lobby_, "roster").isEmpty() ? QStringLiteral("op") : s(lobby_, "roster")},
            {QStringLiteral("actions"), lobbyActions()}};
}

// the pick clock (LAUNCHER.md 4.5 `pick`): the same seconds on both PCs, whose pick the room or the select waits for
QJsonObject MenuBridge::pickJson() const {
    const QString st = controller_->pickState();
    const bool on = controller_->phase() == MatchController::Phase::Starting;
    const QString opp = on ? s(controller_->currentFound().value(QStringLiteral("opponent")).toObject(), "name") : QString();
    const int secs = st.isEmpty() ? 0 : controller_->pickSecondsLeft();
    QString text;
    if (st == QLatin1String("picking"))
        text = controller_->pickTheirs() ? tr("%1 has picked: %2 s.").arg(opp).arg(secs) : tr("Pick your team: %1 s.").arg(secs);
    else if (st == QLatin1String("waiting"))
        text = tr("Waiting for %1 to pick: %2 s.").arg(opp).arg(secs);
    return {{QStringLiteral("state"), st},
            {QStringLiteral("secs"), secs},
            {QStringLiteral("opponent"), plain(st.isEmpty() ? QString() : opp)},
            {QStringLiteral("me_picked"), on && controller_->pickMine()},
            {QStringLiteral("them_picked"), on && controller_->pickTheirs()},
            {QStringLiteral("text"), plain(text)}};
}

QJsonObject MenuBridge::state() const {
    const Game* g = GameData::instance().game(gameId());
    QJsonArray list;
    for (const auto& v : lobbies_) {
        // the game's lobbies (LAUNCHER.md 4.5): battles of two, not this player's own; King of the Hill and Online
        // Training rooms (the launcher's pages make them) are not for the game's menu
        const QJsonObject lb = v.toObject();
        const GameMode* m = g ? g->mode(s(lb, "mode")) : nullptr;
        if ((m && m->lobbyOnly) || lb.value(QStringLiteral("koth")).toBool() || s(lb, "id") == s(lobby_, "id")) continue;
        const int players = lb.value(QStringLiteral("players")).toInt();
        const QString state = s(lb, "state") == QLatin1String("in_match") ? QStringLiteral("playing")
                              : players >= 2                             ? QStringLiteral("full")
                                                                         : QStringLiteral("open");
        QString text = QStringLiteral("%1/2").arg(players);
        if (state == QLatin1String("playing")) text += tr(" PLAYING");
        if (lb.value(QStringLiteral("locked")).toBool()) text += tr(" LOCKED");
        if (s(lb, "roster") == QLatin1String("cross")) text += tr(" CROSS");
        // watchers (round 13): the places left to watch in it; 0 when it takes none or they are taken
        const int maxWatch = lb.value(QStringLiteral("max_spectators")).toInt();
        const int watchLeft = std::max(0, maxWatch - lb.value(QStringLiteral("spectators")).toInt());
        list.append(QJsonObject{{QStringLiteral("code"), s(lb, "id")},
                                {QStringLiteral("watchers"), watchLeft},
                                {QStringLiteral("roster"), s(lb, "roster").isEmpty() ? QStringLiteral("op") : s(lb, "roster")},
                                {QStringLiteral("watchers_max"), maxWatch},
                                {QStringLiteral("name"), plain(s(lb, "name"))},
                                {QStringLiteral("host"), plain(s(lb, "host"))},
                                {QStringLiteral("players"), players},
                                {QStringLiteral("max"), 2},
                                {QStringLiteral("state"), state},
                                {QStringLiteral("locked"), lb.value(QStringLiteral("locked")).toBool()},
                                {QStringLiteral("text"), plain(text)}});
    }
    QJsonArray rows;
    for (const auto& v : board_) {
        const QJsonObject r = v.toObject();
        rows.append(QJsonObject{{QStringLiteral("place"), r.value(QStringLiteral("rank")).toInt()},
                                {QStringLiteral("name"), plain(s(r, "name"))},
                                {QStringLiteral("rank"), plain(s(r, "title"))},
                                {QStringLiteral("elo"), r.value(QStringLiteral("elo")).toInt()},
                                {QStringLiteral("wins"), r.value(QStringLiteral("wins")).toInt()},
                                {QStringLiteral("losses"), r.value(QStringLiteral("losses")).toInt()},
                                {QStringLiteral("me"), s(r, "name") == server_->accountName()}});
    }
    const QJsonObject lobby = lobbyJson();
    return {{QStringLiteral("v"), 1},
            {QStringLiteral("t"), now()},
            {QStringLiteral("game"), gameId()},
            {QStringLiteral("account"), accountJson()},
            {QStringLiteral("server"), serverJson()},
            {QStringLiteral("modes"), modesJson()},
            {QStringLiteral("mode"), mode()},
            {QStringLiteral("settings"), settingsJson()},
            {QStringLiteral("lobby_options"), lobbyOptionsJson()},
            {QStringLiteral("roster"), rosterJson()},
            {QStringLiteral("queue"), queueJson()},
            {QStringLiteral("series"), seriesJson()},
            {QStringLiteral("lobbies"), QJsonObject{{QStringLiteral("at"), lobbiesAt_}, {QStringLiteral("list"), list},
                                                    {QStringLiteral("join"), QJsonObject{{QStringLiteral("code"), joinCode_},
                                                                                         {QStringLiteral("state"), joinState_},
                                                                                         {QStringLiteral("why"), joinWhy_},
                                                                                         {QStringLiteral("n"), joinN_},
                                                                                         {QStringLiteral("at"), joinAt_}}}}},
            {QStringLiteral("pick"), pickJson()},
            // the fight this game plays from a feed (LAUNCHER.md 4.5 Watching): "" or watching, and a sentence
            {QStringLiteral("watch"),
             QJsonObject{{QStringLiteral("state"), controller_->phase() == MatchController::Phase::Watching
                                                       ? QStringLiteral("watching") : QString()},
                         {QStringLiteral("text"), controller_->phase() == MatchController::Phase::Watching
                                                      ? plain(controller_->phaseText()) : QString()}}},
            {QStringLiteral("lobby"), lobby.isEmpty() ? QJsonValue(QJsonValue::Null) : QJsonValue(lobby)},
            {QStringLiteral("leaderboard"), QJsonObject{{QStringLiteral("at"), boardAt_},
                                                        {QStringLiteral("mode"), boardMode_.isEmpty() ? mode() : boardMode_},
                                                        {QStringLiteral("rows"), rows}}},
            {QStringLiteral("message"), message_},
            {QStringLiteral("update"), update_}};
}

void MenuBridge::writeUi() {
    const QString dir = sessionDir();
    if (dir.isEmpty()) {
        lastDir_.clear();
        return;
    }
    if (dir != lastDir_) {
        lastDir_ = dir;
        // the online counts once the game is there to show them, and every half minute after
        if (server_->isOnline()) server_->send({{QStringLiteral("type"), QStringLiteral("online")}});
    }
    static int ticks = 0;
    if (!dirtyTimer_.isActive() && ++ticks % 30 == 0 && server_->isOnline())
        server_->send({{QStringLiteral("type"), QStringLiteral("online")}});
    QString err;
    if (!winutil::writeFileAtomic(QDir(dir).filePath(QStringLiteral("ui.json")),
                                  QJsonDocument(state()).toJson(QJsonDocument::Compact) + '\n', &err))
        applog::write(QStringLiteral("bridge: %1").arg(err));
}

void MenuBridge::setUpdate(const QString& version, const QString& text) {
    update_ = {{QStringLiteral("version"), plain(version)}, {QStringLiteral("text"), plain(text)}};
    markDirty();
}

void MenuBridge::showMessage(const QString& text, bool error) {
    if (text.isEmpty()) return;
    message_ = {{QStringLiteral("id"), message_.value(QStringLiteral("id")).toInt() + 1},
                {QStringLiteral("kind"), error ? QStringLiteral("error") : QStringLiteral("info")},
                {QStringLiteral("text"), plain(text)}};
    applog::write(QStringLiteral("bridge: message %1").arg(text));
    markDirty();
}

// The player's game went from its online menu (`ready`) to somewhere else in itself (`away`): the controller stops a
// search and calls off a match; a lobby's Ready is taken back here (the player readies again once back)
void MenuBridge::onGameStatus() {
    GameProcess* g = controller_->game();
    const QString st = g && g->menus() && g->isRunning() ? g->state() : QString();
    const QString was = lastState_;
    lastState_ = st;
    if (!lobbyAskKey_.isEmpty() && lobbyChoice_.isEmpty() && st == QLatin1String("ready")) {
        const QString choice = GameProcess::parseKeys(g->status()).value(QStringLiteral("choice"));
        if (choice == QLatin1String("rematch") || choice == QLatin1String("select") || choice == QLatin1String("leave"))
            lobbyMenuChoice(choice);
    }
    if (st == QLatin1String("away") && was == QLatin1String("ready") && !lobby_.isEmpty() &&
        me().value(QStringLiteral("ready")).toBool() && !me().value(QStringLiteral("spectator")).toBool() &&
        s(lobby_, "state") != QLatin1String("in_match") && server_->isLoggedIn()) {
        applog::write(QStringLiteral("bridge: the game left its online menu: no longer ready in the lobby"));
        sendReady(false);
        showMessage(tr("You left the online menu: no longer ready."));
    }
    markDirty();
}

// --- ask.txt ---------------------------------------------------------------------------------------

void MenuBridge::pollAsk() {
    const QString dir = sessionDir();
    if (dir.isEmpty()) return;
    const QString path = QDir(dir).filePath(QStringLiteral("ask.txt"));
    if (!QFileInfo::exists(path)) return;
    // claimed by renaming it, as the game claims cmd.txt (3.3): a line written while this reads is never lost
    const QString taken = path + QStringLiteral(".taken");
    const std::wstring from = QDir::toNativeSeparators(path).toStdWString(), to = QDir::toNativeSeparators(taken).toStdWString();
    if (!MoveFileExW(from.c_str(), to.c_str(), MOVEFILE_REPLACE_EXISTING)) return;  // the game is writing it: next time
    const QString line = QString::fromLatin1(winutil::readShared(taken)).section(QLatin1Char('\n'), 0, 0).trimmed();
    if (line.isEmpty()) return;
    // what the game said before it asked goes first (a result written just before leaving the lobby is reported as
    // the result, not as leaving the match)
    if (GameProcess* g = controller_->game()) g->readStatusNow();
    ask(line);
}

void MenuBridge::refuse(const QString& verb, const QString& why) {
    applog::write(QStringLiteral("bridge: %1 not done: %2").arg(verb, why));
    showMessage(why, true);
}

void MenuBridge::ask(const QString& line) {
    QHash<QString, QString> keys;
    const QString verb = parseAsk(line, &keys);
    applog::write(QStringLiteral("bridge: %1").arg(line.left(200)));
    if (verb == QLatin1String("queue")) askQueue(keys);
    else if (verb == QLatin1String("cancel")) askCancel();
    else if (verb == QLatin1String("accept")) askAccept(true);
    else if (verb == QLatin1String("decline")) askAccept(false);
    else if (verb == QLatin1String("leave")) askLeave();
    else if (verb == QLatin1String("mode")) askMode(keys.value(QStringLiteral("value")));
    else if (verb == QLatin1String("set")) askSet(keys.value(QStringLiteral("key")), keys.value(QStringLiteral("value")));
    else if (verb == QLatin1String("lobbies")) askLobbies();
    else if (verb == QLatin1String("lobby_create")) askLobbyCreate(keys);
    else if (verb == QLatin1String("lobby_join")) askLobbyJoin(keys);
    else if (verb == QLatin1String("lobby_act")) askLobbyAct(keys.value(QStringLiteral("what")), keys.value(QStringLiteral("value")));
    else if (verb == QLatin1String("leaderboard")) askLeaderboard(keys.value(QStringLiteral("mode")));
    else if (verb == QLatin1String("quit")) {
        // the game's LAUNCHER OPTIONS: CHANGE GAME (then=picker) or CLOSE GAME; the game closes itself once this is
        // taken, and its end leaves the search, the series and the lobby as any closing does (onGameEnded).
        // CHANGE GAME: the game picker in front
        if (keys.value(QStringLiteral("then")) == QLatin1String("picker")) emit wantLauncherInFront();
    }
    else refuse(verb, tr("The launcher does not know \"%1\": update " OPFG_PRODUCT ".").arg(verb.left(20)));
    markDirty();
}

void MenuBridge::askQueue(const QHash<QString, QString>& keys) {
    const QString kind = keys.value(QStringLiteral("kind"));
    if (kind != QLatin1String("ranked") && kind != QLatin1String("casual"))
        return refuse(QStringLiteral("queue"), tr("A search is Ranked or Casual."));
    if (!server_->isLoggedIn()) return refuse(QStringLiteral("queue"), tr("Sign in first, in the launcher."));
    using P = MatchController::Phase;
    const P p = controller_->phase();
    if (p == P::Searching || p == P::Found) return refuse(QStringLiteral("queue"), tr("You are searching already."));
    if (!lobby_.isEmpty()) return refuse(QStringLiteral("queue"), tr("You are in a lobby: leave it first."));
    const Game* g = GameData::instance().game(gameId());
    const QString modeId = keys.value(QStringLiteral("mode"), mode());
    const GameMode* m = g ? g->mode(modeId) : nullptr;
    if (!m || !m->online || m->lobbyOnly) return refuse(QStringLiteral("queue"), tr("That mode cannot be searched for."));
    const bool ranked = kind == QLatin1String("ranked");
    if (ranked && !m->ranked) return refuse(QStringLiteral("queue"), tr("Ranked is team battles only."));
    QueueRequest req;  // as the queue pages build it, the fighter always picked on the game's select screen
    req.game = gameId();
    req.mode = m->id;
    req.ranked = ranked;
    req.region = cfg::region();
    req.maxPing = cfg::maxPing();
    req.strict = ranked && cfg::strict();
    req.character = QString();
    req.delay = std::max(ranked ? 1 : 0, cfg::inputDelay());
    req.deathTraps = !ranked && (!m->deathTraps || cfg::deathTraps());
    // roster= (round 14): a Casual battle's fighters; Ranked is One Piece's alone
    req.roster = rosterId(keys.value(QStringLiteral("roster"), QStringLiteral("op")));
    if (req.roster.isEmpty()) return refuse(QStringLiteral("queue"), tr("roster is op or cross."));
    if (!controller_->rosters().contains(req.roster)) return refuse(QStringLiteral("queue"), noCross());
    QString error;
    if (!controller_->findMatch(req, &error)) return refuse(QStringLiteral("queue"), error);
    seriesOver_ = {};
}

void MenuBridge::askCancel() {
    using P = MatchController::Phase;
    const P p = controller_->phase();
    const bool queueMatch = s(controller_->currentFound(), "lobby").isEmpty();
    if (p == P::Searching || p == P::Found || (p == P::Connecting && queueMatch))
        controller_->cancelSearch();
    else
        refuse(QStringLiteral("cancel"), p == P::Starting ? tr("The match is already starting.") : tr("You are not searching."));
}

void MenuBridge::askAccept(bool accept) {
    using P = MatchController::Phase;
    const P p = controller_->phase();
    // an accepted match can still be called off (the menu's CANCEL) until it starts
    const bool queueMatch = s(controller_->currentFound(), "lobby").isEmpty();
    if (p != P::Found && !(!accept && p == P::Connecting && queueMatch))
        return refuse(accept ? QStringLiteral("accept") : QStringLiteral("decline"), tr("No match waits for an answer."));
    if (accept) {
        accepted_ = true;
        controller_->accept();
    } else {
        controller_->decline();  // the search goes on (cancel ends it)
    }
}

void MenuBridge::askLeave() {
    if (controller_->series().isEmpty()) return refuse(QStringLiteral("leave"), tr("You are not in a set or series."));
    controller_->seriesReady(false);  // the server tells the other player; a ranked set counted already is lost
}

void MenuBridge::askMode(const QString& value) {
    const Game* g = GameData::instance().game(gameId());
    const GameMode* m = g ? g->mode(value) : nullptr;
    if (!m || !m->online || m->lobbyOnly) return refuse(QStringLiteral("mode"), tr("No such mode in this game."));
    cfg::set(QStringLiteral("ui/%1/online_mode").arg(gameId()), value);
}

void MenuBridge::askSet(const QString& key, const QString& value) {
    const auto bad = [&] { refuse(QStringLiteral("set"), tr("That setting cannot be changed here.")); };
    if (key == QLatin1String("region")) {
        for (const auto& [id, name] : GameData::regions())
            if (name == value || id == value) return cfg::set(QStringLiteral("online/region"), id);
        bad();
    } else if (key == QLatin1String("max_ping")) {
        for (const int ms : kMaxPings)
            if (pingName(ms) == value) return cfg::set(QStringLiteral("online/max_ping"), ms);
        bad();
    } else if (key == QLatin1String("strict")) {
        cfg::set(QStringLiteral("online/strict"), on(value));
    } else if (key == QLatin1String("search_again")) {
        cfg::set(QStringLiteral("online/search_again"), on(value));
    } else if (key == QLatin1String("delay")) {
        bool ok = false;
        const int frames = value.section(QLatin1Char(' '), 0, 0).toInt(&ok);
        if (!ok || frames < 0 || frames > 4) return bad();
        cfg::set(QStringLiteral("online/delay"), frames);
    } else if (key == QLatin1String("auto_delay")) {
        cfg::set(QStringLiteral("online/auto_delay"), on(value));
    } else if (key == QLatin1String("match_sound")) {
        cfg::set(QStringLiteral("online/match_sound"), on(value));
    } else {
        bad();
    }
}

void MenuBridge::askLobbies() {
    if (!server_->isLoggedIn()) return refuse(QStringLiteral("lobbies"), tr("Sign in first, in the launcher."));
    server_->send({{QStringLiteral("type"), QStringLiteral("lobby_list")}, {QStringLiteral("game"), gameId()}});
    listWanted_.start();
    if (!listTimer_.isActive()) listTimer_.start();
    if (joinState_ != QLatin1String("joining")) {
        joinCode_.clear();
        joinState_.clear();
        joinWhy_.clear();
    }
}

void MenuBridge::sendJoin(const QJsonObject& msg) {
    using P = MatchController::Phase;
    if (controller_->phase() == P::Searching || controller_->phase() == P::Found)
        controller_->cancelSearch();  // queue_leave goes first, on the same connection
    server_->send(msg);
}

void MenuBridge::askLobbyCreate(const QHash<QString, QString>& keys) {
    if (!server_->isLoggedIn()) return refuse(QStringLiteral("lobby_create"), tr("Sign in first, in the launcher."));
    if (controller_->inMatch()) return refuse(QStringLiteral("lobby_create"), tr("Your match is still on."));
    if (!lobby_.isEmpty()) return refuse(QStringLiteral("lobby_create"), tr("You are in a lobby: leave it first."));
    const Game* g = GameData::instance().game(gameId());
    if (!g) return refuse(QStringLiteral("lobby_create"), tr("No game is open."));
    // one mode in the game's lobbies, its battles (LAUNCHER.md 4.5); mode= and koth= are not read any more
    QString modeId;
    for (const GameMode& gm : g->onlineModes())
        if (!gm.lobbyOnly && modeId.isEmpty()) modeId = gm.id;
    if (modeId.isEmpty()) return refuse(QStringLiteral("lobby_create"), tr("No such mode for a lobby."));
    // a private lobby: the 4 digits the host picked on the pad, or 4 this launcher makes up
    static const QRegularExpression digits(QStringLiteral("^[0-9]{4}$"));
    QString password = keys.value(QStringLiteral("password"));
    if (!password.isEmpty() && !digits.match(password).hasMatch())
        return refuse(QStringLiteral("lobby_create"), tr("The password is 4 digits."));
    if (!on(keys.value(QStringLiteral("private")))) password.clear();
    else if (password.isEmpty()) password = QString::number(1000 + QRandomGenerator::global()->bounded(9000));
    pendingPassword_ = password;
    const QString roster = rosterId(keys.value(QStringLiteral("roster"), QStringLiteral("op")));
    if (roster.isEmpty()) return refuse(QStringLiteral("lobby_create"), tr("roster is op or cross."));
    if (!controller_->rosters().contains(roster)) return refuse(QStringLiteral("lobby_create"), noCross());
    QJsonObject msg{{QStringLiteral("type"), QStringLiteral("lobby_create")},
                    {QStringLiteral("name"), tr("%1's lobby").arg(server_->accountName())},
                    {QStringLiteral("game"), gameId()},
                    {QStringLiteral("mode"), modeId},
                    {QStringLiteral("password"), password},
                    {QStringLiteral("rounds"), 1},  // versus is one round (decision 21): the server's field, carried
                    {QStringLiteral("region"), cfg::region()},
                    {QStringLiteral("character"), QString()},  // picked on the game's select screen
                    {QStringLiteral("death_traps"), true},      // MK's: the server's field, carried
                    {QStringLiteral("spectators"), on(keys.value(QStringLiteral("watchers"))) ? 6 : 0},
                    {QStringLiteral("link"), server_->linkType()}};
    if (roster != QLatin1String("op")) msg.insert(QStringLiteral("roster"), roster);
    if (controller_->serverRttMs() >= 0) msg.insert(QStringLiteral("server_rtt"), controller_->serverRttMs());
    sendJoin(msg);
}

void MenuBridge::askLobbyJoin(const QHash<QString, QString>& keys) {
    if (!server_->isLoggedIn()) return refuse(QStringLiteral("lobby_join"), tr("Sign in first, in the launcher."));
    const QString code = keys.value(QStringLiteral("code")).trimmed().toUpper();
    if (code.size() != 5) return refuse(QStringLiteral("lobby_join"), tr("Lobby codes have 5 characters."));
    if (code == s(lobby_, "id")) return refuse(QStringLiteral("lobby_join"), tr("You are in lobby %1 already.").arg(code));
    if (!lobby_.isEmpty()) return refuse(QStringLiteral("lobby_join"), tr("You are in a lobby: leave it first."));
    if (controller_->inMatch()) return refuse(QStringLiteral("lobby_join"), tr("Your match is still on."));
    joinCode_ = code;
    joinState_ = QStringLiteral("joining");
    joinWhy_.clear();
    joinN_++;
    joinAt_ = QDateTime::currentMSecsSinceEpoch();
    // watch=1: to watch (round 12, LAUNCHER.md 4.5 Watching); else to play, and a full lobby is refused (why=full)
    QJsonObject msg{{QStringLiteral("type"), QStringLiteral("lobby_join")},
                    {QStringLiteral("lobby"), code},
                    {QStringLiteral("password"), keys.value(QStringLiteral("password")).left(64)},
                    {QStringLiteral("character"), QString()},
                    {QStringLiteral("spectate"), keys.value(QStringLiteral("watch")) == QLatin1String("1")},
                    // the rosters its game can play: a cross room refuses one without them (why=roster)
                    {QStringLiteral("rosters"), QJsonArray::fromStringList(controller_->rosters())},
                    {QStringLiteral("link"), server_->linkType()}};
    if (controller_->serverRttMs() >= 0) msg.insert(QStringLiteral("server_rtt"), controller_->serverRttMs());
    sendJoin(msg);
}

void MenuBridge::sendReady(bool ready, const QString& choice) {
    QJsonObject msg{{QStringLiteral("type"), QStringLiteral("lobby_ready")}, {QStringLiteral("ready"), ready},
                    {QStringLiteral("delay"), cfg::inputDelay()}, {QStringLiteral("relay"), cfg::hideIp()},
                    {QStringLiteral("hide_always"), cfg::hideIpAlways()}, {QStringLiteral("link"), server_->linkType()}};
    // the answer on the game's after-match menu (rematch: the same teams if both take it; select; room)
    if (!choice.isEmpty()) msg.insert(QStringLiteral("choice"), choice);
    if (controller_->serverRttMs() >= 0) msg.insert(QStringLiteral("server_rtt"), controller_->serverRttMs());
    server_->send(msg);
}

void MenuBridge::askLobbyAct(const QString& what, const QString& value) {
    Q_UNUSED(value)
    const QString verb = QStringLiteral("lobby_act ") + what;
    if (lobby_.isEmpty()) return refuse(verb, tr("You are not in a lobby."));
    if (what == QLatin1String("leave")) {
        closeLobbyMenu({}, false);
        controller_->stopWatching();
        server_->send({{QStringLiteral("type"), QStringLiteral("lobby_leave")}});
        return;
    }
    for (const auto& v : lobbyActions()) {
        const QJsonObject a = v.toObject();
        if (s(a, "key") != what) continue;
        if (!a.value(QStringLiteral("enabled")).toBool(true))
            return refuse(verb, controller_->inMatch() || lobbyState() == QLatin1String("match") ? tr("Not while a match is on.")
                                                                                                : tr("Not now."));
        if (what == QLatin1String("ready")) {
            QString err;
            if (!controller_->prepareGame(s(lobby_, "game"), &err)) return refuse(verb, err);
            sendReady(true);
        } else {
            sendReady(false);
        }
        return;
    }
    if (what == QLatin1String("unready")) return sendReady(false);  // (taken back as it went: never refused)
    refuse(verb, tr("That cannot be done in the lobby now."));
}

// --- after a lobby match: the after-match menu (LAUNCHER.md 4.5) ---------------------------------------

// The menu over the select of the result's `hold` (REMATCH, CHARACTER SELECT, BACK TO ROOM: `lobby=1`), again with the
// same id when the other player answered (them=)
void MenuBridge::lobbyAsk() {
    GameProcess* g = controller_->game();
    if (lobbyAskKey_.isEmpty() || !g || !g->isRunning()) return;
    const QString opp = lobbyOpponent();
    const QString them = s(member(opp), "choice");
    QString line = QStringLiteral("select=1 opponent=%1 ranked=0").arg(opp);
    if (them == QLatin1String("rematch") || them == QLatin1String("select")) line += QStringLiteral(" them=") + them;
    line += QStringLiteral(" me=%1 wins=%2-%3 need=0 match=%4 default=leave lobby=1")
                .arg(server_->accountName()).arg(lobbyWinsMine_).arg(lobbyWinsTheirs_).arg(lobbyMatches_ + 1);
    // tests: OPFG_TEST_LOBBY_CHOICE=rematch,select,leave: what the game's menu takes by itself, match after match
    const QStringList test = qEnvironmentVariable("OPFG_TEST_LOBBY_CHOICE").split(QLatin1Char(','), Qt::SkipEmptyParts);
    if (!test.isEmpty()) line += QStringLiteral(" test=") + test.value(qMin(lobbyMatches_ - 1, int(test.size()) - 1));
    if (line == lobbyAskLine_) return;
    lobbyAskLine_ = line;
    const int left = qMax(1, kLobbyChoiceSeconds - int(lobbyAskClock_.elapsed() / 1000));
    g->command(QStringLiteral("ask id=%1 secs=%2 ").arg(lobbyAskKey_).arg(left) + line);
}

// the player's answer: REMATCH and CHARACTER SELECT ready them for the next match (the menu stays, as Casual's waiting,
// until it starts); BACK TO ROOM takes them to the room, not ready
void MenuBridge::lobbyMenuChoice(const QString& choice) {
    if (lobbyAskKey_.isEmpty() || !lobbyChoice_.isEmpty()) return;
    lobbyChoice_ = choice;
    applog::write(QStringLiteral("bridge: lobby after-match menu: %1").arg(choice));
    if (choice == QLatin1String("rematch") || choice == QLatin1String("select")) {
        sendReady(true, choice);
    } else {
        sendReady(false, QStringLiteral("room"));
        closeLobbyMenu({}, true);
    }
    markDirty();
}

// the menu goes: `park` takes the game to the room (the online menu with `lobby`); not when the next match starts
void MenuBridge::closeLobbyMenu(const QString& why, bool park) {
    if (lobbyAskKey_.isEmpty()) return;
    lobbyAskKey_.clear();
    lobbyAskLine_.clear();
    lobbyChoice_.clear();
    lobbyAskTimer_.stop();
    GameProcess* g = controller_->game();
    if (park && g && g->isRunning()) g->command(QStringLiteral("park"));
    if (!why.isEmpty()) showMessage(why);
    markDirty();
}

void MenuBridge::askLeaderboard(const QString& modeId) {
    if (!server_->isOnline()) return refuse(QStringLiteral("leaderboard"), tr("Not connected to the server."));
    const Game* g = GameData::instance().game(gameId());
    const QString want = modeId.isEmpty() ? mode() : modeId;
    const GameMode* m = g ? g->mode(want) : nullptr;
    if (!m || !m->ranked) {
        // only Ranked's modes have a leaderboard (the server's rule): an empty one for this mode, and why
        board_ = {};
        boardMode_ = want;
        boardAt_ = now();
        return refuse(QStringLiteral("leaderboard"), tr("Only Ranked battles has a leaderboard."));
    }
    server_->send({{QStringLiteral("type"), QStringLiteral("leaderboard")}, {QStringLiteral("game"), gameId()},
                   {QStringLiteral("mode"), want}, {QStringLiteral("limit"), 100}, {QStringLiteral("by"), QStringLiteral("elo")}});
}

void MenuBridge::addChat(const QString& line) {
    chat_ << plain(line).left(80);
    while (chat_.size() > 8) chat_.removeFirst();
}

void MenuBridge::leftLobby() {
    closeLobbyMenu({}, false);
    lobby_ = {};
    chat_.clear();
    lobbyPassword_.clear();
    ratedMatch_.clear();
    startsAtMs_ = rateEndsMs_ = readyByMs_ = 0;
    watchingHere_ = false;
    lobbyMatches_ = lobbyWinsMine_ = lobbyWinsTheirs_ = 0;
    lobbyScoreOpp_.clear();
}

// The player's game closed (by the player, a crash): nothing online can go on without it. The controller has taken the
// match itself (a search left, a match reported as left); the set or series and the lobby are left here.
void MenuBridge::onGameEnded() {
    lastState_.clear();
    if (!controller_->series().isEmpty()) {
        applog::write(QStringLiteral("bridge: the game closed: leaving the set or series"));
        controller_->seriesReady(false);
    }
    if (!lobby_.isEmpty()) {
        applog::write(QStringLiteral("bridge: the game closed: leaving the lobby"));
        controller_->stopWatching();
        server_->send({{QStringLiteral("type"), QStringLiteral("lobby_leave")}});
    }
    using P = MatchController::Phase;
    if (controller_->phase() == P::Searching || controller_->phase() == P::Found || controller_->phase() == P::Connecting)
        controller_->cancelSearch();
    // the launcher's game picker in front: the player chooses what next there
    emit wantLauncherInFront();
}

// --- the server ------------------------------------------------------------------------------------

void MenuBridge::onServerMessage(const QJsonObject& msg) {
    const QString type = s(msg, "type");
    // a release the server offers (the launcher's own window offers it too): the game's menu says so
    const QJsonValue offered = type == QLatin1String("update") ? QJsonValue(msg)
                               : type == QLatin1String("welcome") || (type == QLatin1String("error") &&
                                                                      s(msg, "code") == QLatin1String("client_outdated"))
                                   ? msg.value(QStringLiteral("update"))
                                   : QJsonValue();
    if (!offered.isUndefined() && !offered.isNull()) {
        const QJsonObject release = Updater::usable(offered);
        if (!release.isEmpty())
            setUpdate(s(release, "version"), tr("" OPFG_PRODUCT " %1 is out: close the game to update.").arg(s(release, "version")));
    }
    if (type == QLatin1String("online")) {
        online_ = msg;
    } else if (type == QLatin1String("welcome")) {
        online_ = QJsonObject{{QStringLiteral("count"), msg.value(QStringLiteral("online"))}};
        if (!s(msg, "motd").isEmpty()) {
            notice_ = s(msg, "motd");
            noticeClock_.start();
        }
    } else if (type == QLatin1String("notice")) {
        notice_ = s(msg, "text");
        noticeClock_.start();
        showMessage(notice_, s(msg, "level") == QLatin1String("warn"));
    } else if (type == QLatin1String("profile")) {
        if (s(msg, "name") == server_->accountName()) stats_ = msg.value(QStringLiteral("stats")).toObject();
    } else if (type == QLatin1String("match_peer")) {
        if (s(msg, "match") == s(controller_->currentFound(), "match")) peerSeen_ = true;
    } else if (type == QLatin1String("peer_state")) {
        // the other player's pick (ui.json pick): written at once
    } else if (type == QLatin1String("lobbies")) {
        lobbies_ = msg.value(QStringLiteral("lobbies")).toArray();
        lobbiesAt_ = now();
    } else if (type == QLatin1String("lobby")) {
        const QJsonObject lb = msg.value(QStringLiteral("lobby")).toObject();
        if (controller_->playerGameRunning() && s(lb, "game") != gameId()) {
            // a code of another game's lobby: this game cannot play its matches
            showMessage(tr("That lobby is for another game."), true);
            server_->send({{QStringLiteral("type"), QStringLiteral("lobby_leave")}});
            return;
        }
        const bool fresh = s(lb, "id") != s(lobby_, "id");
        const QString mine = server_->accountName();
        if (fresh) {  // a lobby of its own now (created, joined)
            leftLobby();
            lobbyPassword_ = s(lb, "host") == mine ? pendingPassword_ : QString();
            pendingPassword_.clear();
            seriesOver_ = {};
            if (joinCode_ == s(lb, "id")) {
                joinState_.clear();
                joinAt_ = QDateTime::currentMSecsSinceEpoch();
            }
            addChat(s(lb, "host") == mine ? tr("Lobby %1 is open.").arg(s(lb, "id")) : tr("You joined %1.").arg(s(lb, "name")));
        } else {
            // the room's lines (lobby.lines): who came and went, who is host now
            QStringList was, now;
            for (const auto& v : lobby_.value(QStringLiteral("members")).toArray()) was << s(v.toObject(), "name");
            for (const auto& v : lb.value(QStringLiteral("members")).toArray()) now << s(v.toObject(), "name");
            for (const QString& n : std::as_const(now))
                if (!was.contains(n)) addChat(tr("%1 joined.").arg(n));
            for (const QString& n : std::as_const(was))
                if (!now.contains(n)) addChat(tr("%1 left.").arg(n));
            if (s(lb, "host") != s(lobby_, "host"))
                addChat(s(lb, "host") == mine ? tr("You are the host now.") : tr("%1 is the host now.").arg(s(lb, "host")));
        }
        const QString oppWas = lobbyOpponent();
        lobby_ = lb;
        const qint64 t = now();
        const double startsIn = lb.value(QStringLiteral("starts_in")).toDouble(-1);
        startsAtMs_ = s(lb, "state") != QLatin1String("in_match") && startsIn >= 0 ? t + qint64(startsIn * 1000.0) : 0;
        const QJsonObject r = lb.value(QStringLiteral("rating")).toObject();
        rateEndsMs_ = r.isEmpty() ? 0 : t + qint64(r.value(QStringLiteral("seconds")).toDouble() * 1000.0);
        const double readyBy = lb.value(QStringLiteral("ready_by")).toDouble(-1);
        readyByMs_ = lb.value(QStringLiteral("koth")).toBool() && readyBy >= 0 ? t + qint64(readyBy * 1000.0) : 0;
        const bool watching = me().value(QStringLiteral("spectator")).toBool();
        watchingHere_ = watching;
        // a player now: nothing more to watch (King of the Hill calls a spectator up while their game may still show
        // the match just played: it plays its end first)
        if (!watching && !lb.value(QStringLiteral("koth")).toBool()) controller_->stopWatching();
        else if (watching) rejoinGrace_.stop();
        // the after-match menu follows the room: the next match starts (it goes by itself), the other went back to the
        // room or left (back to the room here too, not ready), or what they chose changed (the menu's them=)
        if (!lobbyAskKey_.isEmpty()) {
            const QString opp = lobbyOpponent();
            const bool readyHere = me().value(QStringLiteral("ready")).toBool();
            if (s(lb, "state") == QLatin1String("in_match")) {
                closeLobbyMenu({}, false);
            } else if (opp.isEmpty() || opp != oppWas) {
                if (readyHere) sendReady(false);
                closeLobbyMenu(tr("%1 left the lobby.").arg(oppWas), true);
            } else if (s(member(opp), "choice") == QLatin1String("room")) {
                if (readyHere) sendReady(false);
                closeLobbyMenu(tr("%1 went back to the room.").arg(opp), true);
            } else {
                lobbyAsk();
            }
        }
    } else if (type == QLatin1String("lobby_left")) {
        if (!lobby_.isEmpty() && msg.contains(QStringLiteral("lobby")) && s(msg, "lobby") != s(lobby_, "id")) return;
        controller_->stopWatching();
        leftLobby();
        controller_->closeGameWhenIdle();  // the player's game stays; a lobby match under way ends for this player
    } else if (type == QLatin1String("lobby_chat")) {
        if (s(msg, "lobby") != s(lobby_, "id") && msg.contains(QStringLiteral("lobby"))) return;
        addChat(s(msg, "from").isEmpty() ? QStringLiteral("-- ") + s(msg, "text")
                                         : QStringLiteral("%1: %2").arg(s(msg, "from"), s(msg, "text")));
    } else if (type == QLatin1String("lobby_rated")) {
        const int score = msg.value(QStringLiteral("score")).toInt();
        addChat(score == 1 ? tr("-- You gave %1 1 Respect Point.").arg(s(msg, "winner"))
                           : tr("-- You gave %1 %2 Respect Points.").arg(s(msg, "winner")).arg(score));
    } else if (type == QLatin1String("leaderboard")) {
        if ((s(msg, "by") == QLatin1String("elo") || !msg.contains(QStringLiteral("by"))) && s(msg, "game") == gameId()) {
            board_ = msg.value(QStringLiteral("rows")).toArray();
            boardMode_ = s(msg, "mode");
            boardAt_ = now();
        }
    } else if (type == QLatin1String("error")) {
        const QString re = s(msg, "re"), code = s(msg, "code"), text = s(msg, "message");
        if (code == QLatin1String("no_such_series") && re == QLatin1String("series_ready")) return;  // its end says it
        if (re == QLatin1String("register") || re == QLatin1String("login")) {
            // a name refused (bad_name: a space, too short ...), a wrong password: account.error and the message
            accountError_ = text;
            showMessage(text, true);
            markDirty();
            return;
        }
        if (code == QLatin1String("not_in_lobby")) {
            if (!lobby_.isEmpty()) {
                controller_->stopWatching();
                leftLobby();
                controller_->closeGameWhenIdle();
            }
        } else if (re.startsWith(QLatin1String("lobby_")) || re.startsWith(QLatin1String("queue")) ||
                   re.startsWith(QLatin1String("series")) || re.startsWith(QLatin1String("match_")) ||
                   re == QLatin1String("leaderboard")) {
            if (re == QLatin1String("lobby_create") || re == QLatin1String("lobby_join")) pendingPassword_.clear();
            if (re == QLatin1String("lobby_join") && joinState_ == QLatin1String("joining")) {
                applog::write(QStringLiteral("bridge: lobby_join refused (%1): %2").arg(code, text));
                joinState_ = QStringLiteral("refused");
                joinAt_ = QDateTime::currentMSecsSinceEpoch();
                joinWhy_ = code == QLatin1String("bad_lobby_password") ? QStringLiteral("password")
                           : code == QLatin1String("lobby_full")      ? QStringLiteral("full")
                           : code == QLatin1String("no_such_lobby")   ? QStringLiteral("gone")
                           : code == QLatin1String("build_mismatch")  ? QStringLiteral("build")
                           : code == QLatin1String("mods_mismatch")   ? QStringLiteral("mods")
                           : code == QLatin1String("state_mismatch")  ? QStringLiteral("state")
                           : code == QLatin1String("app_mismatch")    ? QStringLiteral("update")
                           : code == QLatin1String("roster_mismatch") ? QStringLiteral("roster")
                           : code == QLatin1String("update_needed")   ? QStringLiteral("update")
                                                                      : QStringLiteral("other");
            }
            showMessage(text, true);
        }
    } else {
        return;
    }
    markDirty();
}
