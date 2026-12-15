#include "SupportPage.h"

#include <QDesktopServices>
#include <QHBoxLayout>
#include <QLabel>
#include <QPushButton>
#include <QUrl>
#include <QVBoxLayout>

#include "Rows.h"

SupportPage::SupportPage(QWidget* parent) : Page(parent) {
    auto* root = new QVBoxLayout(this);
    root->setContentsMargins(40, 0, 40, 0);
    root->addStretch(1);
    auto* across = new QHBoxLayout;
    across->addStretch(1);
    auto* rows = new RowPanel(nullptr, 1100);
    across->addWidget(rows);
    across->addStretch(1);
    root->addLayout(across);
    root->addStretch(1);

    // Ohera Online's own channels: none yet. The fork's links named the MK3D project's channels and were taken out;
    // the owner adds this product's here (title, line, address shown, link), one row each.
    const struct {
        QString title, text, shown;
        QUrl url;
    } channels[] = {
        {QString(), QString(), QString(), QUrl()},  // keeps the table's shape: rows with no link are skipped
    };
    int shownRows = 0;
    for (const auto& c : channels) {
        if (!c.url.isValid()) continue;
        const QUrl url = c.url;
        const QString shown = c.shown;
        Row* r = rows->action(c.title, [url] { QDesktopServices::openUrl(url); }, c.text);
        r->value = [shown] { return shown; };
        ++shownRows;
    }
    if (shownRows == 0) rows->note(tr("No channels for Ohera Online are set up yet."));
    rows->setHelp(tr("Support: where to follow Ohera Online."));
}
