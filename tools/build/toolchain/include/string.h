/* the few C functions the generated code may call, for a build with clang and lld alone (tools\build\toolchain.py);
   opfg_rt.c has them */
#ifndef OPFG_STRING_H
#define OPFG_STRING_H
#include <stddef.h>
void *memcpy(void *__restrict to, const void *__restrict from, size_t count);
void *memmove(void *to, const void *from, size_t count);
void *memset(void *to, int value, size_t count);
int memcmp(const void *a, const void *b, size_t count);
#endif
