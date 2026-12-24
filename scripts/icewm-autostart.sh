#!/bin/sh
# ~/.icewm/autostart — launched by icewm-session at login.
# The startx session (.xinitrc -> icewm-session) does NOT process
# XDG autostart (~/.config/autostart/*.desktop), so login-time
# applets must be started here. Installed as /home/ark/.icewm/autostart.
blueman-applet-llvmpipe &
onboard &
