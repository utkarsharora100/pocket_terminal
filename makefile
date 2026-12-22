CC = gcc
TARGET = moss_mayhem
BUILD_DIR = build

CPPFLAGS += -DUSE_LGPIO_LIB=1 -DLV_CONF_INCLUDE_SIMPLE
CPPFLAGS += -I. -Isrc/ui -Isrc/driver -Isrc/middleware -Isrc/core -Isrc/apps -Isrc/assets -Isrc/middleware
CFLAGS ?= -O2 -Wall
CFLAGS += -pthread -MMD -MP
# Prefer the private static library when setup built one; otherwise use the
# existing system C library. No loader configuration is needed.
LGPIO_DIR := .deps/lgpio
LGPIO_ARCHIVE := $(wildcard $(LGPIO_DIR)/liblgpio.a)
ifneq ($(LGPIO_ARCHIVE),)
CPPFLAGS += -I$(LGPIO_DIR)
LGPIO_LIB := $(LGPIO_ARCHIVE)
else
LGPIO_LIB := -llgpio
endif
LDLIBS += $(LGPIO_LIB) -lm -pthread -lrt -lutil

APP_SRCS = main.c src/ui/ui.c src/ui/ink_pad.c \
           src/middleware/epd_hal.c src/middleware/refresh_policy.c src/middleware/touch_hal.c \
           src/middleware/tick_hal.c \
           src/driver/DEV_Config.c src/driver/EPD_2in13_V4.c \
           src/driver/GT1151.c
APP_SRCS += $(wildcard src/core/*.c src/apps/*.c src/assets/*.c)
LVGL_SRCS = $(shell if [ -d lvgl/src ]; then find lvgl/src -name '*.c'; fi)
OBJS = $(addprefix $(BUILD_DIR)/,$(APP_SRCS:.c=.o) $(LVGL_SRCS:.c=.o))
DEPS = $(OBJS:.o=.d)

.PHONY: all clean check-lvgl
all: $(TARGET)

check-lvgl:
	@test -f lvgl/lvgl.h || { echo "Initialize LVGL: git submodule update --init --recursive"; exit 1; }

$(TARGET): $(OBJS) makefile $(LGPIO_ARCHIVE) | check-lvgl
	$(CC) $(LDFLAGS) -o $@ $(OBJS) $(LDLIBS)

$(BUILD_DIR)/%.o: %.c makefile | check-lvgl
	@mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CFLAGS) -c $< -o $@

clean:
	rm -rf $(BUILD_DIR) $(TARGET)

-include $(DEPS)


.PHONY: test
TEST_OBJS = $(filter-out $(BUILD_DIR)/main.o $(BUILD_DIR)/src/driver/% $(BUILD_DIR)/src/middleware/%,$(OBJS))
test: $(TARGET)
	$(CC) $(CPPFLAGS) $(CFLAGS) tests/ui_smoke.c $(TEST_OBJS) -o $(BUILD_DIR)/ui_smoke -lm -pthread -lutil
	@temp=$$(mktemp -d); MOSS_STATE=$$temp $(BUILD_DIR)/ui_smoke; result=$$?; rm -rf "$$temp"; exit $$result
	$(CC) $(CPPFLAGS) $(CFLAGS) tests/core_test.c $(BUILD_DIR)/src/core/service.o $(BUILD_DIR)/src/core/process.o -o $(BUILD_DIR)/core_test -pthread -lutil
	@temp=$$(mktemp -d); MOSS_STATE=$$temp $(BUILD_DIR)/core_test; result=$$?; rm -rf "$$temp"; exit $$result
	$(CC) $(CPPFLAGS) $(CFLAGS) tests/refresh_test.c $(BUILD_DIR)/src/middleware/refresh_policy.o -o $(BUILD_DIR)/refresh_test
	$(BUILD_DIR)/refresh_test
	$(CC) $(CPPFLAGS) $(CFLAGS) tests/epd_protocol_test.c $(BUILD_DIR)/src/driver/EPD_2in13_V4.o -o $(BUILD_DIR)/epd_protocol_test
	$(BUILD_DIR)/epd_protocol_test
	python3 -m unittest discover -s tests -p 'test_*.py'
