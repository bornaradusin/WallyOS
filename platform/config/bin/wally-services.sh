#!/bin/sh
#
# platform/config/bin/wally-services.sh
#
# WallyOS background services, run as root (started once by vic-init.sh as the transient unit wally-services):
#   - network name: he answers to Vector-XXXX.local and to a second name (default Wally.local)
#   - remote log: streams his log to wire-pod, which keeps 7 days (or to a log server of your own, or off)
#   - vitals: one line a minute in his log (CPU, memory, temperatures, battery)
#   - crash note: a line in his log when a new crash dump is written (the dump itself stays on the robot)
#   - robot count: once a day, an anonymous "I'm running WallyOS" ping (always on)
#   - settings report: the settings saved here, sent to the wire-pod on the local network for its robot page
#   - state report: asleep, battery, CPU and head temperature for wire-pod's Home Assistant sensors (docs/wirepod-interface.md)
# Settings are files in persistent/wally/, written by the engine when wire-pod's robot page changes them
# (remote log, vitals and stuck-recovery ideas from gdh / 1.6-claude).
#

P=/data/data/com.anki.victor/persistent/wally
S=/data/wally-services                       # this script's own state
mkdir -p "$S"

# robot count (always on)
COUNT_URL=https://wallyos-count.pc5-results.workers.dev/v1/ping

get() { [ -f "$P/$1" ] && head -c 100 "$P/$1" | tr -d '\r\n'; }
say() { logger -t wally-services "$*"; }

# ---------------------------------------------------------------------------------------------------------------
# network name
apply_name() {
  name=$(get net_name)
  [ -n "$name" ] || name=Wally
  case "$name" in ""|-*|*-|*[!A-Za-z0-9-]*) return ;; esac
  if [ "$(cat /data/etc/vhostname 2>/dev/null)" != "$name" ]; then
    /usr/sbin/vhostname "$name" > /dev/null 2>&1 && say "network name: $name.local"
  fi
}

# ---------------------------------------------------------------------------------------------------------------
# remote log
LOG_DEST=""
LOG_PID=""
LOG_FIRST=1
# The log goes to wire-pod by default (it keeps 7 days per robot, port 8085); "off" or a host:port of your own also work.
wirepod_host() {
  h=$(tr -d ' \t\r\n' < /data/data/server_config.json 2> /dev/null | sed -n 's/.*"chipper":"\([^":]*\).*/\1/p')
  case "$h" in *.local|[0-9]*.[0-9]*.[0-9]*.[0-9]*) echo "$h" ;; esac
}
remote_log() {
  dest=$(get remote_log)
  case "$dest" in
    off) dest="" ;;
    ""|wire-pod) h=$(wirepod_host); dest=""; [ -n "$h" ] && dest="$h:8085" ;;
  esac
  if [ -n "$LOG_PID" ] && { [ "$dest" != "$LOG_DEST" ] || ! kill -0 "$LOG_PID" 2> /dev/null; }; then
    kill "$LOG_PID" 2> /dev/null
    LOG_PID=""
  fi
  LOG_DEST="$dest"
  if [ -z "$LOG_PID" ] && [ -n "$dest" ]; then
    host=${dest%:*}; port=${dest##*:}
    lines=0
    [ "$LOG_FIRST" = 1 ] && lines=1000          # the boot, on the first connection
    esn=$(/bin/emr-cat e 2> /dev/null)
    { echo "#wally esn=$esn"
      tail -n $lines -F /var/log/messages 2> /dev/null |
        awk 'BEGIN { us = sprintf("%c", 31) } { gsub(us, " "); print "<14>wally: " $0; fflush() }'; } |
      nc "$host" "$port" &
    LOG_PID=$!
    LOG_FIRST=0
  fi
}

# ---------------------------------------------------------------------------------------------------------------
# vitals
CPU_PREV=""
vitals() {
  set -- $(head -n 1 /proc/stat)
  busy=$(( $2 + $3 + $4 + $7 + $8 )); total=$(( busy + $5 + $6 ))
  cpu="?"
  if [ -n "$CPU_PREV" ]; then
    set -- $CPU_PREV
    dt=$(( total - $2 )); [ $dt -gt 0 ] && cpu=$(( 100 * (busy - $1) / dt ))
  fi
  CPU_PREV="$busy $total"
  mem=$(awk '/^MemAvailable/ {printf "%d", $2/1024}' /proc/meminfo)
  temps=""
  for z in /sys/class/thermal/thermal_zone*; do
    t=$(cat "$z/temp" 2> /dev/null) || continue
    [ "$t" -gt 1000 ] 2> /dev/null && t=$(( t / 1000 ))
    temps="$temps $(cat "$z/type" 2> /dev/null)=$t"
  done
  batt=$(cat /tmp/wally_battery 2> /dev/null)
  set -- $(cat /proc/loadavg)
  logger -t vitals "cpu ${cpu}% load $1 memavail ${mem}MB battery ${batt:-?} temps(C)${temps}"
}

