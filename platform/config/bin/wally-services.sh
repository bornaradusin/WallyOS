#!/bin/sh
#
# platform/config/bin/wally-services.sh
#
# WallyOS background services, run as root (started once by vic-init.sh as the transient unit wally-services):
#   - network name: he answers to Vector-XXXX.local and to a second name (default Wally.local)
#   - remote log: streams his log to wire-pod, which keeps 7 days (or to a log server of your own, or off)
#   - vitals: one line a minute in his log (CPU, memory, temperatures, battery)
#   - crash note: a line in his log when a new crash dump is written (the dump itself stays on the robot)
#   - robot count: up to three times a day, an anonymous "I'm running WallyOS" ping (always on)
#   - settings report: the settings saved here, sent to the wire-pod on the local network for its robot page,
#     with the state of a WallyOS update started by wire-pod's "Update" (wally-update.sh)
#   - custom face overlay: the picture uploaded in wire-pod, fetched while the face overlay setting is custom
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
  # set up with wire-pod's own config, or Escape Pod mode (escapepod.local) with the built-in one (#31)
  cfg=/data/data/server_config.json; [ -f "$cfg" ] || cfg=/anki/data/assets/cozmo_resources/config/server_config.json
  h=$(tr -d ' \t\r\n' 2> /dev/null < "$cfg" | sed -n 's/.*"chipper":"\([^":]*\).*/\1/p')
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
# robot count: version, country (the server uses its own lookup of the connection; the time zone is only a fallback) and a
# code that changes every day. The code is made from his serial number, the date and a random secret that stays on the robot:
# without the secret nobody can find the serial number by trying them all. Three times a day, at a random time in the first
# 15 minutes after 00:00, 08:00 and 16:00 in his own time zone, or as soon as he is on if he was off then; if it fails, again every hour
# until it gets through. The server counts each robot once a day and keeps his newest version, so a robot that updated
# overnight shows the new version the same day (except on the day he gets his secret, see count_secret).
country() {
  tz=$(cat /data/etc/timezone 2> /dev/null)
  c=""
  [ -n "$tz" ] && c=$(awk -F'\t' -v tz="$tz" '$3 == tz {print $1; exit}' /usr/share/zoneinfo/zone.tab 2> /dev/null)
  case "$c" in [A-Z][A-Z]) echo "$c" ;; *) echo "??" ;; esac
}
# The secret: made once, kept in /data (so it survives updates), never sent or logged. A robot that was already counted
# today with a code without the secret (the day he updates to 1.4.0) isn't counted again until tomorrow.
# $1 = today, $2 = slot of the last count, $3 = 1 if that one got through. Fails if the secret can't be saved.
count_secret() {
  [ "$(cat "$S/count-secret" 2> /dev/null | wc -c)" = 65 ] && return 0
  if [ "$3" = 1 ] && [ "${2%/*}" = "$1" ]; then echo "$1" > "$S/count-skip" || return 1; fi
  ( umask 077; head -c 32 /dev/urandom | sha256sum | cut -c1-64 > "$S/count-secret.new" ) 2> /dev/null &&
    [ "$(wc -c < "$S/count-secret.new")" = 65 ] && sync && mv "$S/count-secret.new" "$S/count-secret" && sync
}
robot_count() {
  [ "$(date -u +%Y)" -ge 2026 ] || return            # the clock isn't set yet
  today=$(date -u +%Y-%m-%d)                         # the code's day is the server's, so he isn't counted twice in one
  now=$(date +%T | awk -F: '{ print $1 * 3600 + $2 * 60 + $3 }')    # his own time of day
  slot="$(date +%Y-%m-%d)/$(( now / 28800 ))"         # 0: from 00:00, 1: from 08:00, 2: from 16:00
  set -- $(cat "$S/count" 2> /dev/null)              # slot due_seconds tries done
  count_secret "$today" "$1" "$4" || return
  [ "$(cat "$S/count-skip" 2> /dev/null)" = "$today" ] && return
  if [ "$1" != "$slot" ]; then
    set -- "$slot" $(( now / 28800 * 28800 + $(awk -v s=$$ 'BEGIN { srand(); srand(srand() + s); print int(rand() * 900) }') )) 0 0
    echo "$*" > "$S/count"
  fi
  [ "$4" = 1 ] && return
  [ "$now" -ge "$2" ] || return
  esn=$(/bin/emr-cat e 2> /dev/null)
  id=$(printf 'wallyos-count|%s|%s|%s' "$(cat "$S/count-secret")" "$esn" "$today" | sha256sum | cut -c1-16)
  ver=$(cat /etc/wallyos-version 2> /dev/null); [ -n "$ver" ] || ver=dev
  code=$(curl -s -m 10 -o /dev/null -w '%{http_code}' -X POST -H 'Content-Type: application/json' \
         --data "{\"v\":\"$ver\",\"c\":\"$(country)\",\"id\":\"$id\"}" "$COUNT_URL" 2> /dev/null)
  case "$code" in
    2*) echo "$slot $2 $(( $3 + 1 )) 1" > "$S/count"; say "robot count: counted ($ver)" ;;
    *)  echo "$slot $(( now + 3600 )) $(( $3 + 1 )) 0" > "$S/count" ;;   # try again in an hour
  esac
}

