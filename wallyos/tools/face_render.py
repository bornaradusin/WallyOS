#!/usr/bin/env python3
"""Vector's procedural eyes as the robot draws them: a line-for-line port of the geometry in
cannedAnimLib/proceduralFace/proceduralFaceDrawer.cpp (DrawEye / DrawEyes / GetTransformationMatrix) and
OpenCV's ellipse2Poly. Each eye is built in left-eye terms and the right eye is mirrored (x -> -x) before its
own warp, exactly like the drawer, so a clip whose two eyes aren't mirror images shows it here too.
Not drawn: hot-spot glow, scanlines, noise (they don't change the shape).
Pure Python (the release build has no numpy):
  eye_shapes(left, right, face) -> [(eye_poly, upper_lid_poly, lower_lid_poly)] for the left and right eye
  draw_eyes(canvas, left, right, face, colour, alpha)  onto a gen_wildwest.C canvas
  previews: python3 face_render.py clip <anim json> <out dir>  (PNG per face keyframe)"""
import math

WIDTH, HEIGHT = 184, 96
NOMINAL_EYE_W, NOMINAL_EYE_H = 45, 59               # Vector (not Xray)
EYE_SPACING = 94
ELLIPSE_DELTA = 5
LEFT_X = (WIDTH - EYE_SPACING) // 2
RIGHT_X = LEFT_X + EYE_SPACING
EYE_Y = HEIGHT // 2

# parameter order of leftEye/rightEye in the animation files
(CX, CY, SX, SY, ANG, LIRX, LIRY, UIRX, UIRY, UORX, UORY, LORX, LORY, ULID, UANG, UBEND, LLID, LANG, LBEND) = range(19)

def ROUND(v): return int(math.floor(v + 0.5))

def ellipse2poly(center, axes, angle, arc_start, arc_end, delta):
    """cv::ellipse2Poly (integer centre/axes/angles, as the drawer passes them)"""
    cx, cy = center; ax, ay = int(axes[0]), int(axes[1]); angle = int(angle)
    while angle < 0: angle += 360
    while angle > 360: angle -= 360
    if arc_start > arc_end: arc_start, arc_end = arc_end, arc_start
    while arc_start < 0: arc_start += 360; arc_end += 360
    while arc_end > 360: arc_end -= 360; arc_start -= 360
    if arc_end - arc_start > 360: arc_start, arc_end = 0, 360
    alpha, beta = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    pts = []
    i = arc_start
    while i < arc_end + delta:
        a = min(i, arc_end)
        x = ax * math.cos(math.radians(a)); y = ay * math.sin(math.radians(a))
        p = (ROUND(cx + x * alpha - y * beta), ROUND(cy + x * beta + y * alpha))
        if not pts or p != pts[-1]: pts.append(p)
        i += delta
    if len(pts) == 1: pts.append(pts[0])
    return pts

def transform(angle_deg, sx, sy, tx, ty, x0=0.0, y0=0.0):
    c, s =(math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))) if angle_deg else (1.0, 0.0)
    ax, bx, ay, by = sx * c, sx * s, sy * c, sy * s
    return [[ax, by, (1 - ax) * x0 - by * y0 + tx], [-bx, ay, bx * x0 + (1 - ay) * y0 + ty], [0, 0, 1]]

def matmul(A, B): return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]

