#!/usr/bin/env python3
"""WallyOS: build a WallyOS OTA from the WireOS base OTA.

Unpacks the base OTA, replaces /anki in its system image with the WallyOS build, puts Wally's boot frame in
rampost, sets the WallyOS version, and packs it again exactly like WireOS's ota/Makefile (gzip, then
openssl aes-256-ctr with the published dev OTA password, manifest.ini first in the tar). The boot image is kept
as it is. Needs root (loop mount).

usage: sudo repack_ota.py BASE.ota ANKI_DIR VERSION OUT.ota OTA_PASS_FILE [WALLYOS_VERSION]

VERSION is the robot software version, WireOS style (3.0.2.<N>d): update-engine, vic-cloud and osState read
it as numbers. WALLYOS_VERSION (1.2.0) is the public WallyOS version, written to /etc/wallyos-version.
"""
import configparser, hashlib, os, shutil, stat, subprocess, sys, tempfile

base, anki, version, out, pas = sys.argv[1:6]
wallyos_version = sys.argv[6] if len(sys.argv) > 6 else ""
HERE = os.path.dirname(os.path.abspath(__file__))
BOOT, SYS = "apq8009-robot-boot.img.gz", "apq8009-robot-sysfs.img.gz"

def run(*a, **k):
    print("+", " ".join(a), flush=True)
    return subprocess.run(a, check=True, **k)

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

def fsck_problems(img):
    """e2fsck -fn, read-only: the set of problems it reports (exit 0 = none)"""
    r = subprocess.run(["e2fsck", "-fn", img], capture_output=True, text=True)
    print(r.stdout.strip(), flush=True)
    if r.returncode not in (0, 4): sys.exit("e2fsck failed: %d" % r.returncode)
    return {l.strip() for l in r.stdout.splitlines() if l.rstrip().endswith("? no")}