# ---------------------------------------------------------------------------------------------------------------
# crash note (the dumps stay on the robot; nothing is uploaded)
CRASH_DIR=/data/data/com.anki.victor/cache/crashDumps
crash_note() {
  [ -d "$CRASH_DIR" ] || return
  [ -f "$S/crash-seen" ] || { touch "$S/crash-seen"; return; }     # first run: only new ones from now on
  for f in "$CRASH_DIR"/*; do
    [ -s "$f" ] || continue                                      # empty placeholders (left at every shutdown) are not crashes
    case "$f" in *~) continue ;; esac
    [ "$f" -nt "$S/crash-seen" ] || continue
    say "crash dump: $(basename "$f") ($(wc -c < "$f") bytes)"
  done
  touch "$S/crash-seen"
}

# ---------------------------------------------------------------------------------------------------------------
# robot count: version, country (the server uses its own lookup of the connection; the time zone is only a fallback) and a code that changes every day and can't be traced back
# to the robot. Three times a day, at a random time in the first 15 minutes after 00:00, 08:00 and 16:00 (UTC), or as soon
# as he is on if he was off then; if it fails, again every hour until it gets through. The server counts each robot once a
# day and keeps his newest version, so a robot that updated overnight shows the new version the same day.
country() {
  tz=$(cat /data/etc/timezone 2> /dev/null)
  c=""
  [ -n "$tz" ] && c=$(awk -F'\t' -v tz="$tz" '$3 == tz {print $1; exit}' /usr/share/zoneinfo/zone.tab 2> /dev/null)
  case "$c" in [A-Z][A-Z]) echo "$c" ;; *) echo "??" ;; esac
}
robot_count() {
  [ "$(date -u +%Y)" -ge 2026 ] || return            # the clock isn't set yet
  today=$(date -u +%Y-%m-%d)
  now=$(( $(date -u +%s) % 86400 ))
  slot="$today/$(( now / 28800 ))"                    # 0: from 00:00, 1: from 08:00, 2: from 16:00
  set -- $(cat "$S/count" 2> /dev/null)              # slot due_seconds tries done
  if [ "$1" != "$slot" ]; then
    set -- "$slot" $(( now / 28800 * 28800 + $(awk -v s=$$ 'BEGIN { srand(); srand(srand() + s); print int(rand() * 900) }') )) 0 0
    echo "$*" > "$S/count"
  fi
  [ "$4" = 1 ] && return
  [ "$now" -ge "$2" ] || return
  esn=$(/bin/emr-cat e 2> /dev/null)
  id=$(printf 'wallyos-count|%s|%s' "$esn" "$today" | sha256sum | cut -c1-16)
  ver=$(cat /etc/wallyos-version 2> /dev/null); [ -n "$ver" ] || ver=dev
  code=$(curl -s -m 10 -o /dev/null -w '%{http_code}' -X POST -H 'Content-Type: application/json' \
         --data "{\"v\":\"$ver\",\"c\":\"$(country)\",\"id\":\"$id\"}" "$COUNT_URL" 2> /dev/null)
  case "$code" in
    2*) echo "$slot $2 $(( $3 + 1 )) 1" > "$S/count"; say "robot count: counted ($ver)" ;;
    *)  echo "$slot $(( now + 3600 )) $(( $3 + 1 )) 0" > "$S/count" ;;   # try again in an hour
  esac
}

# ---------------------------------------------------------------------------------------------------------------
# settings report: tells wire-pod what is saved here, so its robot page shows the real values. Sent when something
# changes and every 5 minutes, only to a wire-pod on the local network (a .local name or an address), port 8080.
report_settings() {
  b="brightness=$(get brightness)
eye_size=$(get eye_size)
fps60=$([ -f "$P/fps60" ] && echo on || echo off)
speech_glow=$(get speech_glow)
question_len=$(get question_len)
net_name=$(get net_name)
remote_log=$(get remote_log)
speech_level=$(get speech_level)
button_press=$(get button_press)
light_pack=$(get light_pack)
habitat=$(get habitat)
light_custom=$([ -f "$P/light_custom.json" ] && tr -d '\r\n' < "$P/light_custom.json" || echo '{}')
version=$(cat /etc/wallyos-version 2> /dev/null)
os_version=$(cat /etc/os-version 2> /dev/null)
features=notify,button_press,light_packs,events,habitat,state_push"
  host=$(wirepod_host); [ -n "$host" ] || return
  sum=$(printf '%s' "$b" | sha256sum | cut -c1-12)
  now=$(date +%s)
  set -- $(cat "$S/report" 2> /dev/null)             # sum time
  [ "$1" = "$sum" ] && [ $(( now - ${2:-0} )) -lt 300 ] && return
  esn=$(/bin/emr-cat e 2> /dev/null)
  curl -s -m 5 -o /dev/null -X POST -H 'Content-Type: text/plain' --data-binary "$b" \
       "http://$host:8080/api-sdk/wally_report?serial=$esn" 2> /dev/null
  echo "$sum $now" > "$S/report"
}

# ---------------------------------------------------------------------------------------------------------------
# state for Home Assistant: asleep (the engine also sends it the moment it changes), battery, CPU and head
# temperatures, sent to wire-pod when any temperature moves by 2 C or more, and every 5 minutes so wire-pod has
# them after a restart
STATE_SENT=""
STATE_TEMP=""
STATE_CPU=""
STATE_HEAD=""
# CPU temperature in C: the hottest of the cpu*-lowf thermal zones (cpu0-2-lowf, cpu1-3-lowf)
cpu_temp() {
  best=""
  for z in /sys/class/thermal/thermal_zone*; do
    case "$(cat "$z/type" 2> /dev/null)" in cpu*-lowf) ;; *) continue ;; esac
    t=$(cat "$z/temp" 2> /dev/null) || continue
    case "$t" in ''|*[!0-9-]*) continue ;; esac
    [ "$t" -gt 1000 ] && t=$(( t / 1000 ))     # millidegrees on this kernel
    { [ -z "$best" ] || [ "$t" -gt "$best" ]; } && best=$t
  done
  echo "$best"
}
moved() {   # moved <new> <last>: true if both are set and differ by 2 or more
  [ -n "$1" ] && [ -n "$2" ] || return 1
  d=$(( $1 - $2 )); [ $d -lt 0 ] && d=$(( -d ))
  [ $d -ge 2 ]
}
state_report() {
  asleep=$(cat /tmp/wally_asleep 2> /dev/null); [ -n "$asleep" ] || asleep=off
  temp=$(sed -n 's/.* \(-\{0,1\}[0-9]*\)C.*/\1/p' /tmp/wally_battery 2> /dev/null)
  cputemp=$(cpu_temp)
  headtemp=$(sed -n 's/^\(-\{0,1\}[0-9][0-9]*\)$/\1/p' /tmp/wally_head_temp 2> /dev/null)   # IMU chip in the head
  now=$(date +%s)
  due=0
  [ $(( now - ${STATE_SENT:-0} )) -ge 300 ] && due=1
  moved "$temp" "$STATE_TEMP" && due=1
  moved "$cputemp" "$STATE_CPU" && due=1
  moved "$headtemp" "$STATE_HEAD" && due=1
  [ "$due" = 1 ] || return
  set -- "asleep=$asleep"
  [ -n "$temp" ] && set -- "$@" "temp_c=$temp"
  [ -n "$cputemp" ] && set -- "$@" "cpu_temp_c=$cputemp"
  [ -n "$headtemp" ] && set -- "$@" "head_temp_c=$headtemp"
  sh /anki/bin/wally-event.sh "$@"
  STATE_TEMP=$temp
  STATE_CPU=$cputemp
  STATE_HEAD=$headtemp
  STATE_SENT=$now
}

# ---------------------------------------------------------------------------------------------------------------
# once, on the first start of WallyOS 1.3.5 or later: drop a "don't auto-update" flag left by WireOS or Viccyware
# (it would silently block WallyOS updates). The marker keeps a flag set again later on WallyOS.
clear_old_no_update() {
  [ -f "$P/no_update_flag_cleared" ] && return
  if [ ! -d "$P" ]; then
    mkdir -p "$P" || return
    chown "$(stat -c %u:%g "${P%/*}")" "$P"      # the engine writes here too
  fi
  if [ -e /data/data/user-do-not-auto-update ]; then
    rm -f /data/data/user-do-not-auto-update && say "removed the don't-auto-update flag left by an earlier firmware"
  fi
  [ -e /data/data/user-do-not-auto-update ] && return   # try again next start
  date +%s > "$P/no_update_flag_cleared"
}
clear_old_no_update

say "started"
tick=0
while :; do
  apply_name
  remote_log
  report_settings
  state_report
  if [ $(( tick % 4 )) = 0 ]; then
    vitals
    crash_note
    robot_count
  fi
  tick=$(( tick + 1 ))
  sleep 15
done
