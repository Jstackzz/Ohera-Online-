#pragma once
// The key of a rank title ("Grand Champion" -> "grand-champion"): the name of its picture and of the game's badge.
// Apart from Style so that the online library (no widgets) can use it.
#include <QString>

namespace style {
QString rankKey(const QString& title);
}  // namespace style
