/* SPDX-License-Identifier: MIT */
#ifndef QEMU_CHECK_PROBE_H
#define QEMU_CHECK_PROBE_H

enum probe_status {
    PROBE_OK,
    PROBE_LOAD_ERROR,
    PROBE_SYMBOL_ERROR,
    PROBE_ABI_ERROR
};

struct probe_plugin {
    unsigned int abi;
    int (*apply)(int value);
};

#define PROBE_ABI 1u

enum probe_status probe_apply(const char *path, int value, int *result);

#endif
