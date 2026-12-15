/* all the C runtime the library has when it is linked by lld alone, with nothing of Visual Studio or the Windows SDK:
   the compiler may make a call of these out of a copy, whatever the source says. The library as it is calls none */
#include <stddef.h>

/* what MSVC's floating point code asks to be linked */
int _fltused = 1;

void *memcpy(void *__restrict to, const void *__restrict from, size_t count) {
    unsigned char *t = to;
    const unsigned char *f = from;
    while (count--) *t++ = *f++;
    return to;
}

void *memmove(void *to, const void *from, size_t count) {
    unsigned char *t = to;
    const unsigned char *f = from;
    if (t <= f) {
        while (count--) *t++ = *f++;
    } else {
        while (count--) t[count] = f[count];
    }
    return to;
}

void *memset(void *to, int value, size_t count) {
    unsigned char *t = to;
    while (count--) *t++ = (unsigned char)value;
    return to;
}

int memcmp(const void *a, const void *b, size_t count) {
    const unsigned char *x = a, *y = b;
    for (; count; count--, x++, y++)
        if (*x != *y) return *x - *y;
    return 0;
}
