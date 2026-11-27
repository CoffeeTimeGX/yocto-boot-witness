/* SPDX-License-Identifier: MIT */
#include "probe.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int parse_value(const char *text, int *value)
{
    const char *digits = text;
    if (*digits == '+' || *digits == '-')
        ++digits;
    if (!*digits || strspn(digits, "0123456789") != strlen(digits))
        return 0;

    errno = 0;
    long parsed = strtol(text, NULL, 10);
    if (errno == ERANGE || parsed < -10000 || parsed > 10000)
        return 0;
    *value = (int)parsed;
    return 1;
}

int main(int argc, char **argv)
{
    const char *path = DEFAULT_PLUGIN_PATH;
    const char *input;
    if (argc == 2 && strcmp(argv[1], "--plugin") != 0) {
        input = argv[1];
    } else if (argc == 4 && strcmp(argv[1], "--plugin") == 0 && argv[2][0] != '\0') {
        path = argv[2];
        input = argv[3];
    } else {
        fputs("usage: qemu-check-probe [--plugin PATH] INTEGER\n", stderr);
        return 2;
    }

    int value, result;
    if (!parse_value(input, &value)) {
        fputs("invalid integer: expected -10000..10000\n", stderr);
        return 2;
    }
    enum probe_status status = probe_apply(path, value, &result);
    switch (status) {
    case PROBE_LOAD_ERROR:
        fputs("plugin load failed\n", stderr);
        return 3;
    case PROBE_SYMBOL_ERROR:
        fputs("plugin entry missing\n", stderr);
        return 4;
    case PROBE_ABI_ERROR:
        fputs("plugin ABI mismatch\n", stderr);
        return 5;
    case PROBE_OK:
        printf("scaled=%d\n", result);
        return 0;
    }
    return 1;
}
