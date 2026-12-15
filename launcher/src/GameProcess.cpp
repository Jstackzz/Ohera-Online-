#include "GameProcess.h"

#include <QCoreApplication>
#include <QDateTime>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QProcessEnvironment>
#include <QRegularExpression>

#include <windows.h>

#include "AppPaths.h"
#include "GameData.h"
#include "WinUtil.h"

GameProcess::GameProcess(const QString& gameId, int instance, QObject* parent)
    : QObject(parent), gameId_(gameId), instance_(instance) {
    poll_.setInterval(100);
    connect(&poll_, &QTimer::timeout, this, &GameProcess::poll);
}

GameProcess::~GameProcess() {
    if (handle_) CloseHandle(handle_);
    handle_ = nullptr;
    if (proc_ && isRunning()) {
        proc_->kill();
        proc_->waitForFinished(2000);
    }
}

bool GameProcess::isRunning() const {
    if (handle_) return WaitForSingleObject(handle_, 0) == WAIT_TIMEOUT;
    return proc_ && proc_->state() != QProcess::NotRunning;
}

qint64 GameProcess::pid() const {
    if (handle_) return isRunning() ? attachedPid_ : 0;
    return isRunning() ? proc_->processId() : 0;
}

bool GameProcess::attach(const QString& sessionDir, qint64 pid, QString* error) {
    handle_ = OpenProcess(SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION, FALSE, DWORD(pid));
    if (!handle_ || WaitForSingleObject(handle_, 0) != WAIT_TIMEOUT) {
        if (handle_) CloseHandle(handle_);
        handle_ = nullptr;
        if (error) *error = tr("No game runs with process id %1.").arg(pid);
        return false;
    }
    attachedPid_ = pid;
    sessionDir_ = QDir(sessionDir).absolutePath();
    QDir().mkpath(sessionDir_);
    cmdPath_ = QDir(sessionDir_).filePath(QStringLiteral("cmd.txt"));
    statusPath_ = QDir(sessionDir_).filePath(QStringLiteral("status.txt"));
    QFile::remove(cmdPath_);
    netMode_ = true;
    applog::write(QStringLiteral("game %1/%2: attached to pid %3, session %4")
                      .arg(gameId_).arg(instance_).arg(pid).arg(QDir::toNativeSeparators(sessionDir_)));
    status_ = QStringLiteral("starting");
    emit statusChanged(status_);
    poll_.start();
    return true;
}

QString GameProcess::state() const { return status_.section(QLatin1Char(' '), 0, 0); }

QHash<QString, QString> GameProcess::parseKeys(const QString& line) {
    QHash<QString, QString> out;
    const QStringList tokens = line.split(QLatin1Char(' '), Qt::SkipEmptyParts);
    for (int i = 1; i < tokens.size(); ++i) {
        const int eq = tokens[i].indexOf(QLatin1Char('='));
        if (eq > 0) out.insert(tokens[i].left(eq), tokens[i].mid(eq + 1));
    }
    return out;
}

QString GameProcess::smartAppControlHelp(bool blocked) {
    return (blocked ? tr("Windows' Smart App Control blocked the game.")
                    : tr("Windows' Smart App Control is on, and it will block the games.")) +
           QLatin1Char(' ') +
           tr("It only runs programs signed by a publisher it knows, and these games can never be: every PC builds "
              "its own copy of the game's code from its own disc. To play, switch it off in Windows Security > App & "
              "browser control > Smart App Control settings. (On some versions of Windows 11 it can only be "
              "switched back on by resetting Windows.)");
}

QString GameProcess::antivirusHelp(const QString& file) {
    return tr("Windows Security (or another antivirus) may have blocked or removed %1. That is a false alarm: a new "
              "release's files, and the game code each PC builds for itself, are new to it. Open Windows Security > "
              "Virus & threat protection > Protection history, pick the entry for %1 and choose Actions > Restore (or "
              "Allow on device), then try again.")
        .arg(file);
}

bool GameProcess::codeStale(const QString& exe) {
    const QFileInfo fi(exe);
    if (fi.suffix().compare(QLatin1String("exe"), Qt::CaseInsensitive) != 0 || !fi.exists()) return false;
    const QDir dir(fi.absolutePath());
    const QFileInfo dll(dir.filePath(fi.completeBaseName() + QStringLiteral(".dll")));
    if (!dll.exists()) return false;  // never built: its first start builds it
    QFile stamp(dir.filePath(QStringLiteral("compiler/work/%1/built.txt").arg(fi.completeBaseName())));
    // a DLL with no stamp (build.bat's) is current when newer than the executable
    if (!stamp.open(QIODevice::ReadOnly)) return dll.lastModified() <= fi.lastModified();
    // "<the executable's size> <its last write time, a FILETIME> <the xbe's SHA-1>" (StampFor)
    const QList<QByteArray> fields = stamp.readLine().trimmed().split(' ');
    WIN32_FILE_ATTRIBUTE_DATA a{};
    const std::wstring path = QDir::toNativeSeparators(fi.absoluteFilePath()).toStdWString();
    if (fields.size() < 2 || !GetFileAttributesExW(path.c_str(), GetFileExInfoStandard, &a)) return true;
    const quint64 size = (quint64(a.nFileSizeHigh) << 32) | a.nFileSizeLow;
    const quint64 time = (quint64(a.ftLastWriteTime.dwHighDateTime) << 32) | a.ftLastWriteTime.dwLowDateTime;
    return fields[0] != QByteArray::number(size) || fields[1] != QByteArray::number(time);
}

