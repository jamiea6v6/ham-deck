#!/bin/bash
# Toggle X11 RandR panning: 720x720 (normal) <-> 1440x1440 (scrollable virtual desktop;
# sizes XF40H-specific, output auto-detected for portability e.g. PocketTerm35)
export DISPLAY=:0 XAUTHORITY=/home/ark/.Xauthority
OUT=$(xrandr | awk '/ connected/{print $1; exit}')
cur=$(xrandr --query | sed -n 's/.*current \([0-9]*\) x.*/\1/p')
if [ "$cur" = "1440" ]; then
  xdotool mousemove 360 360 2>/dev/null
  xrandr --output "$OUT" --panning 720x720
else
  xrandr --output "$OUT" --panning 1440x1440
fi
