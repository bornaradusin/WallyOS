#!/usr/bin/env python3
""""How does formula one sound" (WallyOS 1.3.5, original moves): race-focused eyes, his face shaking more as the
revs climb, a crisp flick of head and arm (and a tiny jolt of the wheels off the charger) on every gear shift, the
excitement building through the pull-up, then he eases off and beams at the lift-off.
Timed to Play__Wally_Sfx__F1_Car (wallyos/sounds/f1_car.wav, 15.0 s; the owner's recording in Wally's voice).
  gen_f1.py anim    anim_wally_f1_01"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ANIM = "anim_wally_f1_01"
SHIFTS = [2.28, 2.89, 3.84, 5.09, 7.03, 9.77, 12.05, 13.00]
LIFT = 14.28
END = 15.0
# the speed screen behind his eyes (vic-anim wallyFaceFx Speed): builds up, bursts and flashes on every shift,
# slows down after the lift-off
FX = {ANIM: [("SpeedShift", int(round(s * 1000)), 130, 0) for s in SHIFTS]
            + [("Speed", 0, int(round(LIFT * 1000)) + 1200, int(round(LIFT * 1000)))]}

def build_anim():
    from wally_anim import L, Rr, face_keyframes, head_lift, light, body, write, _akf
    from merge_banks import fnv1
    F0 = [0, 0, 0, 1, 1]
    HAPPY = dict(sx=1.24, lLid=.3, lBend=.36)
    ms = lambda t: int(round(t * 1000))
    def race(k):        # focus grows with excitement k 0..1; smaller, narrowed eyes so the speed screen shows round them
        e = dict(uLid=.2 + .14 * k, uAng=8 + 8 * k, sy=.52 - .04 * k, sx=.72 + .04 * k)
        return e, dict(e)   # same values on both eyes: the face drawer mirrors the right one
    WK = [(0, L(), Rr(), F0, 10, 32)]
    def add(t, k, head, lift, jit=0.0, squash=1.0, dy=0.0):
        l, r = race(k)
        if squash != 1.0: l = dict(l, sy=l["sy"] * squash); r = dict(r, sy=r["sy"] * squash)
        WK.append((ms(t), L(**l), Rr(**r), [0, jit, 2 + dy, 1 + .03 * k, 1 + .03 * k], head, lift))
    add(.30, .2, 6, 32)
    # face shakes with the engine (every 66 ms), head creeps back as the revs climb; flick on each shift
    t = .40; marks = sorted(SHIFTS)
    flicks = {round(s, 2) for s in marks}
    while t < LIFT - .05:
        n = sum(1 for s in marks if s <= t)                   # gears done
        k = min(1.0, .25 + n / len(marks) * .75)              # excitement
        prev = max([0.0] + [s for s in marks if s <= t]); nxt = min([LIFT] + [s for s in marks if s > t])
        u = (t - prev) / max(.2, nxt - prev)                  # revs within the gear
        head = 4 + 10 * u + 4 * k
        jit = (1 if int(t / .066) % 2 else -1) * (.4 + 1.4 * k * u)
        near = [s for s in marks if 0 <= t - s < .066]
        if near:   # the shift: eyes squash, head flicks down, arm pops up
            add(t, k, head - 8, 46, 0, .55, 3)
        else:
            add(t, k, head, 32 if u < .9 else 36, jit)
        t += .066
        # land exactly on the next shift
        ns = [s for s in marks if t < s < t + .066]
        if ns: t = ns[0]
    # lift-off: eases off, then beams
    add(LIFT, .6, 8, 32)
    WK.append((ms(LIFT) + 400, L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.04, 1.04], 14, 40))
    WK.append((ms(END), L(**HAPPY), Rr(**HAPPY), [0, 0, -2, 1.03, 1.03], 12, 32))
    WK.append((ms(END) + 500, L(), Rr(), F0, 10, 32))
    dur = WK[-1][0]
    ev = "Play__Wally_Sfx__F1_Car"
    kf = face_keyframes(WK, dur, no_blink=[(0, ms(LIFT))]) + head_lift(WK)
    kf += [_akf(0, ev, fnv1(ev.lower())), light(300, ms(LIFT) - 300, [1.0, 0.1, 0.05])]
    for s in SHIFTS:   # tiny jolt forward and back on each shift (locked on the charger)
        kf.append(body(ms(s), 80, 25, "STRAIGHT")); kf.append(body(ms(s) + 100, 80, -25, "STRAIGHT"))
    write(ANIM, kf, sounds=False)

if __name__ == '__main__':
    build_anim()