def eye_polys(p, right, W_face=None):
    hw, hh = .5 * NOMINAL_EYE_W, .5 * NOMINAL_EYE_H
    ulx, uly = p[UORX] * hw, p[UORY] * hh            # "left" = outer, in left-eye terms
    llx, lly = p[LORX] * hw, p[LORY] * hh
    urx, ury = p[UIRX] * hw, p[UIRY] * hh
    lrx, lry = p[LIRX] * hw, p[LIRY] * hh
    eye = []
    eye += ellipse2poly((ROUND(hw - urx), ROUND(-hh + ury)), (urx, ury), 0, 270, 360, ELLIPSE_DELTA) if urx > 0 and ury > 0 else [(int(hw), int(-hh))]
    eye += ellipse2poly((ROUND(hw - lrx), ROUND(hh - lry)), (lrx, lry), 0, 0, 90, ELLIPSE_DELTA) if lrx > 0 and lry > 0 else [(int(hw), int(hh))]
    eye += ellipse2poly((ROUND(-hw + llx), ROUND(hh - lly)), (llx, lly), 0, 90, 180, ELLIPSE_DELTA) if llx > 0 and lly > 0 else [(int(-hw), int(hh))]
    eye += ellipse2poly((ROUND(-hw + ulx), ROUND(-hh + uly)), (ulx, uly), 0, 180, 270, ELLIPSE_DELTA) if ulx > 0 and uly > 0 else [(int(-hw), int(-hh))]
    # lower lid
    ly = p[LLID] * NOMINAL_EYE_H; a = math.radians(p[LANG]); adj = -hw * math.tan(a)
    low = [(ROUND(hw + 1), ROUND(hh - ly - adj)), (ROUND(hw + 1), ROUND(hh + 1)),
           (ROUND(-hw - 1), ROUND(hh + 1)), (ROUND(-hw - 1), ROUND(hh - ly + adj))]
    yr = p[LBEND] * NOMINAL_EYE_H
    if yr != 0:
        low += ellipse2poly((0, ROUND(hh - ly)), (ROUND(hw / math.cos(a)), yr), p[LANG], 180, 360, ELLIPSE_DELTA)
    # upper lid
    uy = p[ULID] * NOMINAL_EYE_H; a = math.radians(p[UANG]); adj = -hw * math.tan(a)
    up = [(ROUND(-hw - 1), ROUND(-hh + uy + adj)), (ROUND(-hw - 1), ROUND(-hh - 1)),
          (ROUND(hw + 1), ROUND(-hh - 1)), (ROUND(hw + 1), ROUND(-hh + uy - adj))]
    yr = p[UBEND] * NOMINAL_EYE_H
    if yr != 0:
        up += ellipse2poly((0, ROUND(-hh + uy)), (ROUND(hw / math.cos(a)), yr), p[UANG], 0, 180, ELLIPSE_DELTA)
    ex = (RIGHT_X if right else LEFT_X) + p[CX]; ey = EYE_Y + p[CY]
    W = transform(p[ANG], p[SX], p[SY], ex, ey)
    if W_face is not None: W = matmul(W_face, W)
    def warp(poly):
        out = []
        for x, y in poly:
            x = -x if right else x                        # the right eye is the left eye mirrored
            out.append((ROUND(W[0][0] * x + W[0][1] * y + W[0][2]), ROUND(W[1][0] * x + W[1][1] * y + W[1][2])))
        return out
    return warp(eye), warp(up), warp(low)

def face_warp(face):
    ang, fx, fy, fsx, fsy = face
    if abs(ang) < 1e-6 and fx == 0 and fy == 0 and fsx == 1 and fsy == 1: return None
    return transform(ang, fsx, fsy, fx, fy, WIDTH * .5, HEIGHT * .5)

def eye_shapes(left, right, face=(0, 0, 0, 1, 1)):
    Wf = face_warp(face)
    return [eye_polys(left, False, Wf), eye_polys(right, True, Wf)]

def keyframe_face(k):
    return k["leftEye"], k["rightEye"], (k.get("faceAngle", 0), k.get("faceCenterX", 0), k.get("faceCenterY", 0),
                                         k.get("faceScaleX", 1), k.get("faceScaleY", 1))

def draw_eyes(c, left, right, face, col, alpha=1.0, canvas=None):
    """onto a gen_wildwest.C canvas: eye shape minus its lids, as the drawer fills them"""
    if alpha <= 0: return
    C = canvas or type(c)
    m = C()
    for eye, up, low in eye_shapes(left, right, face):
        m.poly(eye, (255, 255, 255))
        m.poly(up, (0, 0, 0)); m.poly(low, (0, 0, 0))
    W = len(m.p) // (3 * HEIGHT)
    for i in range(0, len(m.p), 3):
        a = m.p[i] / 255.0
        if a > 0.004:
            j = i // 3; c.blend(j % W, j // W, col, a * alpha)

if __name__ == "__main__":
    import sys, json, os
    if sys.argv[1] == "clip":                        # PNG per face keyframe (needs Pillow; previews only)
        from PIL import Image, ImageDraw
        d = json.load(open(sys.argv[2])); name = list(d)[0]; os.makedirs(sys.argv[3], exist_ok=True)
        for n, k in enumerate(x for x in d[name] if x["Name"] == "ProceduralFaceKeyFrame"):
            S = 4; im = Image.new("L", (WIDTH * S, HEIGHT * S), 0); dr = ImageDraw.Draw(im)
            for eye, up, low in eye_shapes(*keyframe_face(k)):
                sc = lambda P: [(x * S + S / 2, y * S + S / 2) for x, y in P]
                dr.polygon(sc(eye), fill=255); dr.polygon(sc(up), fill=0); dr.polygon(sc(low), fill=0)
            im.resize((WIDTH, HEIGHT), Image.LANCZOS).save(os.path.join(sys.argv[3], "%04d.png" % n))