w = tempfile.mkdtemp(prefix="wallyos-ota-")
mnt = os.path.join(w, "mnt"); os.mkdir(mnt)
try:
    run("tar", "-xf", base, "-C", w)
    names = subprocess.run(["tar", "-tf", base], check=True, capture_output=True, text=True).stdout.split()
    assert names[0] == "manifest.ini" and BOOT in names and SYS in names, names
    m = configparser.ConfigParser(); m.optionxform = str; m.read(os.path.join(w, "manifest.ini"))
    assert m["SYSTEM"]["encryption"] == "1" and m["SYSTEM"]["delta"] == "0", "unexpected base OTA format"

    # system image: decrypt, unpack, check against the manifest
    img = os.path.join(w, "sysfs.img")
    with open(img, "wb") as o:
        p1 = subprocess.Popen(["openssl", "enc", "-d", "-aes-256-ctr", "-md", "md5", "-pass", "file:" + pas,
                               "-in", os.path.join(w, SYS)], stdout=subprocess.PIPE)
        run("gunzip", "-c", stdin=p1.stdout, stdout=o); p1.wait(); assert p1.returncode == 0
    assert os.path.getsize(img) == int(m["SYSTEM"]["bytes"]) and sha256(img) == m["SYSTEM"]["sha256"], \
        "base system image does not match its manifest"
    print("base system image OK:", m["META"]["update_version"])
    base_problems = fsck_problems(img)   # what WireOS's own image already has (e.g. inode bitmap padding)

    run("mount", "-o", "loop", img, mnt)
    try:
        A = os.path.join(mnt, "anki")
        # ownership and modes WireOS gives /anki, reused for the same paths, and as defaults per folder
        stock = {}
        for d, ds, fs in os.walk(A):
            for n in ds + fs:
                p = os.path.join(d, n); st = os.lstat(p)
                stock[os.path.relpath(p, A)] = (st.st_uid, st.st_gid, stat.S_IMODE(st.st_mode))
        top = os.lstat(A)
        print("stock /anki: %d entries, owner %d:%d" % (len(stock), top.st_uid, top.st_gid))
        for n in os.listdir(A):
            p = os.path.join(A, n)
            shutil.rmtree(p) if os.path.isdir(p) and not os.path.islink(p) else os.remove(p)
        run("cp", "-a", anki.rstrip("/") + "/.", A)
        reused = new = 0
        for d, ds, fs in os.walk(A):
            for n in ds + fs:
                p = os.path.join(d, n); rel = os.path.relpath(p, A)
                if rel in stock:
                    uid, gid, mode = stock[rel]; reused += 1
                else:
                    pst = os.lstat(os.path.dirname(p)); uid, gid, mode = pst.st_uid, pst.st_gid, None; new += 1
                os.lchown(p, uid, gid)
                if mode is not None and not os.path.islink(p): os.chmod(p, mode)
        print("WallyOS /anki: %d entries kept WireOS ownership, %d new took their folder's" % (reused, new))

        # Wally's boot frame in rampost (the screen before the boot animation)
        rp = os.path.join(mnt, "usr/bin/rampost"); tmp = os.path.join(w, "rampost")
        run("python3", os.path.join(HERE, "..", "tools", "patch_rampost.py"), rp, tmp)
        shutil.copyfile(tmp, rp)

        # WallyOS version
        code = version.rstrip("d").split(".")[-1]
        def edit(path, fn):
            path = os.path.join(mnt, path.lstrip("/")); s = open(path).read(); open(path, "w").write(fn(s))
        old = m["META"]["update_version"]
        # ro.build.id (v<victor>-<rev>_os<os>-<rev>-<time>) is the version the robot reports over Bluetooth, which the
        # setup pages compare with the newest release; ro.build.fingerprint is the same string (vic-cloud sends it to
        # wire-pod as the firmware version, crash dumps carry it). Both only get the old version swapped inside.
        def ids(s):
            return "".join(l.replace(old, version) if l.startswith(("ro.build.id=", "ro.build.fingerprint=")) else l
                           for l in s.splitlines(True))
        edit("/build.prop", lambda s: ids(s).replace("=" + old + "\n", "=" + version + "\n")
             .replace("ro.build.version.incremental=" + old.rstrip("d").split(".")[-1] + "\n",
                      "ro.build.version.incremental=" + code + "\n"))
        edit("/etc/os-version", lambda s: version + "\n")
        # compat version of the /anki now inside (WireOS's newer toolchain is 210, the 3.0.2.36d base says 209;
        # /anki carries its own libc++, so the base runs it). Only deploy scripts read this file.
        compat = os.path.join(A, "etc/victor-compat-version")
        if os.path.exists(compat):
            shutil.copyfile(compat, os.path.join(mnt, "etc/victor-compat-version"))
        edit("/etc/os-version-code", lambda s: code + "\n")
        if wallyos_version:
            with open(os.path.join(mnt, "etc/wallyos-version"), "w") as f: f.write(wallyos_version + "\n")
        # nightly restart (installs a waiting update) between 00:00 and 00:15 his time; system bases up to 3.0.2.122d
        # still have WireOS's 1 to 5 AM
        def swap(*pairs):
            def fn(s):
                for a, b in pairs:
                    assert a in s or b in s, "rebooter: %r not found" % a
                    s = s.replace(a, b)
                return s
            return fn
        edit("/usr/sbin/rebooter.sh", swap(("REBOOTER_EARLIEST:-3600", "REBOOTER_EARLIEST:-0"),
                                           ("REBOOTER_LATEST:-18000", "REBOOTER_LATEST:-900")))
        edit("/etc/systemd/system/rebooter.timer", swap(("between 1AM and 5AM", "between 00:00 and 00:15"),
                                                        ("*-*-* 01:00:00", "*-*-* 00:00:00")))
        # his time zone can change while he is on (set in wire-pod), which the timer may not notice: it asks every 15
        # minutes and the script goes on only between 00:00 and 00:15 his time, also with an update waiting
        edit("/etc/systemd/system/rebooter.timer", swap(("OnCalendar=*-*-* 00:00:00", "OnCalendar=*-*-* *:00/15:00")))
        gate = "[ $(now_secs) -lt $LATEST ] || exit 0   # not his midnight\n\n"
        first = "if ! os_update_pending; then\n  [ ! -e \"$LOCALTIME_FILE\" ]"
        def add_gate(s):
            assert s.count(first) == 1, "rebooter: start not found"
            return s if gate in s else s.replace(first, gate + first)
        edit("/usr/sbin/rebooter.sh", add_gate)
        # system name: WallyOS instead of the base image's msm-perf (ID stays, in case something reads it)
        osr = os.path.join(mnt, "etc/os-release")
        if os.path.islink(osr):
            l = os.readlink(osr); osr = os.path.join(mnt, l.lstrip("/")) if l.startswith("/") else os.path.join(mnt, "etc", l)
        if os.path.exists(osr):
            pretty = "WallyOS " + (wallyos_version or version)
            lines = [x for x in open(osr).read().splitlines() if not x.startswith(("NAME=", "PRETTY_NAME="))]
            open(osr, "w").write("\n".join(['NAME="WallyOS"', 'PRETTY_NAME="%s"' % pretty] + lines) + "\n")
        bp = open(os.path.join(mnt, "build.prop")).read()
        assert "ro.anki.version=" + version + "\n" in bp, "version not set in build.prop"
        bid = [l for l in bp.splitlines() if l.startswith("ro.build.id=")]
        assert bid and version in bid[0] and old not in bid[0], "version not set in ro.build.id: %s" % bid
        run("sync")
    finally:
        run("umount", mnt)
    # blank the free space (WireOS's deleted /anki is still in it) so the image compresses well
    run("zerofree", img)
    new_problems = fsck_problems(img) - base_problems
    if new_problems: sys.exit("file system problems WallyOS added: %s" % sorted(new_problems))
    print("file system check: nothing new compared with the WireOS image")

    # pack the system image like WireOS's ota/Makefile
    gz = os.path.join(w, "sysfs.img.gz")
    with open(gz, "wb") as o: run("gzip", "-9", "-n", "-c", img, stdout=o)
    run("openssl", "enc", "-aes-256-ctr", "-md", "md5", "-pass", "file:" + pas, "-in", gz, "-out", os.path.join(w, SYS))
    m["META"]["update_version"] = version
    m["SYSTEM"]["bytes"] = str(os.path.getsize(img)); m["SYSTEM"]["sha256"] = sha256(img)
    with open(os.path.join(w, "manifest.ini"), "w") as f:
        for sec in m.sections():
            f.write("[%s]\n" % sec)
            for k, v in m[sec].items(): f.write("%s=%s\n" % (k, v))
    run("tar", "--owner=0", "--group=0", "--mode=0400", "--format=gnu", "-C", w, "-cf", out, "manifest.ini", BOOT, SYS)
    print("wrote", out, os.path.getsize(out), "bytes, version", version)
finally:
    if os.path.ismount(mnt): subprocess.run(["umount", mnt])
    shutil.rmtree(w, ignore_errors=True)
