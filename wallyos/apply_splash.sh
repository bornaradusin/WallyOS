#!/bin/sh
# WallyOS: put Wally's boot-screen frame in place of WireOS's pre-boot splash on the robot.
# Needed once per WireOS system update (the splash lives in the base system, not in this build).
# Uses the same robot_ip.txt / robot_sshkey as build/deploy-v.sh.
set -e
R=$(cd "$(dirname "$0")/.." && pwd)
IP=$(cat "$R/robot_ip.txt")
SSH="ssh -i $R/robot_sshkey -o PubkeyAcceptedAlgorithms=+ssh-rsa -o HostKeyAlgorithms=+ssh-rsa -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR root@$IP"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
$SSH 'cat /usr/bin/rampost' > "$T/in"
python3 "$R/wallyos/tools/patch_rampost.py" "$T/in" "$T/out"
cmp -s "$T/in" "$T/out" && { echo "nothing to change"; exit 0; }
SUM=$(md5sum < "$T/out" | cut -c1-32)
$SSH "set -e; mount -o remount,rw /; cat > /usr/bin/rampost.new; chmod 755 /usr/bin/rampost.new
      [ \"\$(md5sum < /usr/bin/rampost.new | cut -c1-32)\" = $SUM ] && mv /usr/bin/rampost.new /usr/bin/rampost
      sync; mount -o remount,ro /" < "$T/out"
echo "splash replaced; it shows on the next restart"
