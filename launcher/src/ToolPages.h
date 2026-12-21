#pragma once
// "Build game" (disc image -> assets folder -> first launch) and Settings.

#include <QPointer>
#include <QStringList>
#include <QTimer>

#include <algorithm>
#include <atomic>
#include <functional>
#include <memory>

#include "Widgets.h"
#include "WinUtil.h"

class QCheckBox;
class QComboBox;
class QLabel;
class QLineEdit;
class QProcess;
class QProgressBar;
class QPushButton;
class QSpinBox;
class QStackedWidget;
class RowPanel;
class QThread;
class GameProcess;
class ServerClient;
class UpnpMapper;

// Build game: the player's own dumps (One Piece: the cart image and the update 1.1.0 package) through the project's
// build (tools/build/build.py, then tools/build/make_play.py). build.py tells the dumps apart by what is inside them
// (title id and the SHA-1 of the program, docs/TARGETS.md), so the files may have any names.
class BuildPage : public Page {
    Q_OBJECT
public:
    explicit BuildPage(QWidget* parent = nullptr);
    ~BuildPage() override;
    void setGame(const QString& gameId) override;
    // fill in the dumps and start, as if BUILD was pressed (--build-base/--build-update for tests)
    void buildFrom(const QString& base, const QString& update);
    bool busy() const { return step_ != Step::Idle; }

signals:
    void busyChanged(bool busy);
    void stepped(const QString& step);  // build.py's steps, "recomp-half", and the end: done, failed, cancelled

private:
    enum class Step { Idle, Check, Build, Play };
    std::unique_ptr<winutil::KillOnCloseJob> job_;  // the running build: closed, everything in it ends
    QLabel* moreNote_ = nullptr;                    // the sentence under it
    QLabel* moreInfo_ = nullptr;                    // over the files a game builds without
    int compiled_ = 0;                              // C files compiled so far
    void refreshInfo();
    void startBuild();
    void runStep(Step step);
    void onLine(const QString& line);
    void onFinished(int code);
    void setBusy(bool busy);
    QString explain(const QString& error) const;  // build.py's last words, as something the player can act on

    QLabel* gameTitle_;
    QLabel* stateInfo_;
    QLabel* folderInfo_;
    QList<QLabel*> dumpLabels_;
    QList<QLineEdit*> dumpEdits_;
    QList<QPushButton*> dumpBrowse_;
    QPushButton* build_;
    QPushButton* cancel_;
    QProgressBar* progress_;
    LogView* log_;
    QProcess* proc_ = nullptr;
    QByteArray outBuf_;
    QString lastLine_;
    Step step_ = Step::Idle;
    bool cancelled_ = false;
};

class SettingsPage : public Page {
    Q_OBJECT
public:
    explicit SettingsPage(ServerClient* server, QWidget* parent = nullptr);
    void setGame(const QString& gameId) override;
    void setUpnp(UpnpMapper* upnp);  // the router's state on the page; the game port's changes go to it
    QString screenTitle() const override;  // inside a group of settings: its name
    bool back() override;                  // ... and B goes back to the groups
    void focusFirst() override;
    void showSection(int index);           // 0 the groups, then Display, Sound, Online, Server, Game folders, Development
    void setUpdateText(const QString& text);  // the Update row's value: "UPDATE TO 2.0.0" ("": this version)

signals:
    void reconnectRequested();
    void open(const QString& what);  // a row that leads elsewhere: "controls", "build", "support", "update", "account"

private:
    void reloadServer();
    ServerClient* server_;
    QLineEdit* address_;
    QLineEdit* fingerprint_;
    QCheckBox* autoConnect_;
    QLabel* serverState_;
    QLabel* presented_;
    QLabel* routerState_;
    QLabel* hideIpCost_;  // the ping hiding the IP address costs from here (shown while it is on)
    UpnpMapper* upnp_ = nullptr;
    QStackedWidget* stack_ = nullptr;
    QList<RowPanel*> panels_;
    QStringList titles_;
    QString updateText_;
    QPointer<QWidget> cameFrom_;  // the row that opened a group: B puts the focus back on it
};
