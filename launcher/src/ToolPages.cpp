#include "ToolPages.h"

#include <QCheckBox>
#include <QCryptographicHash>
#include <QComboBox>
#include <QDir>
#include <QFileDialog>
#include <QFileInfo>
#include <QFormLayout>
#include <QGridLayout>
#include <QGroupBox>
#include <QHBoxLayout>
#include <QLabel>
#include <QLineEdit>
#include <QMessageBox>
#include <QProcess>
#include <QProgressBar>
#include <QPushButton>
#include <QRegularExpression>
#include <QScrollArea>
#include <QSlider>
#include <QSpinBox>
#include <QStackedWidget>
#include <QStorageInfo>
#include <QThread>

#include <windows.h>
#include <QVBoxLayout>

#include "AppPaths.h"
#include "GameData.h"
#include "Rows.h"
#include "GameProcess.h"
#include "ServerClient.h"
#include "Upnp.h"
#include "WinUtil.h"

namespace {
QString native(const QString& p) { return QDir::toNativeSeparators(p); }

QString humanBytes(qint64 b) {
    if (b >= (qint64(1) << 30)) return QStringLiteral("%1 GB").arg(double(b) / double(qint64(1) << 30), 0, 'f', 2);
    if (b >= (1 << 20)) return QStringLiteral("%1 MB").arg(double(b) / double(1 << 20), 0, 'f', 1);
    return QStringLiteral("%1 KB").arg(b / 1024);
}

QWidget* pathRow(QLineEdit* edit, QPushButton* browse) {
    auto* w = new QWidget;
    auto* h = new QHBoxLayout(w);
    h->setContentsMargins(0, 0, 0, 0);
    h->addWidget(edit, 1);
    h->addWidget(browse);
    return w;
}
}  // namespace

// --- BuildPage -------------------------------------------------------------------------------------

BuildPage::BuildPage(QWidget* parent) : Page(parent) {
    auto* root = new QVBoxLayout(this);
    root->setContentsMargins(28, 20, 28, 16);
    root->setSpacing(14);
    root->addWidget(ui::pageHeader(tr("Build game"),
                                   tr("The game is built on your PC from your own dumps: the program is recompiled "
                                      "for the PC and checked. Nothing from the game is downloaded, and your files "
                                      "are only read.")));
    auto* columns = new QHBoxLayout;
    columns->setSpacing(16);
    // the columns scroll when the window is small, so no line is cut off (a wrapped label inside a box that is too short
    // is squeezed below its text): the heading above and the progress and log below stay where they are
    auto* body = new QWidget;
    body->setObjectName(QStringLiteral("BuildBody"));
    body->setLayout(columns);
    auto* scroll = new QScrollArea;
    scroll->setWidgetResizable(true);
    scroll->setFrameShape(QFrame::NoFrame);
    scroll->setHorizontalScrollBarPolicy(Qt::ScrollBarAlwaysOff);
    scroll->setStyleSheet(QStringLiteral("QScrollArea { background: transparent; border: none; } QWidget#BuildBody { background: transparent; }"));
    scroll->viewport()->setAutoFillBackground(false);
    scroll->setWidget(body);
    root->addWidget(scroll, 1);

    QVBoxLayout* info = nullptr;
    columns->addWidget(ui::card(tr("Game"), &info), 1);
    gameTitle_ = ui::label(QString(), "Big");
    stateInfo_ = ui::label(QString());
    folderInfo_ = ui::label(QString(), "Muted");
    for (QLabel* l : {stateInfo_, folderInfo_}) {
        l->setWordWrap(true);
        l->setTextInteractionFlags(Qt::TextSelectableByMouse);
    }
    info->addWidget(gameTitle_);
    info->addWidget(stateInfo_);
    info->addWidget(folderInfo_);
    // the files a game builds without, under the game: the two it needs stand alone beside them
    moreInfo_ = ui::label(tr("DRAGON BALL'S FILES"), "Section");
    moreNote_ = ui::label(tr("An add-on. With them you get Cross Battle: in the game, press Right on CASUAL, RANKED or TRAINING. "
                             "One Piece plays the same without them."),
                          "Muted");
    moreNote_->setWordWrap(true);
    info->addSpacing(10);
    info->addWidget(moreInfo_);
    info->addWidget(moreNote_);

    QVBoxLayout* steps = nullptr;
    columns->addWidget(ui::card(tr("Your dumps"), &steps), 1);
    qsizetype slots_ = 0;
    for (const Game& g : GameData::instance().games()) slots_ = qMax(slots_, g.dumps.size());
    for (int i = 0; i < slots_; ++i) {
        bool more = false;
        for (const Game& g : GameData::instance().games()) more = more || (i < g.dumps.size() && g.dumps[i].optional);
        QVBoxLayout* card = more ? info : steps;
        auto* label = ui::label(QString(), "Muted");
        label->setWordWrap(true);
        auto* edit = new QLineEdit;
        auto* browse = new QPushButton(tr("Browse..."));
        card->addWidget(label);
        card->addWidget(pathRow(edit, browse));
        dumpLabels_ << label;
        dumpEdits_ << edit;
        dumpBrowse_ << browse;
        connect(browse, &QPushButton::clicked, this, [this, i] {
            const Game* g = GameData::instance().game(gameId_);
            if (!g || i >= g->dumps.size()) return;
            const DumpSlot& d = g->dumps[i];
            const QString f = QFileDialog::getOpenFileName(this, d.label, dumpEdits_[i]->text(),
                                                           d.filter + tr(";;All files (*)"));
            if (f.isEmpty()) return;
            dumpEdits_[i]->setText(native(f));
            cfg::set(QStringLiteral("games/%1/dump_%2").arg(gameId_, d.key), f);
        });
    }
    info->addStretch();
    build_ = new QPushButton(tr("CHECK AND BUILD"));
    build_->setObjectName(QStringLiteral("Primary"));
    steps->addWidget(build_);
    auto* note = ui::label(paths::isPackage()
                               ? tr("First your files are checked (a few seconds). Then the game is recompiled on this PC: some "
                                    "minutes, and 2.5 GB of free space while it runs. You can stop it and go on later.")
                               : tr("First the dumps are checked (a few seconds). The first build then fetches and builds "
                                    "the tools and recompiles the game: about 10 minutes and 3 GB. Later builds are quick."),
                           "Muted");
    note->setWordWrap(true);
    steps->addWidget(note);
    cancel_ = new QPushButton(tr("Cancel"));
    cancel_->setEnabled(false);
    steps->addWidget(cancel_, 0, Qt::AlignRight);
    steps->addStretch();

    progress_ = new QProgressBar;
    progress_->setRange(0, 1000);
    progress_->setValue(0);
    progress_->setFormat(QStringLiteral("%p%"));
    root->addWidget(progress_);
    log_ = new LogView;
    log_->setFixedHeight(110);  // the dumps and their sentences above get the room (they scroll when it is not enough)
    root->addWidget(log_);

    connect(build_, &QPushButton::clicked, this, &BuildPage::startBuild);
    connect(cancel_, &QPushButton::clicked, this, [this] {
        if (!proc_) return;
        cancelled_ = true;
        log_->line(tr("Stopping the build..."));
        job_.reset();  // Python and everything it started: the recompiler, the compiler
    });
}

