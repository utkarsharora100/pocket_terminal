CC = gcc
TARGET = moss_mayhem
BUILD_DIR = build

CPPFLAGS += -DUSE_LGPIO_LIB=1 -DLV_CONF_INCLUDE_SIMPLE
CPPFLAGS += -I. -Isrc/ui -Isrc/driver -Isrc/middleware
CFLAGS ?= -O2 -Wall
CFLAGS += -pthread -MMD -MP
LDLIBS += -llgpio -lm -pthread

APP_SRCS = main.c src/ui/ui.c \
           src/middleware/epd_hal.c src/middleware/touch_hal.c \
           src/middleware/tick_hal.c \
           src/driver/DEV_Config.c src/driver/EPD_2in13_V4.c \
           src/driver/GT1151.c
LVGL_SRCS = $(shell if [ -d lvgl/src ]; then find lvgl/src -name '*.c'; fi)
OBJS = $(addprefix $(BUILD_DIR)/,$(APP_SRCS:.c=.o) $(LVGL_SRCS:.c=.o))
DEPS = $(OBJS:.o=.d)

.PHONY: all clean check-lvgl
all: $(TARGET)

check-lvgl:
	@test -f lvgl/lvgl.h || { echo "Initialize LVGL: git submodule update --init --recursive"; exit 1; }

$(TARGET): $(OBJS) | check-lvgl
	$(CC) $(LDFLAGS) -o $@ $(OBJS) $(LDLIBS)

$(BUILD_DIR)/%.o: %.c | check-lvgl
	@mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CFLAGS) -c $< -o $@

clean:
	rm -rf $(BUILD_DIR) $(TARGET)

-include $(DEPS)
