#!/usr/bin/env python3
"""WallyOS: replace WireOS's pre-boot splash with the first frame of Wally's boot screen.

The splash is the 184x96 RGB565 'dev unit' image compiled into /usr/bin/rampost (part of the base
WireOS system, not this build). Only that image's bytes are swapped; the program is unchanged.
A WireOS system update restores the original, so run this again after one.

usage: patch_rampost.py <rampost-in> <rampost-out>
"""
import hashlib, os, subprocess, sys, tempfile

SIZE = 184 * 96 * 2
WIREOS_SPLASH_MD5 = "0cdeb50ac94a3835b51cca9ca8a88cec"   # WireOS logo image inside rampost
HERE = os.path.dirname(os.path.abspath(__file__))

def first_frame():
    with tempfile.TemporaryDirectory() as d:
        raw = os.path.join(d, "boot.raw")
        subprocess.run([sys.executable, os.path.join(HERE, "gen_boot.py"), raw], check=True,
                       stdout=subprocess.DEVNULL)
        return open(raw, "rb").read()[:SIZE]

def main(src, dst):
    b = bytearray(open(src, "rb").read())
    new = first_frame()
    if new in b:
        print("already patched"); open(dst, "wb").write(b); return
    hits = [o for o in range(0, len(b) - SIZE + 1, 4)
            if hashlib.md5(b[o:o + SIZE]).hexdigest() == WIREOS_SPLASH_MD5]
    if len(hits) != 1:
        sys.exit("WireOS splash not found exactly once (%d); not patching" % len(hits))
    b[hits[0]:hits[0] + SIZE] = new
    open(dst, "wb").write(b)
    print("patched at offset", hits[0], "md5", hashlib.md5(b).hexdigest())

if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
