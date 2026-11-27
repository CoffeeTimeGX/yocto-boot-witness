/* SPDX-License-Identifier: MIT */
#include "probe.h"
#include <dlfcn.h>

enum probe_status probe_apply(const char *path, int value, int *result)
{
    void *module = dlopen(path, RTLD_NOW | RTLD_LOCAL);
    if (!module)
        return PROBE_LOAD_ERROR;

    enum probe_status status = PROBE_OK;
    const struct probe_plugin *plugin = dlsym(module, "qemu_check_plugin");
    if (!plugin)
        status = PROBE_SYMBOL_ERROR;
    else if (plugin->abi != PROBE_ABI || !plugin->apply)
        status = PROBE_ABI_ERROR;
    else
        *result = plugin->apply(value);

    dlclose(module);
    return status;
}