BuildPage::~BuildPage() {
    if (proc_) {
        job_.reset();
        proc_->kill();
        proc_->waitForFinished(3000);
    }
}

void BuildPage::buildFrom(const QString& base, const QString& update) {
    if (dumpEdits_.size() >= 2) {
        dumpEdits_[0]->setText(native(base));
        dumpEdits_[1]->setText(native(update));
    }
    startBuild();
}

void BuildPage::setGame(const QString& gameId) {
    if (step_ != Step::Idle) return;  // keep the running build's game
    Page::setGame(gameId);
    const Game* g = GameData::instance().game(gameId);
    const bool hasMore = g && std::any_of(g->dumps.begin(), g->dumps.end(), [](const DumpSlot& d) { return d.optional; });
    moreInfo_->setVisible(hasMore);
    moreNote_->setVisible(hasMore);
    for (int i = 0; i < dumpEdits_.size(); ++i) {
        const bool used = g && i < g->dumps.size();
        dumpLabels_[i]->setVisible(used);
        dumpEdits_[i]->setVisible(used);
        dumpBrowse_[i]->setVisible(used);
        if (!used) continue;
        const DumpSlot& d = g->dumps[i];
        dumpLabels_[i]->setText(d.optional ? QStringLiteral("%1: %2").arg(d.label, d.hint)
                                           : QStringLiteral("%1. %2: %3").arg(i + 1).arg(d.label, d.hint));
        dumpEdits_[i]->setPlaceholderText(d.optional ? tr("not needed") : tr("path to %1").arg(d.hint));
        dumpEdits_[i]->setText(native(cfg::get(QStringLiteral("games/%1/dump_%2").arg(gameId, d.key)).toString()));
    }
    refreshInfo();
}

void BuildPage::refreshInfo() {
    const Game* g = GameData::instance().game(gameId_);
    if (!g) return;
    gameTitle_->setText(g->title);
    const bool canBuild = g->available && !g->buildGame.isEmpty() && !g->dumps.isEmpty();
    build_->setEnabled(canBuild && step_ == Step::Idle);
    folderInfo_->setText((paths::isPackage() ? tr("%1%2\nFolder: %3") : tr("%1%2\nProject folder: %3"))
                             .arg(g->edition, g->titleId.isEmpty() ? QString() : tr(", title ID %1").arg(g->titleId),
                                  // one line of it: the middle of a long path is left out, the tip has it whole
                                  folderInfo_->fontMetrics().elidedText(native(cfg::gameFolder(gameId_)), Qt::ElideMiddle, 420)));
    folderInfo_->setToolTip(native(cfg::gameFolder(gameId_)));
    if (!g->available) {
        QStringList names;
        for (const QString& n : g->needs)
            if (const Game* ng = GameData::instance().game(n)) names << ng->shortName;
        stateInfo_->setText(g->buildGame.isEmpty()
                                ? tr("Not playable yet. It will play on the build of %1: nothing of its own to build.")
                                      .arg(names.join(tr(" and ")))
                                : tr("Not playable yet: this game's build comes in a later release."));
    } else if (cfg::gameReady(gameId_)) {
        const QString id = cfg::buildId(gameId_);
        QString text = tr("Built and ready.") + (id.isEmpty() ? QString() : tr(" Build id %1.").arg(id));
        // Dragon Ball's files are an add-on of One Piece's build: say whether the cross battle has them
        if (gameId_ == QLatin1String("op"))
            text += cfg::crossReady() ? tr("\nCross battle: ready.")
                                      : tr("\nCross battle: needs Dragon Ball's files. Choose them below and press CHECK AND BUILD.");
        stateInfo_->setText(text);
    } else if (cfg::libraryStale(gameId_)) {
        stateInfo_->setText(tr("This update changed the game. Press CHECK AND BUILD once (about 4 minutes)."));
    } else if (cfg::crossPicturesMissing(gameId_)) {
        stateInfo_->setText(tr("This update adds the pictures of Dragon Ball's stages. Press CHECK AND BUILD once (about 2 minutes)."));
    } else {
        stateInfo_->setText(tr("Not built yet: choose your game and its update and press CHECK AND BUILD."));
    }
}

