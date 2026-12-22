#!/bin/bash
# Launch RG35xxSDR (PC/SDL build) freeing the joypad from joypad-mouse,
# then restore pointer visibility (SDL leaves XFixes cursor hidden on
# exit) and mouse mode on exit.
sudo -n systemctl stop joypad-mouse.service 2>/dev/null
cd "$HOME/RG35xxSDR" || exit 1
DISPLAY=:0 SDL_AUDIODRIVER=pulse ./build/pc/rg35xx-sdr
DISPLAY=:0 XAUTHORITY=/home/ark/.Xauthority xdotool mousemove 360 360 2>/dev/null
DISPLAY=:0 XAUTHORITY=/home/ark/.Xauthority xsetroot -cursor_name left_ptr 2>/dev/null
sudo -n systemctl start joypad-mouse.service 2>/dev/null
