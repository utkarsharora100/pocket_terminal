# Moss Mayhem v1

Moss Mayhem is a small graphical environment for the Raspberry Pi Zero 2 W and a
Waveshare 2.13-inch V4 e-paper display with a GT1151 touch controller.

This development branch moves away from the original terminal application.
It retains the hardware drivers, LVGL display and touch adapters, and
monotonic clock. The UI is now native LVGL C code, with a launch screen and
working System and Display information pages.

## Hardware

- Display: 250 x 122 landscape, 1-bit monochrome, SPI at 10 MHz.
- Touch: GT1151 on I2C bus 1, address 0x14.
- Graphics: LVGL 9.3.0, pinned by the Git submodule.
- GPIO, SPI and I2C access: lgpio.

## Build on Raspberry Pi OS

Enable SPI and I2C using `raspi-config` or the system configuration interface.
Install GCC, GNU Make, Git and the lgpio development library for your Raspberry
Pi OS release. Then run:

```sh
git clone --branch moss-mayhem-v1 --recurse-submodules https://github.com/utkarsharora100/pocket_terminal.git moss-mayhem
cd moss-mayhem
make -j2
./moss_mayhem
```

Run under a user with permissions to access the required GPIO, SPI and I2C
devices. The build produces the `moss_mayhem` executable; build outputs are
not tracked.

## UI design

The screen is only 250 x 122 pixels. Design around full-screen pages rather
than overlapping windows. Use large touch targets, a consistent header,
a clear return action and monochrome typography. Avoid animations,
continuous clock updates and scrolling marquee text.

- `src/driver/`: low-level hardware interfaces.
- `src/middleware/`: display, touch, and time adapters.
- `src/ui/`: native LVGL screens and navigation.
- `main.c`: initialization and event loop.

## Next development stages

1. Move e-paper refresh work out of the LVGL event loop and coalesce redraws.
2. Correct the touch polling and shared-state issues; test press, hold and release.
3. Introduce a small application registry and shared screen components.
4. Add settings, files and other applications as independent modules.
5. Add startup and deployment tooling after on-device testing.

The physical display and touch behavior must still be tested on the target
Raspberry Pi. The existing hardware adapters are preserved for this stage.