# ---------------------------------------------------------------------------------------------------------------
# WallyOS update state for wire-pod's robot page: idle (also up to date), checking, downloading:<percent>, restarting
# (installed, restarting to finish), blocked:<devtools|user|system>, error:<code> <text>. "Update" runs
# wally-update.sh, which writes /tmp/wally_update_state; update-engine keeps its progress in /run/update-engine.
# An update the hourly check installed waits for his next restart and reads idle: "Update" then restarts him.
update_state() {
  U=/run/update-engine
  [ "$(cat "$U/phase" 2> /dev/null)" = restarting ] && { echo restarting; return; }
  asked=0 what="" detail=""
  [ -f /tmp/wally_update_state ] && read -r asked what detail < /tmp/wally_update_state   # time state [detail]
  case "$asked" in ''|*[!0-9]*) asked=0 ;; esac
  if systemctl -q is-active update-engine.service; then
    if [ "$(cat "$U/phase" 2> /dev/null)" = download ]; then
      exp=$(cat "$U/expected-size" 2> /dev/null); got=$(cat "$U/progress" 2> /dev/null)
      case "$exp$got" in ''|*[!0-9]*) echo downloading:0; return ;; esac
      [ "$exp" -gt 0 ] && echo "downloading:$(( got * 100 / exp ))" || echo downloading:0
      return
    fi
    # just started by "Update" (it skips the wait); the hourly check's random wait is not shown
    [ "$what" = started ] && [ $(( $(date +%s) - asked )) -lt 300 ] && { echo checking; return; }
    echo idle; return
  fi
  case "$what" in
    restarting) echo restarting; return ;;
    blocked) echo "blocked:$detail"; return ;;
    error) echo "error:$detail" | tr -d '<>"'"'"'&' | cut -c1-60; return ;;
    started)
      # the run "Update" started has ended (its exit code is newer than the request; 0 = installed or up to date)
      if [ -f "$U/exit_code" ] && [ "$(stat -c %Y "$U/exit_code")" -ge "$asked" ]; then
        code=$(cat "$U/exit_code"); err=$(head -c 40 "$U/error" 2> /dev/null | tr -d '\r\n')
        [ "$code" = 0 ] && { echo idle; return; }
        echo "error:$code $err" | tr -d '<>"'"'"'&' | cut -c1-60
        return
      fi
      [ $(( $(date +%s) - asked )) -lt 120 ] && { echo checking; return; }   # still starting
      ;;
  esac
  echo idle
}

# ---------------------------------------------------------------------------------------------------------------
# custom face overlay: while the face overlay setting is "custom", fetch the picture uploaded in wire-pod (a JPEG:
# starts with FF D8 FF, at most 256 KB) into /data/data/customFaceOverlay.jpg when wire-pod has a newer one; vic-anim
# reloads it
overlay_fetch() {
  [ "$(get face_overlay)" = custom ] || return
  host=$(wirepod_host); [ -n "$host" ] || return
  esn=$(/bin/emr-cat e 2> /dev/null)
  dst=/data/data/customFaceOverlay.jpg tmp=/data/data/customFaceOverlay.jpg.new
  set --
  [ -f "$dst" ] && set -- -z "$dst"
  code=$(curl -s -m 10 --max-filesize 262144 "$@" -o "$tmp" -w '%{http_code}' \
         "http://$host:8080/api-sdk/face_overlay_image?serial=$esn" 2> /dev/null)
  if [ "$code" = 200 ] && [ -s "$tmp" ] && [ "$(head -c 3 "$tmp" | od -b | head -n 1 | tr -s ' ' | cut -d' ' -f2-4)" = "377 330 377" ]; then
    chmod 644 "$tmp" && mv -f "$tmp" "$dst" && say "custom face overlay updated"
  fi
  rm -f "$tmp"
}

