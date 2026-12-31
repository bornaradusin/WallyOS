#!/bin/sh
#
# platform/config/bin/wally-event.sh
#
# wally-event.sh "key=value" ... : tells wire-pod about something that happened on the robot (button press, asleep,
# battery temperature, a message shown). POSTs the lines to wire-pod's /api-sdk/wally_event, only to a wire-pod on
# the local network (a .local name or an address), fire and forget. Run by vic-engine, vic-anim and wally-services.
# See docs/wirepod-interface.md.
#

[ $# -gt 0 ] || exit 0
# wire-pod's own config, or Escape Pod mode (escapepod.local) with the built-in one (#31)
f=/data/data/server_config.json; [ -f "$f" ] || f=/anki/data/assets/cozmo_resources/config/server_config.json
h=$(tr -d ' \t\r\n' 2> /dev/null < "$f" | sed -n 's/.*"chipper":"\([^":]*\).*/\1/p')
case "$h" in *.local|[0-9]*.[0-9]*.[0-9]*.[0-9]*) ;; *) exit 0 ;; esac
esn=$(/bin/emr-cat e 2> /dev/null)
body=$(printf '%s\n' "$@")
exec curl -s -m 5 -o /dev/null -X POST -H 'Content-Type: text/plain' --data-binary "$body" \
     "http://$h:8080/api-sdk/wally_event?serial=$esn"
