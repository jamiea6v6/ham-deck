#!/bin/bash
# Toggle X11 RandR panning: 720x720 (normal) <-> 1440x1440 (scrollable virtual desktop)
export DISPLAY=:0 XAUTHORITY=/home/ark/.Xauthority
cur=$(xrandr --query | sed -n 's/.*current \([0-9]*\) x.*/\1/p')
if [ "$cur" = "1440" ]; then
  xdotool mousemove 360 360 2>/dev/null
  xrandr --output DSI-1 --panning 720x720
else
  xrandr --output DSI-1 --panning 1440x1440
fi