void BuildPage::setBusy(bool busy) {
    for (QLineEdit* e : dumpEdits_) e->setEnabled(!busy);
    for (QPushButton* b : dumpBrowse_) b->setEnabled(!busy);
    build_->setEnabled(!busy);
    cancel_->setEnabled(busy);
    emit busyChanged(busy);
}

void BuildPage::startBuild() {
    if (step_ != Step::Idle) return;
    const Game* g = GameData::instance().game(gameId_);
    if (!g || !g->available || g->buildGame.isEmpty()) {
        log_->line(tr("This game has nothing to build yet."));
        return;
    }
    for (int i = 0; i < g->dumps.size() && i < dumpEdits_.size(); ++i) {
        const QString f = QDir::fromNativeSeparators(dumpEdits_[i]->text().trimmed());
        if (!(f.isEmpty() && g->dumps[i].optional) && !QFileInfo(f).isFile()) {
            log_->line(tr("Choose your %1 first (%2).").arg(g->dumps[i].label.toLower(), g->dumps[i].hint));
            return;
        }
        cfg::set(QStringLiteral("games/%1/dump_%2").arg(gameId_, g->dumps[i].key), f);
    }
    const QString script = QDir(cfg::gameFolder(gameId_)).filePath(QStringLiteral("tools/build/build.py"));
    if (!QFileInfo::exists(script)) {
        log_->line(tr("The build tools are not here: %1 is missing. Set the project folder in OPTIONS > Game folders.")
                       .arg(native(script)));
        return;
    }
    cancelled_ = false;
    progress_->setValue(0);
    progress_->setFormat(tr("Checking the dumps"));
    setBusy(true);
    runStep(Step::Check);
}

void BuildPage::runStep(Step step) {
    const Game* g = GameData::instance().game(gameId_);
    step_ = step;
    const QString folder = cfg::gameFolder(gameId_);
    // UTF-8 and unbuffered: -I leaves Python's own variables out
    QStringList args{QStringLiteral("-I"), QStringLiteral("-B"), QStringLiteral("-u"), QStringLiteral("-X"), QStringLiteral("utf8")};
    if (step == Step::Play) {
        args << QDir(folder).filePath(QStringLiteral("tools/build/make_play.py")) << QStringLiteral("--game") << g->buildGame;
        const QString english = QDir(cfg::buildFolder(gameId_)).filePath(QStringLiteral("english"));
        if (paths::isPackage() && QFileInfo(english).isDir())  // the older files go: one that is not made any more stays otherwise
            args << QStringLiteral("--no-english") << QStringLiteral("--english") << QDir::toNativeSeparators(english);
    } else {
        args << QDir(folder).filePath(QStringLiteral("tools/build/build.py")) << QStringLiteral("--game") << g->buildGame;
        for (int i = 0; i < g->dumps.size() && i < dumpEdits_.size(); ++i)
            if (const QString f = dumpEdits_[i]->text().trimmed(); !f.isEmpty())
                args << QStringLiteral("--%1").arg(g->dumps[i].key) << QDir::toNativeSeparators(f);
        // the check looks at each file given now and makes the images again if they were made from other files
        if (step == Step::Check) args << QStringLiteral("--step") << QStringLiteral("images");
    }
    proc_ = new QProcess(this);
    proc_->setWorkingDirectory(folder);
    proc_->setProcessChannelMode(QProcess::MergedChannels);
    QProcessEnvironment env = QProcessEnvironment::systemEnvironment();
    proc_->setProcessEnvironment(env);
    proc_->setCreateProcessArgumentsModifier([](QProcess::CreateProcessArguments* a) { a->flags |= CREATE_NO_WINDOW; });
    connect(proc_, &QProcess::readyRead, this, [this] {
        outBuf_.append(proc_->readAll());
        qsizetype nl;
        while ((nl = outBuf_.indexOf('\n')) >= 0) {
            const QString line = QString::fromUtf8(outBuf_.left(nl)).trimmed();
            outBuf_.remove(0, nl + 1);
            if (!line.isEmpty()) onLine(line);
        }
    });
    connect(proc_, &QProcess::finished, this, [this](int code, QProcess::ExitStatus) { onFinished(code); });
    connect(proc_, &QProcess::errorOccurred, this, [this](QProcess::ProcessError e) {
        if (e == QProcess::FailedToStart) {
            log_->line(tr("Python could not be started (%1). Install Python 3 or set its path in the settings "
                          "(tools/python).").arg(cfg::python()));
            onFinished(-1);
        }
    });
    applog::write(QStringLiteral("build %1: %2 %3").arg(gameId_, cfg::python(), args.join(QLatin1Char(' '))));
    compiled_ = 0;
    proc_->start(cfg::python(), args);
    job_ = std::make_unique<winutil::KillOnCloseJob>();
    if (proc_->waitForStarted(5000)) job_->assign(proc_->processId());
}

