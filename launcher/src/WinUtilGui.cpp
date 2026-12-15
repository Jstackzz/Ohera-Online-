// The window parts of WinUtil.h: they need Qt Widgets and Gui, so they stay in the launcher (not in the online
// library, opfg_online).
#include "WinUtil.h"

#include <QImage>
#include <QWidget>

#include <windows.h>
#include <dwmapi.h>

namespace winutil {

void useDarkTitleBar(QWidget* window) {
    if (!window) return;
    const BOOL dark = TRUE;
    constexpr DWORD kUseImmersiveDarkMode = 20;  // DWMWA_USE_IMMERSIVE_DARK_MODE
    DwmSetWindowAttribute(reinterpret_cast<HWND>(window->winId()), kUseImmersiveDarkMode, &dark, sizeof dark);
}

bool bringToFront(QWidget* window) {
    if (!window) return false;
    window->show();
    if (stayingBehind()) return false;
    window->raise();
    const bool front = forceForegroundWindow(static_cast<quintptr>(window->winId()));
    window->activateWindow();
    return front;
}

bool inFront(QWidget* window) {
    return window && GetForegroundWindow() == reinterpret_cast<HWND>(window->winId());
}

QImage grabProcessWindow(qint64 pid) {
    if (pid <= 0) return {};
    const QList<quintptr> found = processWindows(pid);
    if (found.isEmpty() || IsIconic(reinterpret_cast<HWND>(found.front()))) return {};
    HWND hwnd = reinterpret_cast<HWND>(found.front());
    RECT rc{};
    if (!GetClientRect(hwnd, &rc) || rc.right < 320 || rc.bottom < 200) return {};
    const int w = rc.right, h = rc.bottom;
    QImage out(w, h, QImage::Format_RGB32);
    HDC screen = GetDC(nullptr);
    HDC mem = CreateCompatibleDC(screen);
    HBITMAP bmp = CreateCompatibleBitmap(screen, w, h);
    HGDIOBJ old = SelectObject(mem, bmp);
    // PW_CLIENTONLY | PW_RENDERFULLCONTENT: what the window's swap chain shows, as the compositor has it
    bool ok = PrintWindow(hwnd, mem, 0x1 | 0x2) != 0;
    if (ok) {
        BITMAPINFO bi{};
        bi.bmiHeader.biSize = sizeof bi.bmiHeader;
        bi.bmiHeader.biWidth = w;
        bi.bmiHeader.biHeight = -h;  // top row first
        bi.bmiHeader.biPlanes = 1;
        bi.bmiHeader.biBitCount = 32;
        bi.bmiHeader.biCompression = BI_RGB;
        ok = GetDIBits(mem, bmp, 0, static_cast<UINT>(h), out.bits(), &bi, DIB_RGB_COLORS) == h;
    }
    SelectObject(mem, old);
    DeleteObject(bmp);
    DeleteDC(mem);
    ReleaseDC(nullptr, screen);
    return ok ? out : QImage();
}

}  // namespace winutil
