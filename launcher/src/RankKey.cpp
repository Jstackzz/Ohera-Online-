#include "RankKey.h"

namespace style {

QString rankKey(const QString& title) {
    QString key;
    for (const QChar c : title.trimmed().toLower()) {
        if ((c >= QLatin1Char('a') && c <= QLatin1Char('z')) || (c >= QLatin1Char('0') && c <= QLatin1Char('9')))
            key += c;
        else if ((c == QLatin1Char(' ') || c == QLatin1Char('-')) && !key.isEmpty() && !key.endsWith(QLatin1Char('-')))
            key += QLatin1Char('-');
    }
    while (key.endsWith(QLatin1Char('-'))) key.chop(1);
    return key;
}

}  // namespace style