void BuildPage::onLine(const QString& line) {
    if (!line.startsWith(QLatin1String("refused: "))) log_->line(line);  // that one is said at the end (explain)
    lastLine_ = line;
    // build.py says "== <step>" as each step begins: tools, images, recomp, verify
    static const QHash<QString, QPair<int, QString>> kSteps = {
        {QStringLiteral("tools"), {10, QT_TR_NOOP("Building the tools (the first time: several minutes)")}},
        {QStringLiteral("images"), {50, QT_TR_NOOP("Preparing the game images")}},
        {QStringLiteral("recomp"), {100, QT_TR_NOOP("Recompiling the game for the PC")}},
        {QStringLiteral("verify"), {900, QT_TR_NOOP("Checking the recompiled code")}},
        {QStringLiteral("english"), {920, QT_TR_NOOP("Making the English text and pictures")}},
        {QStringLiteral("tidy"), {970, QT_TR_NOOP("Deleting what only the build needed")}},
    };
    if (line.startsWith(QLatin1String("== ")) && step_ == Step::Build) {
        const auto it = kSteps.constFind(line.mid(3).trimmed());
        if (it != kSteps.constEnd()) {
            emit stepped(it.key());
            progress_->setValue(it->first);
            progress_->setFormat(tr(it->second.toUtf8().constData()) + QStringLiteral("  -  %p%"));
        }
    } else if (step_ == Step::Build && line.startsWith(QLatin1String("compiled "))) {
        static const QRegularExpression kDone(QStringLiteral("^compiled (\\d+) of (\\d+)"));  // 3dsrecomp, 20 times
        const auto m = kDone.match(line);
        const int done = m.captured(1).toInt(), total = qMax(1, m.captured(2).toInt());
        progress_->setValue(100 + 790 * done / total);
        if (done * 2 >= total && compiled_ * 2 < total) emit stepped(QStringLiteral("recomp-half"));
        compiled_ = done;
    } else if (step_ == Step::Check && line.endsWith(QLatin1String(" is the right file"))) {
        progress_->setValue(progress_->value() + 20);
    }
}

QString BuildPage::explain(const QString& error) const {
    if (error.startsWith(QLatin1String("refused: "))) return error.mid(9);  // build.py's own sentence for the player
    if (error.contains(QLatin1String("is not the title this build is for"))) {
        const bool update = error.startsWith(QLatin1String("the update"));
        return update ? tr("The update file is not One Piece's update 1.1.0 (or it is still encrypted). Choose the "
                           "decrypted update 1.1.0 package (.cia).")
                      : tr("The cart image is not One Piece: Dai Kaizoku Colosseum (Japan) (or it is still "
                           "encrypted). Choose the decrypted game (.3ds, .cci or .cia).");
    }
    if (error.contains(QLatin1String("missing dump"))) return tr("A dump file is missing: check both paths.");
    if (error.contains(QLatin1String("encrypted"))) return tr("A dump is still encrypted: decrypt it first.");
    if (error.contains(QLatin1String("no clang")))
        return tr("The build needs LLVM's clang: install LLVM or set OPFG_LLVM to its bin folder.");
    if (error.contains(QLatin1String("cargo")) || error.contains(QLatin1String("rustup")))
        return tr("The build needs Rust (stable, MSVC): install it from rustup.rs and build again.");
    if (error.contains(QLatin1String("git")) && error.contains(QLatin1String("not found")))
        return tr("The build needs Git: install it and build again.");
    if (error.contains(QLatin1String("No space")) || error.contains(QLatin1String("disk")))
        return tr("The drive is full: the build needs about 3 GB free.");
    return {};
}

void BuildPage::onFinished(int code) {
    if (!proc_) return;
    proc_->deleteLater();
    proc_ = nullptr;
    job_.reset();
    const Step was = step_;
    if (cancelled_) {
        log_->line(tr("Build cancelled."));
        progress_->setFormat(tr("Cancelled"));
    } else if (code != 0) {
        const QString hint = explain(lastLine_);
        log_->line(was == Step::Check ? tr("The dumps did not pass the check.") : tr("The build stopped."));
        if (!hint.isEmpty()) log_->line(hint);
        progress_->setFormat(was == Step::Check ? tr("Check failed") : tr("Build failed"));
        applog::write(QStringLiteral("build %1: step %2 failed (%3): %4").arg(gameId_).arg(int(was)).arg(code).arg(lastLine_));
    } else if (was == Step::Check) {
        progress_->setValue(100);
        log_->line(tr("Your files are the right ones. Building..."));
        runStep(Step::Build);
        return;
    } else if (was == Step::Build) {
        progress_->setValue(980);
        progress_->setFormat(tr("Making the game's starter"));
        runStep(Step::Play);
        return;
    } else {
        progress_->setValue(1000);
        progress_->setFormat(tr("Done"));
        log_->line(tr("The game is built. PLAY starts it."));
        applog::write(QStringLiteral("build %1: done").arg(gameId_));
    }
    step_ = Step::Idle;
    setBusy(false);
    refreshInfo();
    emit stepped(cancelled_ ? QStringLiteral("cancelled") : code ? QStringLiteral("failed") : QStringLiteral("done"));
}

// --- SettingsPage ----------------------------------------------------------------------------------