QString GameProcess::xbeFile(const QString&) { return {}; }  // an Xbox notion; nothing in a 3DS build

bool GameProcess::start(const QString& exe, QString* error, bool netMode) {
    if (isRunning()) return true;
    const QFileInfo fi(exe);
    if (exe.isEmpty() || !fi.exists()) {
        if (error && !exe.isEmpty() && !paths::packagedGameFolder(gameId_).isEmpty())  // a package has it: taken
            *error = tr("%1 is missing.").arg(fi.fileName()) + QLatin1Char(' ') + antivirusHelp(fi.fileName());
        else if (error)
            *error = tr("Game executable not found: %1. Build the game first or set its path in Settings.")
                         .arg(QDir::toNativeSeparators(exe));
        return false;
    }
    // the newest sessions are kept (an online match's netplay log is about a megabyte)
    constexpr int kKeepSessions = 30;
    const QFileInfoList old = QDir(paths::sessionsDir()).entryInfoList(QDir::Dirs | QDir::NoDotAndDotDot, QDir::Time);
    for (int i = kKeepSessions; i < old.size(); i++) QDir(old[i].absoluteFilePath()).removeRecursively();
    const QString stamp = QDateTime::currentDateTime().toString(QStringLiteral("yyyyMMdd-hhmmss"));
    // a folder of its own: two games started within the same second (a match's game and practice after a set) shared
    // one, its log and the files the launcher and the game talk through
    const QString name = QStringLiteral("%1-%2-%3").arg(gameId_, stamp).arg(instance_);
    sessionDir_ = QDir(paths::sessionsDir()).filePath(name);
    for (int n = 2; QFileInfo::exists(sessionDir_); n++)
        sessionDir_ = QDir(paths::sessionsDir()).filePath(QStringLiteral("%1-%2").arg(name).arg(n));
    QDir().mkpath(sessionDir_);
    cmdPath_ = QDir(sessionDir_).filePath(QStringLiteral("cmd.txt"));
    statusPath_ = QDir(sessionDir_).filePath(QStringLiteral("status.txt"));
    QFile::remove(cmdPath_);
    QFile::remove(statusPath_);

    netMode_ = netMode;
    QProcessEnvironment env = QProcessEnvironment::systemEnvironment();
    if (netMode) {
        env.insert(QStringLiteral("OPFG_NET"), QStringLiteral("1"));
        env.insert(QStringLiteral("OPFG_CMD"), QDir::toNativeSeparators(cmdPath_));
        env.insert(QStringLiteral("OPFG_STATUS"), QDir::toNativeSeparators(statusPath_));
        // every online match's frames (both players' inputs, the state checks) beside the session's other files: what
        // to look at when a match went wrong; a test that names its own log keeps it
        // (Dragon Ball, and a cross battle play inside the One Piece program, which reads OP_NET_LOG: RUNTIME.md 20.2;
        // the watchers' feed is read from this file too)
        const QString logPath = QDir::toNativeSeparators(QDir(sessionDir_).filePath(QStringLiteral("net-{match}.log")));
        for (const QString& netLog : {gameId_.toUpper() + QStringLiteral("_NET_LOG"), QStringLiteral("OP_NET_LOG")})
            if (!env.contains(netLog)) env.insert(netLog, logPath);
    }
    env.insert(QStringLiteral("OPFG_GAME"), gameId_);
    env.insert(QStringLiteral("OPFG_SESSION_DIR"), QDir::toNativeSeparators(sessionDir_));
    env.insert(QStringLiteral("OPFG_INSTANCE"), QString::number(instance_));
    env.insert(QStringLiteral("OPFG_LOG"), QDir::toNativeSeparators(QDir(sessionDir_).filePath(QStringLiteral("game.log"))));
    env.insert(QStringLiteral("OPFG_DISPLAY"), cfg::displayMode());
    env.insert(QStringLiteral("OPFG_RESOLUTION"), cfg::resolution());
    env.insert(QStringLiteral("OPFG_VSYNC"), cfg::vsync() ? QStringLiteral("1") : QStringLiteral("0"));
    env.insert(QStringLiteral("OPFG_ADAPTIVE_SYNC"), cfg::adaptiveSync() ? QStringLiteral("1") : QStringLiteral("0"));
    env.insert(QStringLiteral("OPFG_STRETCH_4X3"), cfg::stretch4x3() ? QStringLiteral("1") : QStringLiteral("0"));
    env.insert(QStringLiteral("OPFG_BRIGHTNESS"), QString::number(cfg::brightness()));
    env.insert(QStringLiteral("OPFG_FRAMEDATA"), cfg::frameData() ? QStringLiteral("1") : QStringLiteral("0"));
    for (const QString& level : cfg::volumeNames())  // the sound levels (Settings, SOUND)
        env.insert(QStringLiteral("OPFG_VOLUME_") + level.toUpper(), QString::number(cfg::volume(level)));
    // the same settings again whenever the player changes them, for the game that runs on (it keeps watching the file)
    cfg::writeDisplayFile();
    env.insert(QStringLiteral("OPFG_DISPLAY_FILE"), QDir::toNativeSeparators(paths::displayFile()));
    env.insert(QStringLiteral("OPFG_CONTROLS"), QDir::toNativeSeparators(paths::controlsFile()));  // read again when it changes
    for (auto it = extraEnv_.cbegin(); it != extraEnv_.cend(); ++it) env.insert(it.key(), it.value());

    proc_ = new QProcess(this);
    proc_->setProcessEnvironment(env);
    proc_->setWorkingDirectory(fi.absolutePath());
    proc_->setProcessChannelMode(QProcess::MergedChannels);
    QString program = fi.absoluteFilePath();
    QStringList args = extraArgs_;
    // one started for online play that has to build its code first (an update) goes on once built, asking nothing
    if (netMode) args << QStringLiteral("--autostart");
    if (fi.suffix().compare(QLatin1String("py"), Qt::CaseInsensitive) == 0) {
        program = cfg::python();
        args = {QStringLiteral("-u"), fi.absoluteFilePath()};
        proc_->setCreateProcessArgumentsModifier([](QProcess::CreateProcessArguments* a) {
            a->flags |= CREATE_NO_WINDOW;  // the development stand-in has no window of its own
        });
    } else if (fi.suffix().compare(QLatin1String("cmd"), Qt::CaseInsensitive) == 0 ||
               fi.suffix().compare(QLatin1String("bat"), Qt::CaseInsensitive) == 0) {
        // the play build's starter (tools\build\make_play.py: dist\Play One Piece.cmd) runs through cmd
        program = QStringLiteral("cmd.exe");
        args = QStringList{QStringLiteral("/d"), QStringLiteral("/c"), QDir::toNativeSeparators(fi.absoluteFilePath())} + extraArgs_;
        proc_->setCreateProcessArgumentsModifier([](QProcess::CreateProcessArguments* a) {
            a->flags |= CREATE_NO_WINDOW;  // no console beside the game's window
            if (cfg::devBackground()) {
                a->startupInfo->dwFlags |= STARTF_USESHOWWINDOW;
                a->startupInfo->wShowWindow = SW_SHOWMINNOACTIVE;
            }
        });
    } else if (cfg::devBackground()) {
        // tests on a PC someone uses: the game's window comes up minimized, without taking the foreground
        proc_->setCreateProcessArgumentsModifier([](QProcess::CreateProcessArguments* a) {
            a->startupInfo->dwFlags |= STARTF_USESHOWWINDOW;
            a->startupInfo->wShowWindow = SW_SHOWMINNOACTIVE;
        });
    }
    connect(proc_, &QProcess::readyRead, this, [this] {
        outBuf_.append(proc_->readAll());
        qsizetype nl;
        while ((nl = outBuf_.indexOf('\n')) >= 0) {
            const QString line = QString::fromLocal8Bit(outBuf_.left(nl)).trimmed();
            outBuf_.remove(0, nl + 1);
            if (!line.isEmpty()) emit outputLine(line);
        }
    });
    connect(proc_, &QProcess::finished, this, [this](int code, QProcess::ExitStatus st) {
        poll();
        poll_.stop();
        applog::write(QStringLiteral("game %1/%2: exited with code %3%4")
                          .arg(gameId_).arg(instance_).arg(code).arg(st == QProcess::CrashExit ? " (crash)" : ""));
        const QString last = quitting_ ? QStringLiteral("exited") : QStringLiteral("error exited");
        exitCode_ = code;
        status_ = last;
        emit statusChanged(last);
        emit exited(code, st == QProcess::CrashExit);
    });
    proc_->start(program, args);
    if (!proc_->waitForStarted(10000)) {
        if (error) {
            *error = tr("Could not start %1: %2").arg(QDir::toNativeSeparators(program), proc_->errorString());
            // "An Application Control policy has blocked this file" (English Windows) or the policy reported on
            if (winutil::smartAppControl() == 1 || proc_->errorString().contains(QLatin1String("Application Control")))
                *error += QLatin1Char('\n') + smartAppControlHelp();
            else if (proc_->errorString().contains(QLatin1String("virus"), Qt::CaseInsensitive))  // ERROR_VIRUS_INFECTED
                *error += QLatin1Char('\n') + antivirusHelp(fi.fileName());
        }
        // one arg() call: Windows' messages can hold a %1 of their own, which a second call would fill
        applog::write(QStringLiteral("game %1/%2: could not start %3: %4 (Smart App Control %5)")
                          .arg(gameId_, QString::number(instance_), QDir::toNativeSeparators(program),
                               proc_->errorString(), QString::number(winutil::smartAppControl())));
        delete proc_;
        proc_ = nullptr;
        return false;
    }
    winutil::gameJob().assign(proc_->processId());
    applog::write(QStringLiteral("game %1/%2: started %3 (pid %4), session %5")
                      .arg(gameId_).arg(instance_)
                      .arg((QStringList{QDir::toNativeSeparators(fi.absoluteFilePath())} + args).join(QLatin1Char(' ')))
                      .arg(proc_->processId()).arg(QDir::toNativeSeparators(sessionDir_)));
    status_ = QStringLiteral("starting");
    emit statusChanged(status_);
    if (netMode) poll_.start();
    return true;
}

