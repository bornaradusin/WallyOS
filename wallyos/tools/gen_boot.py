"""WallyOS boot screen: solar-charge control panel.
Writes boot_anim.raw (Vector 1.0, 184x96) and boot_anim_20.raw beside it (Vector 2.0, 160x80), RGB565
little-endian, 33 ms/frame, loops while loading,
and a preview PNG.  Format from animProcess/src/bootAnim/bootAnim.cpp."""
import os, math, struct, sys, zlib

W, H, N = 184, 96, 120          # 120 frames = 4 s loop
YEL = (255, 200, 0)
AMB = (255, 140, 0)
DIM = (70, 40, 0)

FONT = {  # 3x5
    'W': ["10001", "10001", "10101", "10101", "01010"], 'A': ["010", "101", "111", "101", "101"],
    'L': ["100", "100", "100", "100", "111"], 'Y': ["101", "101", "010", "010", "010"],
    'S': ["011", "100", "010", "001", "110"], 'O': ["010", "101", "101", "101", "010"],
    'R': ["110", "101", "110", "101", "101"], 'C': ["011", "100", "100", "100", "011"],
    'H': ["101", "101", "111", "101", "101"], 'G': ["011", "100", "101", "101", "011"],
    'E': ["111", "100", "110", "100", "111"], ' ': ["000"] * 5,
}

def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def scale(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)

class Frame:
    def __init__(self):
        self.p = [[(0, 0, 0)] * W for _ in range(H)]
    def put(self, x, y, c, a=1.0):
        x, y = int(x), int(y)
        if 0 <= x < W and 0 <= y < H and a > 0:
            self.p[y][x] = lerp(self.p[y][x], c, min(1.0, a))
    def rect(self, x0, y0, x1, y1, c, a=1.0):
        for y in range(y0, y1):
            for x in range(x0, x1):
                self.put(x, y, c, a)
    def outline(self, x0, y0, x1, y1, c):
        for x in range(x0, x1):
            self.put(x, y0, c); self.put(x, y1 - 1, c)
        for y in range(y0, y1):
            self.put(x0, y, c); self.put(x1 - 1, y, c)
    def disc(self, cx, cy, r, c, k=1.0):
        for y in range(int(cy - r - 2), int(cy + r + 3)):
            for x in range(int(cx - r - 2), int(cx + r + 3)):
                d = math.hypot(x + .5 - cx, y + .5 - cy)
                self.put(x, y, c, k * max(0.0, min(1.0, r - d + .5)))
    def line(self, x0, y0, x1, y1, c, w=1.6, k=1.0):
        for y in range(int(min(y0, y1) - 3), int(max(y0, y1) + 4)):
            for x in range(int(min(x0, x1) - 3), int(max(x0, x1) + 4)):
                px, py = x + .5, y + .5
                dx, dy = x1 - x0, y1 - y0
                t = max(0, min(1, ((px - x0) * dx + (py - y0) * dy) / (dx * dx + dy * dy)))
                d = math.hypot(px - x0 - t * dx, py - y0 - t * dy)
                self.put(x, y, c, k * max(0.0, min(1.0, w / 2 - d + .5)))
    def text(self, s, x, y, c, sc=1):
        for ch in s:
            g = FONT[ch]
            for r, row in enumerate(g):
                for col, b in enumerate(row):
                    if b == '1':
                        self.rect(x + col * sc, y + r * sc, x + (col + 1) * sc, y + (r + 1) * sc, c)
            x += (len(g[0]) + 1) * sc

