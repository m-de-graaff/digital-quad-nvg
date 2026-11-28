#!/bin/sh
# One night-vision channel on a Raspberry Pi Zero 2 W: camera straight to the HDMI display, cropped and shifted.
# NEVER RUN ON HARDWARE YET. Written from the rpicam-apps documentation; check every option on the first board.
set -eu
CONF="${1:-/boot/firmware/nvg-channel.conf}"
[ -f "$CONF" ] && . "$CONF"

: "${CROP_W:=1335}" "${CROP_H:=987}"        # sensor pixels shown on the display (life-size with an 8 mm lens, 0.39" display)
: "${SHIFT_X:=0}" "${SHIFT_Y:=0}"          # sensor pixels; lines this channel up with its neighbours
: "${FPS:=60}" "${GAIN_MAX:=0}" "${SHUTTER_US:=0}" "${HFLIP:=0}" "${VFLIP:=0}"
SENSOR_W=1920; SENSOR_H=1080

X=$(( (SENSOR_W - CROP_W) / 2 + SHIFT_X )); Y=$(( (SENSOR_H - CROP_H) / 2 + SHIFT_Y ))
ROI=$(awk -v x="$X" -v y="$Y" -v w="$CROP_W" -v h="$CROP_H" -v W="$SENSOR_W" -v H="$SENSOR_H" 'BEGIN{printf "%.4f,%.4f,%.4f,%.4f", x/W, y/H, w/W, h/H}')

set -- -t 0 --fullscreen --width "$SENSOR_W" --height "$SENSOR_H" --framerate "$FPS" --roi "$ROI" \
       --saturation 0 --denoise cdn_off
[ "$HFLIP" = 1 ] && set -- "$@" --hflip
[ "$VFLIP" = 1 ] && set -- "$@" --vflip
[ "$GAIN_MAX" != 0 ] && set -- "$@" --gain "$GAIN_MAX"
[ "$SHUTTER_US" != 0 ] && set -- "$@" --shutter "$SHUTTER_US"
exec rpicam-hello "$@"