void GameProcess::poll() {
    if (handle_ && poll_.isActive() && WaitForSingleObject(handle_, 0) != WAIT_TIMEOUT) {  // the attached game ended
        poll_.stop();
        DWORD code = 0;
        GetExitCodeProcess(handle_, &code);
        exitCode_ = int(code);
        applog::write(QStringLiteral("game %1/%2: the attached game exited with code %3").arg(gameId_).arg(instance_).arg(code));
        status_ = QStringLiteral("exited");
        emit statusChanged(status_);
        emit exited(exitCode_, false);
        return;
    }
    bool exists = false;
    const QByteArray raw = winutil::readShared(statusPath_, &exists);
    if (exists && !raw.isEmpty()) {
        QString first = QString::fromLatin1(raw).section(QLatin1Char('\n'), 0, 0).trimmed();
        if (!first.isEmpty() && first != status_) {
            status_ = first;
            applog::write(QStringLiteral("game %1/%2: status %3").arg(gameId_).arg(instance_).arg(first));
            emit statusChanged(first);
        }
    }
    if (!pendingCmd_.isEmpty() && (!QFileInfo::exists(cmdPath_) || lastWrite_.elapsed() > 2000)) {
        const QString line = pendingCmd_;
        pendingCmd_.clear();
        writeCommand(line);
    }
}

