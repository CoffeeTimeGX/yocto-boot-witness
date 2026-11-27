# SPDX-License-Identifier: MIT
SRC_DIR ?= .
PLUGIN_PATH ?= /usr/lib/qemu-check-probe/scale.so

all: qemu-check-probe scale.so wrong-abi.so

libqemucheck.so.1: $(SRC_DIR)/probe.c $(SRC_DIR)/probe.h
	$(CC) $(CPPFLAGS) $(CFLAGS) -fPIC -shared -Wl,-soname,libqemucheck.so.1 $(LDFLAGS) -o $@ "$<" -ldl

qemu-check-probe: $(SRC_DIR)/main.c $(SRC_DIR)/probe.h libqemucheck.so.1
	$(CC) $(CPPFLAGS) $(CFLAGS) '-DDEFAULT_PLUGIN_PATH="$(PLUGIN_PATH)"' $(LDFLAGS) -o $@ "$<" ./libqemucheck.so.1

scale.so: $(SRC_DIR)/plugin.c $(SRC_DIR)/probe.h
	$(CC) $(CPPFLAGS) $(CFLAGS) -fPIC -shared $(LDFLAGS) -o $@ "$<"

wrong-abi.so: $(SRC_DIR)/plugin.c $(SRC_DIR)/probe.h
	$(CC) $(CPPFLAGS) $(CFLAGS) -DPLUGIN_ABI=2 -fPIC -shared $(LDFLAGS) -o $@ "$<"

.PHONY: all
