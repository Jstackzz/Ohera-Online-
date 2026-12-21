#pragma once
// Games, modes and rosters from the bundled launcher/data/<game>.json files.

#include <QByteArray>
#include <QHash>
#include <QList>
#include <QPair>
#include <QString>
#include <QStringList>

struct Character {
    QString id;
    QString name;
    bool secret = false;
};

struct GameMode {
    QString id;
    QString name;
    QString description;
    QString roster;
    QString characterSelect;  // "launcher" or "in_game"
    bool inGameTeam = false;  // what the game's select screen builds is a team (Chess battles), not a fighter
    bool online = false;
    bool ranked = false;
    QList<int> rounds;
    int defaultRounds = 3;
    bool deathTraps = false;  // its fights' arenas have death traps (Deception, Armageddon), a match may turn off
    bool lobbyOnly = false;   // played in a lobby a friend joins by its code, never searched for (Online Training)
    bool picksInGame() const { return characterSelect == QLatin1String("in_game"); }
};

// one file the Build game page asks for (build.py --<key> <file>)
struct DumpSlot {
    QString key;     // "base", "update"
    QString label;   // "Cart image"
    QString hint;    // what file it is
    QString filter;  // the file dialog's filter
    bool optional = false;  // the game builds without it
};

struct Game {
    QString id;          // op, dbz, cross (the server's game ids)
    QString title;
    QString shortName;
    QString edition;
    QString year;
    QString blurb;       // one line about it on the home
    QString titleId;
    bool listed = false;     // the home shows it as a game (only One Piece: Dragon Ball's files are an add-on of its build)
    bool available = false;  // playable in this release (a cross battle is played from One Piece's own menu)
    bool onlineMenu = false; // its game has its own online menu (LAUNCHER.md 4.5): the launcher's online pages are hidden
    QString buildGame;   // toolsuilduild.py --game (op-jp); empty: nothing of its own to build
    QStringList needs;   // the games whose builds it plays on (cross: both)
    QString playCommand; // what Play starts, relative to the repository (dist/Play One Piece.cmd)
    QList<DumpSlot> dumps;
    QString notes;
    QList<GameMode> modes;
    QHash<QString, QList<Character>> rosters;

    const GameMode* mode(const QString& modeId) const;
    QList<GameMode> onlineModes() const;
    QList<Character> roster(const QString& modeId) const;
    QString characterName(const QString& characterId) const;
};

class GameData {
public:
    static GameData& instance();
    bool load(QString* error);
    const QList<Game>& games() const { return games_; }
    const Game* game(const QString& id) const;

    static const QList<QPair<QString, QString>>& regions();  // id, display name
    static QString regionName(const QString& id);

private:
    QList<Game> games_;
};