SEG = 8
def draw(f):
    fr = Frame()
    t = f / N
    # control panel frame
    fr.outline(3, 3, W - 3, H - 3, DIM)
    fr.outline(5, 5, W - 5, H - 5, scale(AMB, .35))
    for i in range(6):                      # status pips, chasing
        on = (f // 6 + i) % 6 == 0
        fr.rect(10 + i * 6, 9, 13 + i * 6, 12, AMB if on else DIM)
    # sun: pulsing disc, 8 rays rotating one ray-spacing per loop (seamless)
    cx, cy = 42, 50
    pulse = .85 + .15 * math.sin(2 * math.pi * t * 2)
    fr.disc(cx, cy, 10, YEL, pulse)
    rot = 2 * math.pi / 8 * t
    for k in range(8):
        a = rot + k * 2 * math.pi / 8
        fr.line(cx + 14 * math.cos(a), cy + 14 * math.sin(a),
                cx + 21 * math.cos(a), cy + 21 * math.sin(a), YEL, 2.2, pulse)
    # charge meter (battery), fills left to right
    x0, y0, x1, y1 = 76, 38, 168, 62
    fr.outline(x0, y0, x1, y1, AMB)
    fr.rect(x1, y0 + 8, x1 + 4, y1 - 8, AMB)
    fill_end = 90
    lit = min(SEG, f * SEG / fill_end)
    sw = (x1 - x0 - 4) / SEG
    for s in range(SEG):
        sx0 = int(x0 + 3 + s * sw); sx1 = int(x0 + 3 + (s + 1) * sw) - 2
        if f < fill_end:
            if s < int(lit):
                c, k = YEL, 1.0
            elif s == int(lit):
                c, k = YEL, .25 + .75 * ((f // 4) % 2)   # filling segment blinks
            else:
                c, k = DIM, 1.0
        elif f < 110:
            c, k = YEL, .75 + .25 * math.sin((f - fill_end) / 20 * 2 * math.pi * 2)
        else:
            c, k = YEL, 1 - (f - 110) / 10              # drain, then refill
        fr.rect(sx0, y0 + 3, sx1, y1 - 3, c, k)
    fr.text("SOLAR CHARGE", 76, 28, scale(AMB, .9))
    fr.text("WALLY", 96, 72, YEL, 2)
    return fr

W20, H20 = 160, 80              # Vector 2.0's screen
def shrink(p):
    # area average of a 184x96 picture at 160x80
    def spans(n, m):
        k = n / m
        return [[(a, min((i + 1) * k, a + 1) - max(i * k, a)) for a in range(int(i * k), min(n, math.ceil((i + 1) * k - 1e-9)))]
                for i in range(m)]
    xs, ys, area = spans(W, W20), spans(H, H20), (W / W20) * (H / H20)
    rows = [[[sum(row[a][c] * w for a, w in sp) for c in range(3)] for sp in xs] for row in p]
    return [[tuple(min(255, int(sum(rows[b][x][c] * w for b, w in sp) / area + .5)) for c in range(3)) for x in range(W20)]
            for sp in ys]

def to565(p):
    out = bytearray()
    for row in p:
        for r, g, b in row:
            out += struct.pack('<H', ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3))
    return bytes(out)

def png(frames, path, z=2):
    w = W * z * len(frames) + 4 * (len(frames) - 1)
    raw = b''
    for y in range(H * z):
        r = b'\x00'
        for i, fr in enumerate(frames):
            for x in range(W * z):
                r += bytes(fr.p[y // z][x // z])
            if i < len(frames) - 1:
                r += b'\x40\x40\x40' * 4
        raw += r
    ch = lambda t, b: struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, H * z, 8, 2, 0, 0, 0))
                           + ch(b'IDAT', zlib.compress(raw)) + ch(b'IEND', b''))

def png1(fr, path):
    raw = b''.join(b'\x00' + b''.join(bytes(px) for px in row) for row in fr.p)
    ch = lambda t, b: struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
                           + ch(b'IDAT', zlib.compress(raw)) + ch(b'IEND', b''))

def seq(outdir, name, start, end):
    # frames as a sprite sequence (name_00.png ...) for animations that show the panel on the face
    os.makedirs(os.path.join(outdir, name), exist_ok=True)
    for i, f in enumerate(range(start, end)):
        png1(draw(f), os.path.join(outdir, name, '%s_%03d.png' % (name, i)))
    print(name, end - start, 'frames')

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'seq':
        seq(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])); sys.exit()
    out = sys.argv[1] if len(sys.argv) > 1 else 'boot_anim.raw'
    frames = [draw(f) for f in range(N)]
    open(out, 'wb').write(b''.join(to565(fr.p) for fr in frames))
    out20 = out.replace('.raw', '_20.raw')
    open(out20, 'wb').write(b''.join(to565(shrink(fr.p)) for fr in frames))
    if len(sys.argv) > 2 and sys.argv[2] == 'preview':
        png([frames[i] for i in (5, 45, 85, 100)], out.replace('.raw', '_preview.png'))
    print(out, N, 'frames', N * W * H * 2, 'bytes;', out20, N * W20 * H20 * 2, 'bytes')