SettingsPage::SettingsPage(ServerClient* server, QWidget* parent) : Page(parent), server_(server) {
    // The settings' own controls, none of them shown: the rows stand for them (Rows.h). A first screen names the
    // groups; each opens its own panel of rows (B goes back).
    auto* outer = new QVBoxLayout(this);
    outer->setContentsMargins(40, 0, 40, 0);
    stack_ = new QStackedWidget;
    outer->addWidget(stack_);
    const auto section = [this](const QString& title) {
        auto* page = new QWidget;
        auto* v = new QVBoxLayout(page);
        v->setContentsMargins(0, 0, 0, 0);
        v->addStretch(1);
        auto* h = new QHBoxLayout;
        h->addStretch(1);
        auto* rows = new RowPanel(nullptr, 1280);
        h->addWidget(rows);
        h->addStretch(1);
        v->addLayout(h);
        v->addStretch(1);
        stack_->addWidget(page);
        titles_ << title;
        panels_ << rows;
        return rows;
    };
    RowPanel* hub = section(QString());
    RowPanel* displayRows = section(tr("Display"));
    RowPanel* soundRows = section(tr("Sound"));
    RowPanel* onlineRows = section(tr("Online"));
    RowPanel* serverRows = section(tr("Server"));
    RowPanel* folderRows = section(tr("Game folders"));
    RowPanel* toolRows = section(tr("Development"));
    const auto go = [this](int index) { return [this, index] { showSection(index); }; };
    const auto ask = [this](const char* what) { return [this, what] { emit open(QString::fromLatin1(what)); }; };
    // Display and Sound are MK3D's: Zakuro reads none of it (decision 69). The window, the screens, the volume and the
    // controls are the game's own settings, saved in its settings.toml; the sections stay for a game that reads them
    hub->note(tr("Display, sound and controls are set in the game itself: Esc, then Settings."));
    hub->action(tr("Online"), go(3), tr("Region, max ping, input delay, the game port, hiding your IP address."));
    hub->action(tr("Account"), ask("account"), tr("Sign in, create an account, or sign out."))->value = [this] {
        return server_->isLoggedIn() ? server_->accountName().toUpper() : tr("NOT SIGNED IN");
    };
    hub->action(tr("Set up games"), ask("build"), tr("Build a game from your own dumps, or build one again."));
    hub->action(tr("Game folders"), go(5), tr("Where each game is on this PC."));
    hub->action(tr("Server"), go(4), tr("The server's address and certificate; connect and disconnect."))->value = [this] {
        return serverState_->text().toUpper();
    };
    hub->action(tr("Update"), ask("update"), tr("The launcher updates itself when the server names a newer release."))->value = [this] {
        return updateText_.isEmpty() ? tr("VERSION %1").arg(QStringLiteral(OPFG_LAUNCHER_VERSION)) : updateText_;
    };
    hub->action(tr("Support"), ask("support"), tr("Where to follow Ohera Online."));
    if (!paths::isPackage()) hub->action(tr("Development"), go(6), tr("Python, the repository, the local test's ports."));
    hub->setHelp(tr("Saved to %1").arg(native(paths::configFile())));

    // server
    address_ = new QLineEdit;
    address_->setPlaceholderText(QStringLiteral("host:7777"));
    fingerprint_ = new QLineEdit;
    fingerprint_->setMaxLength(128);
    fingerprint_->setPlaceholderText(tr("the server's host gives it out"));
    autoConnect_ = new QCheckBox(tr("Connect when the launcher starts"));
    autoConnect_->setChecked(cfg::get(QStringLiteral("server/auto_connect"), true).toBool());
    auto* connectBtn = new QPushButton(tr("Connect"));
    auto* disconnectBtn = new QPushButton(tr("Disconnect"));
    auto* pinBtn = new QPushButton(tr("Pin the presented certificate"));
    serverState_ = ui::label(QString());
    presented_ = ui::label(QString());
    serverRows->text(tr("Address"), address_, tr("The server's address and port. CONNECT saves it."));
    serverRows->text(tr("Fingerprint"), fingerprint_, tr("SHA-256 of the server's certificate, as its host gives it out. CONNECT saves it."));
    serverRows->toggle(autoConnect_);
    serverRows->button(connectBtn)->primary = true;
    serverRows->button(disconnectBtn);
    serverRows->button(pinBtn, tr("Takes the fingerprint of the certificate the server presented just now."));
    serverRows->info(tr("State"), serverState_);
    serverRows->info(tr("Presented"), presented_);

    // online
    auto* region = new QComboBox;
    ui::fillRegions(region, cfg::region());
    auto* maxPing = new QComboBox;
    ui::fillMaxPing(maxPing, cfg::maxPing());
    auto* delay = new QSpinBox;
    delay->setRange(0, 4);
    delay->setValue(cfg::inputDelay());
    delay->setSuffix(tr(" frames"));
    auto* autoDelay = new QCheckBox(tr("More delay when the ping is high"));
    autoDelay->setChecked(cfg::autoDelay());
    autoDelay->setToolTip(tr("A match with a high ping gets more input delay, about its ping's frames each way but "
                             "one (4 frames at 180 ms, 6 at most), so the game rolls back less and fighters jump "
                             "less. Both games play the larger delay of the two."));
    auto* port = new QSpinBox;
    port->setRange(1024, 65535);
    port->setValue(cfg::gamePort());
    auto* strict = new QCheckBox(tr("Strict ranked matchmaking by default"));
    strict->setChecked(cfg::strict());
    auto* upnp = new QCheckBox(tr("Open the game port on the router (UPnP)"));
    upnp->setChecked(cfg::upnp());
    auto* hideIp = new QCheckBox(tr("Hide my IP address from opponents"));
    hideIp->setChecked(cfg::hideIp());
    hideIp->setToolTip(tr("Your matches go through the server, so nobody you play can see your address. They get "
                          "more ping the farther you and your opponent are from the server (in Virginia, USA): two "
                          "players in Europe get about 180 ms this way instead of about 25 ms directly. A match whose "
                          "ping that way is too high tries a direct connection instead, unless the row below is on."));
    auto* hideAlways = new QCheckBox(tr("Even when the ping through the server is high"));
    hideAlways->setChecked(cfg::hideIpAlways());
    hideAlways->setEnabled(hideIp->isChecked());
    hideAlways->setToolTip(tr("Every match goes through the server however much ping that costs: no opponent ever "
                              "sees your address."));
    // what hiding costs from here: a match goes to the server and back, at least twice the ping to it; past the
    // server's limit (welcome: direct_above_ms) it tries a direct connection unless hidden always
    hideIpCost_ = ui::label(QString());
    auto updateHideIpCost = [this, hideIp, hideAlways] {
        const int rtt = server_->rttMs();
        const int directAbove = server_->welcome().value(QStringLiteral("direct_above_ms")).toInt(0);
        hideIpCost_->setVisible(hideIp->isChecked() && rtt > 0);
        if (hideAlways->isChecked() || directAbove <= 0)
            hideIpCost_->setText(tr("With this on, every match goes through the server in Virginia: at least %1 ms of "
                                    "ping from here (your ping to it is %2 ms), even against a player next door.")
                                     .arg(2 * rtt).arg(rtt));
        else
            hideIpCost_->setText(tr("With this on, a match goes through the server in Virginia: at least %1 ms of "
                                    "ping from here (your ping to it is %2 ms). When that is over %3 ms, the match "
                                    "tries your opponent directly and plays that way if it is faster: they can then "
                                    "see your address.")
                                     .arg(2 * rtt).arg(rtt).arg(directAbove));
    };
    updateHideIpCost();
    connect(hideIp, &QCheckBox::toggled, this, updateHideIpCost);
    connect(hideIp, &QCheckBox::toggled, hideAlways, &QWidget::setEnabled);
    connect(hideAlways, &QCheckBox::toggled, this, updateHideIpCost);
    connect(server_, &ServerClient::loggedIn, this, updateHideIpCost);
    auto* matchSound = new QCheckBox(tr("Play a sound when a match is found"));
    matchSound->setChecked(cfg::matchSound());
    matchSound->setToolTip(tr("A short chime with MATCH FOUND, heard over the game you wait in."));
    routerState_ = ui::label(tr("Router: not asked"));
    onlineRows->choice(tr("Region"), region, tr("Where you play from."));
    onlineRows->choice(tr("Max ping"), maxPing, tr("The highest ping a match may have."));
    onlineRows->number(tr("Input delay"), delay, tr("Ranked uses at least 1 frame. Rollback covers the rest of a match's ping."));
    onlineRows->toggle(autoDelay);
    onlineRows->number(tr("Game UDP port"), port, tr("The port your game plays its matches on."));
    onlineRows->toggle(strict);
    onlineRows->toggle(matchSound);
    onlineRows->toggle(upnp, QString(), tr("The launcher asks your router to let matches in on the game port."));
    onlineRows->info(tr("Router"), routerState_);
    onlineRows->toggle(hideIp);
    onlineRows->toggle(hideAlways);
    onlineRows->note(hideIpCost_);
    onlineRows->note(tr("Players who cannot reach each other directly, or who hide their IP address, play through the "
                        "server: more ping the farther both are from it."));

    // display
    auto* mode = new QComboBox;
    mode->addItem(tr("Windowed"), QStringLiteral("windowed"));
    mode->addItem(tr("Borderless"), QStringLiteral("borderless"));
    mode->addItem(tr("Fullscreen"), QStringLiteral("fullscreen"));
    mode->setCurrentIndex(qMax(0, mode->findData(cfg::displayMode())));
    // the main monitor's own resolution first, the default ("desktop": it follows the monitor), then every other size
    // its modes offer, largest first; a size typed in with an older launcher stays on the list
    auto* res = new QComboBox;
    const QSize desk = winutil::desktopSize();
    const QString deskText = QStringLiteral("%1x%2").arg(desk.width()).arg(desk.height());
    res->addItem(desk.isValid() ? tr("%1 (your monitor)").arg(deskText) : tr("Your monitor's"), QStringLiteral("desktop"));
    for (const QSize& size : winutil::displaySizes()) {
        const QString text = QStringLiteral("%1x%2").arg(size.width()).arg(size.height());
        if (size != desk) res->addItem(text, text);
    }
    const QString savedRes = cfg::resolution();
    int resAt = savedRes == deskText ? 0 : res->findData(savedRes);
    if (resAt < 0) {
        res->addItem(savedRes, savedRes);
        resAt = res->count() - 1;
    }
    res->setCurrentIndex(resAt);
    auto* vsync = new QComboBox;
    vsync->addItem(tr("On"), QStringLiteral("on"));
    vsync->addItem(tr("On, G-SYNC or FreeSync monitor"), QStringLiteral("adaptive"));
    vsync->addItem(tr("Off"), QStringLiteral("off"));
    vsync->setCurrentIndex(!cfg::vsync() ? 2 : cfg::adaptiveSync() ? 1 : 0);
    vsync->setToolTip(tr("On: every frame waits for your monitor, so the picture never tears. On, G-SYNC or FreeSync "
                         "monitor: the monitor follows the game's 60 frames a second instead (turn G-SYNC or FreeSync "
                         "on in your graphics driver). Off: each frame is shown at once and may tear."));
    auto* stretch = new QCheckBox(tr("Stretch the picture to fill the screen"));
    stretch->setChecked(cfg::stretch4x3());
    stretch->setToolTip(tr("On, all three games fill your whole screen, whatever its shape. Off, each keeps its own "
                           "shape (Deadly Alliance 4:3, the others 16:9) with black bars where it does not fill. "
                           "Online, Deception and Armageddon are always 16:9, so both players' games are drawn alike."));
    auto* brightness = new QSpinBox;
    brightness->setRange(70, 160);
    brightness->setSingleStep(5);
    brightness->setSuffix(QStringLiteral(" %"));
    brightness->setValue(cfg::brightness());
    brightness->setToolTip(tr("Lifts (or lowers) the games' mid-tones; blacks and whites stay as they are. 100 % is "
                              "the picture as the game draws it."));
    auto* frameData = new QCheckBox(tr("Frame data in practice"));
    frameData->setChecked(cfg::frameData());
    frameData->setToolTip(tr("In practice, shows how many frames player 1's last attack takes to hit, and how far ahead "
                             "or behind player 1 is after it hits or is blocked. In the game, pause with START and press "
                             "BACK for PRACTICE OPTIONS."));
    displayRows->choice(tr("Window"), mode, tr("How a game's window opens."));
    displayRows->choice(tr("Resolution"), res, tr("The games' picture size. Windowed at your monitor's resolution, the window is as large as fits."));
    displayRows->choice(tr("V-sync"), vsync);
    displayRows->number(tr("Brightness"), brightness);
    displayRows->toggle(stretch);
    displayRows->toggle(frameData);
    displayRows->note(tr("A game that is running takes these too, its window the next time you switch to it."));

    // sound: each level a percent of the games' own, as the games play them at 100 %
    const struct {
        const char* key;
        const char* label;
        const char* tip;
    } levels[] = {
        {"master", QT_TR_NOOP("Master"), QT_TR_NOOP("Everything the games play, movies too. Above 100 % is louder "
                                                    "than the games themselves.")},
        {"music", QT_TR_NOOP("Music"), QT_TR_NOOP("The menus' and the arenas' music, the jukebox's songs too.")},
        {"effects", QT_TR_NOOP("Sound effects"), QT_TR_NOOP("Hits, blocks, specials, the menus' sounds.")},
        {"voices", QT_TR_NOOP("Fighter voices"), QT_TR_NOOP("The fighters' shouts and lines.")},
        {"announcer", QT_TR_NOOP("Announcer"), QT_TR_NOOP("\"Round one, fight!\", the fighters' names, the "
                                                          "finishes.")},
        {"environment", QT_TR_NOOP("Environment"), QT_TR_NOOP("The arenas' own sounds: wind, crowds, machines.")},
    };
    for (const auto& lv : levels) {
        const QString key = QString::fromLatin1(lv.key);
        auto* slider = new QSlider(Qt::Horizontal);
        slider->setRange(0, 150);
        slider->setSingleStep(5);
        slider->setPageStep(10);
        slider->setValue(cfg::volume(key));
        soundRows->slider(tr(lv.label), slider, tr(lv.tip));
        connect(slider, &QSlider::valueChanged, this, [key](int v) {
            cfg::set(QStringLiteral("display/volume_") + key, v);  // a running game follows it (the display file)
        });
    }
    soundRows->note(tr("100 % is each game as it sounds on its own. A running game follows at once; a sound already "
                       "playing keeps its level until it starts again."));

    // games
    for (const Game& g : GameData::instance().games()) {
        const QString id = g.id;
        auto* folder = new QLineEdit(native(cfg::gameFolder(id)));
        folder->setMaxLength(260);
        auto* folderBrowse = new QPushButton(tr("Choose the folder..."));
        auto* exe = new QLineEdit(native(cfg::gameExe(id)));
        exe->setMaxLength(260);
        auto* exeBrowse = new QPushButton(tr("Choose the executable..."));
        folderRows->header(g.title);
        folderRows->text(tr("Folder"), folder);
        folderRows->button(folderBrowse);
        folderRows->text(tr("Executable"), exe);
        folderRows->button(exeBrowse);
        connect(folder, &QLineEdit::editingFinished, this, [id, folder] {
            cfg::set(QStringLiteral("games/%1/folder").arg(id), QDir::fromNativeSeparators(folder->text().trimmed()));
        });
        connect(exe, &QLineEdit::editingFinished, this, [id, exe] {
            cfg::set(QStringLiteral("games/%1/exe").arg(id), QDir::fromNativeSeparators(exe->text().trimmed()));
        });
        connect(folderBrowse, &QPushButton::clicked, this, [this, id, folder] {
            const QString d = QFileDialog::getExistingDirectory(this, tr("Game folder"), folder->text());
            if (d.isEmpty()) return;
            folder->setText(native(d));
            cfg::set(QStringLiteral("games/%1/folder").arg(id), d);
        });
        connect(exeBrowse, &QPushButton::clicked, this, [this, id, exe] {
            const QString f = QFileDialog::getOpenFileName(this, tr("Game executable"), exe->text(),
                                                           tr("Programs (*.exe *.py);;All files (*)"));
            if (f.isEmpty()) return;
            exe->setText(native(f));
            cfg::set(QStringLiteral("games/%1/exe").arg(id), f);
        });
    }

    // tools and development
    auto* python = new QLineEdit(cfg::python());
    python->setMaxLength(260);
    auto* repo = new QLineEdit(native(cfg::repoRoot()));
    repo->setMaxLength(260);
    auto* lp1 = new QSpinBox;
    lp1->setRange(1024, 65535);
    lp1->setValue(cfg::localTestPort(1));
    auto* lp2 = new QSpinBox;
    lp2->setRange(1024, 65535);
    lp2->setValue(cfg::localTestPort(2));
    toolRows->text(tr("Python"), python);
    toolRows->text(tr("Repository"), repo);
    toolRows->number(tr("Local test port 1"), lp1);
    toolRows->number(tr("Local test port 2"), lp2);

    connect(region, &QComboBox::currentIndexChanged, this, [region] { cfg::set(QStringLiteral("online/region"), region->currentData()); });
    connect(maxPing, &QComboBox::currentIndexChanged, this, [maxPing] { cfg::set(QStringLiteral("online/max_ping"), maxPing->currentData()); });
    connect(delay, &QSpinBox::valueChanged, this, [](int v) { cfg::set(QStringLiteral("online/delay"), v); });
    connect(autoDelay, &QCheckBox::toggled, this, [](bool on) { cfg::set(QStringLiteral("online/auto_delay"), on); });
    connect(port, &QSpinBox::valueChanged, this, [this](int v) {
        cfg::set(QStringLiteral("online/game_port"), v);
        if (upnp_ && cfg::upnp()) upnp_->map(static_cast<quint16>(v));
    });
    connect(upnp, &QCheckBox::toggled, this, [this](bool on) {
        cfg::set(QStringLiteral("online/upnp"), on);
        if (on && upnp_) upnp_->map(static_cast<quint16>(cfg::gamePort()));
    });
    connect(strict, &QCheckBox::toggled, this, [](bool on) { cfg::set(QStringLiteral("online/strict"), on); });
    connect(matchSound, &QCheckBox::toggled, this, [](bool on) { cfg::set(QStringLiteral("online/match_sound"), on); });
    connect(hideIp, &QCheckBox::toggled, this, [](bool on) { cfg::set(QStringLiteral("online/hide_ip"), on); });
    connect(hideAlways, &QCheckBox::toggled, this,
            [](bool on) { cfg::set(QStringLiteral("online/hide_ip_always"), on); });
    connect(mode, &QComboBox::currentIndexChanged, this, [mode] { cfg::set(QStringLiteral("display/mode"), mode->currentData()); });
    connect(res, &QComboBox::currentIndexChanged, this, [res] {
        cfg::set(QStringLiteral("display/resolution"), res->currentData());
    });
    connect(vsync, &QComboBox::currentIndexChanged, this, [vsync] {
        const QString v = vsync->currentData().toString();
        cfg::set(QStringLiteral("display/adaptive_sync"), v == QLatin1String("adaptive"));
        cfg::set(QStringLiteral("display/vsync"), v != QLatin1String("off"));
    });
    connect(stretch, &QCheckBox::toggled, this, [](bool on) { cfg::set(QStringLiteral("display/stretch_4x3"), on); });
    connect(brightness, &QSpinBox::valueChanged, this, [](int v) { cfg::set(QStringLiteral("display/brightness"), v); });
    connect(frameData, &QCheckBox::toggled, this, [](bool on) { cfg::set(QStringLiteral("display/frame_data"), on); });
    connect(python, &QLineEdit::editingFinished, this, [python] { cfg::set(QStringLiteral("tools/python"), python->text().trimmed()); });
    connect(repo, &QLineEdit::editingFinished, this, [repo] {
        cfg::set(QStringLiteral("tools/repo_root"), QDir::fromNativeSeparators(repo->text().trimmed()));
    });
    connect(lp1, &QSpinBox::valueChanged, this, [](int v) { cfg::set(QStringLiteral("dev/local_port1"), v); });
    connect(lp2, &QSpinBox::valueChanged, this, [](int v) { cfg::set(QStringLiteral("dev/local_port2"), v); });
    connect(autoConnect_, &QCheckBox::toggled, this, [](bool on) { cfg::set(QStringLiteral("server/auto_connect"), on); });
    connect(connectBtn, &QPushButton::clicked, this, [this] {
        cfg::set(QStringLiteral("server/address"), address_->text().trimmed());
        cfg::set(QStringLiteral("server/fingerprint"), ServerClient::normalizeFingerprint(fingerprint_->text()));
        emit reconnectRequested();
    });
    connect(disconnectBtn, &QPushButton::clicked, server_, &ServerClient::disconnectFromServer);
    connect(pinBtn, &QPushButton::clicked, this, [this] {
        if (server_->peerFingerprint().isEmpty()) return;
        fingerprint_->setText(ServerClient::prettyFingerprint(server_->peerFingerprint()));
    });
    connect(server_, &ServerClient::stateChanged, this, [this] { reloadServer(); });
    reloadServer();
}