void GameProcess::command(const QString& line) {
    if (cmdPath_.isEmpty()) return;
    if (QFileInfo::exists(cmdPath_) && lastWrite_.isValid() && lastWrite_.elapsed() < 2000) {
        pendingCmd_ = line;  // previous command not taken yet
        return;
    }
    pendingCmd_.clear();  // the newest command wins over one still waiting
    writeCommand(line);
}

bool GameProcess::writeCommand(const QString& line) {
    QString err;
    if (!winutil::writeFileAtomic(cmdPath_, line.toLatin1() + '\n', &err)) {
        // never dropped: the poll writes it again (unless a newer command took its place meanwhile)
        if (pendingCmd_.isEmpty()) pendingCmd_ = line;
        static int told = 0;
        if (told++ < 20)
            applog::write(QStringLiteral("game %1/%2: %3; trying again").arg(gameId_).arg(instance_).arg(err));
        return false;
    }
    lastWrite_.start();
    // the log leaves the address out (the opponent's or the server's): logs get shared
    static const QRegularExpression remote(QStringLiteral("\\bremote=\\S+"));
    applog::write(QStringLiteral("game %1/%2: cmd %3").arg(gameId_).arg(instance_)
                      .arg(QString(line).replace(remote, QStringLiteral("remote=(hidden)"))));
    return true;
}

void GameProcess::quit() {
    if (handle_) return;  // the player's own game: never closed by the client
    if (!isRunning() || quitting_) return;
    quitting_ = true;
    pendingCmd_.clear();
    if (netMode_) writeCommand(QStringLiteral("quit"));
    else proc_->terminate();  // WM_CLOSE to its windows: the game closes as when the player closes it
    QTimer::singleShot(5000, this, [this] {
        if (isRunning()) kill();
    });
}

void GameProcess::kill() {
    if (proc_ && isRunning()) {
        quitting_ = true;
        proc_->kill();
    }
}