# ---------------------------------------------------------------------------------------------------------------
# settings report: tells wire-pod what is saved here, so its robot page shows the real values. Sent when something
# changes (at once for alarm, deep_sleep and mic, see wait_15) and every 5 minutes, only to a wire-pod on the local network (a .local name or an address), port 8080.
alarm_state() {   # the backup alarm: none, its value, or ringing while he rings it himself
  [ -e /tmp/wally_alarm_ringing ] && { echo ringing; return; }
  a=$(get alarm); echo "${a:-none}"
}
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
friends=$(get friends)
sleep_times=$(get sleep_times)
scanlines=$(get scanlines)
face_overlay=$(get face_overlay)
face_overlay_opacity=$(get face_overlay_opacity)
startle_wait=$(get startle_wait)
alarm=$(alarm_state)
deep_sleep=$(d=$(get deep_sleep); echo "${d:-off}")
mic=$([ -f "${P%/*}/micMuted" ] && echo off || echo on)
update=$(update_state)
light_custom=$([ -f "$P/light_custom.json" ] && tr -d '\r\n' < "$P/light_custom.json" || echo '{}')
version=$(cat /etc/wallyos-version 2> /dev/null)
os_version=$(cat /etc/os-version 2> /dev/null)
features=notify,button_press,light_packs,events,habitat,state_push,sleep_times,power,update,scanlines,face_overlay,startle_wait,show_date,snake_best,tap_game,alarm,deep_sleep,mic,listen,okay_wont,simon_says,friends"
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
  # robots where an older WallyOS made this folder without group write: the engine couldn't save settings (#31)
  [ -d "$P" ] && chmod "$(stat -c %a "${P%/*}")" "$P" 2> /dev/null
  rm -f "$P/styles"                                     # setting of a removed option
  [ -f "$P/no_update_flag_cleared" ] && return
  if [ ! -d "$P" ]; then
    mkdir -p "$P" || return
    chown "$(stat -c %u:%g "${P%/*}")" "$P"      # the engine writes here too:
    chmod "$(stat -c %a "${P%/*}")" "$P"         # group-writable like persistent/ (#31)
  fi
  if [ -e /data/data/user-do-not-auto-update ]; then
    rm -f /data/data/user-do-not-auto-update && say "removed the don't-auto-update flag left by an earlier firmware"
  fi
  [ -e /data/data/user-do-not-auto-update ] && return   # try again next start
  date +%s > "$P/no_update_flag_cleared"
}
clear_old_no_update

# ---------------------------------------------------------------------------------------------------------------
# the 15 s pause between rounds. The engine and vic-anim write a line to this pipe when the alarm, Deep sleep or the
# microphones change (WallyEvent::ReportNow): the settings report then goes out at once.
NOW=/tmp/wally_report_now
[ -p "$NOW" ] || { rm -f "$NOW"; mkfifo "$NOW"; }
chmod 666 "$NOW"
exec 3<> "$NOW"
uptime_s() { read -r u _ < /proc/uptime; echo "${u%%.*}"; }
wait_15() {
  end=$(( $(uptime_s) + 15 ))
  while left=$(( end - $(uptime_s) )); [ "$left" -gt 0 ]; do
    if read -r -t "$left" _ <&3; then
      report_settings
    elif [ "$(uptime_s)" -lt $(( end - 1 )) ]; then
      sleep "$left"
    fi
  done
}

say "started"
tick=0
while :; do
  apply_name
  remote_log
  overlay_fetch
  report_settings
  state_report
  if [ $(( tick % 4 )) = 0 ]; then
    vitals
    crash_note
    robot_count
  fi
  tick=$(( tick + 1 ))
  wait_15
done