void SettingsPage::setGame(const QString& gameId) { Page::setGame(gameId); }

QString SettingsPage::screenTitle() const { return titles_.value(stack_->currentIndex()); }

void SettingsPage::showSection(int index) {
    if (index < 0 || index >= stack_->count()) return;
    if (index != 0) cameFrom_ = window() ? window()->focusWidget() : nullptr;
    stack_->setCurrentIndex(index);
    emit screenChanged();
    if (index == 0 && cameFrom_ && cameFrom_->isVisible()) cameFrom_->setFocus(Qt::OtherFocusReason);
    else panels_[index]->focusFirst();
}

bool SettingsPage::back() {
    if (stack_->currentIndex() == 0) return false;
    showSection(0);
    return true;
}

void SettingsPage::focusFirst() { panels_[stack_->currentIndex()]->focusFirst(); }

void SettingsPage::setUpdateText(const QString& text) { updateText_ = text; }


void SettingsPage::setUpnp(UpnpMapper* upnp) {
    upnp_ = upnp;
    const auto show = [this](const QString& text) {
        routerState_->setText(text.isEmpty() ? tr("not asked (UPnP is off)") : text);
    };
    connect(upnp_, &UpnpMapper::statusChanged, this, show);
    show(upnp_->status());
}

void SettingsPage::reloadServer() {
    if (!address_->hasFocus()) address_->setText(cfg::serverAddress());
    if (!fingerprint_->hasFocus()) fingerprint_->setText(ServerClient::prettyFingerprint(cfg::fingerprint()));
    static const char* names[] = {"offline", "connecting", "connected", "signed in"};
    serverState_->setText(QString::fromLatin1(names[static_cast<int>(server_->state())]));
    presented_->setText(server_->peerFingerprint().isEmpty() ? tr("(none yet)")
                                                             : ServerClient::prettyFingerprint(server_->peerFingerprint()));
}
