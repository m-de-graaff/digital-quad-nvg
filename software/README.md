# Software for one channel (sketch)

**This has never run on hardware.** It is a starting point written from the Raspberry Pi camera
documentation, so that the first bench test does not start from zero. Expect to change options.

Each of the four Raspberry Pi Zero 2 W boards runs the same thing: `rpicam-hello` shows the
camera full-screen on the HDMI display, cropped to the part of the sensor that makes the view
life-size.

## Setup per Pi

1. Raspberry Pi OS Lite (no desktop). Update it first.
2. In `/boot/firmware/config.txt`: `camera_auto_detect=0` and `dtoverlay=imx462,clock-frequency=37125000`.
   These are the lines Kurokesu documents for its IMX462 board on a Pi Zero 2 W; their page lists
   1920 x 1080 and 1280 x 720 at 60 pictures per second. Other makers' boards use other values.
3. Add `video=HDMI-A-1:1024x768@60` to `/boot/firmware/cmdline.txt`.
4. Copy `nvg-channel.sh` to `/usr/local/bin/`, `nvg-channel.service` to `/etc/systemd/system/`,
   and `nvg-channel.conf.example` to `/boot/firmware/nvg-channel.conf`. Enable the service.
5. Make the card read-only (overlay file system in `raspi-config`) so pulling the power is safe.

## Lining up the four pictures

Look at a distant point light. Change `SHIFT_X` / `SHIFT_Y` in each channel's file until the
light is in the same place in both eyes and does not jump at the seams. One sensor pixel is
about 1.2 arc-minutes with the 8 mm lens.

## Not written yet

Brightness and infrared-light buttons, a low-battery warning, and correction of the eyepiece's
5 % distortion.
