/* SPDX-License-Identifier: MIT */
#include "probe.h"

#ifndef PLUGIN_ABI
#define PLUGIN_ABI PROBE_ABI
#endif

static int scale(int value)
{
    return value * 2;
}

const struct probe_plugin qemu_check_plugin = {
    .abi = PLUGIN_ABI,
    .apply = scale
};
