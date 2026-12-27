#!/bin/sh -f
#
# platform/config/bin/vic-init.sh
#
# Perform any cleanup & init tasks not handled by the OS.
#
# This script runs each time the service group (anki-robot.target)
# is started, BEFORE any individual vic-blah services.
#

#
# Forward log events from rampost, if any
#
RAMPOST_LOG=/dev/rampost.log

if [ -f ${RAMPOST_LOG} ]; then
  /anki/bin/vic-log-forward rampost ${RAMPOST_LOG}
  /bin/rm -f ${RAMPOST_LOG}
fi

#
# Forward kernel panics, if any
#
PANICS_DIR="/data/panics"
if [ -d "${PANICS_DIR}" ]; then
  shopt -s nullglob
  for i in "${PANICS_DIR}"/*
  do
    echo "/anki/bin/vic-log-kernel-panic ${i}"
    if /anki/bin/vic-log-kernel-panic "${i}" ; then
      echo "/bin/rm -f ${i}"
      /bin/rm -f "${i}"
    fi
  done
  shopt -u nullglob
fi

#
# Clear fault code, if any
#
/bin/fault-code-clear

#
# Let vic-cloud save the wire-pod address and certificate when the setup page changes them (sticky:
# everybody else's files stay theirs)
#
chgrp anki /data/data && chmod 1775 /data/data
for f in server_config.json wirepod-cert.crt; do
  [ -f /data/data/$f ] && chown cloud:anki /data/data/$f
done

#
# WallyOS background services (network name, remote log, vitals, crash note, robot count): one instance,
# as its own unit so it keeps running after this script
#
if ! systemctl is-active --quiet wally-services; then
  systemctl reset-failed wally-services > /dev/null 2>&1
  systemd-run --unit=wally-services --description="WallyOS services" /bin/sh /anki/bin/wally-services.sh > /dev/null 2>&1
fi
