/**
 * File: wallyFaceFx.cpp
 *
 * Description: WallyOS screen effects drawn onto his rendered face (see wallyFaceFx.h).
 *              Every effect is short and only touches the face picture of the current frame.
 *              Two screens: 184x96 (Vector 1.0) and 160x80 (Vector 2.0). Shapes are drawn on a layer in design
 *              pixels (kW x kH, the 1.0 screen) and Composite fits it to the robot's screen; effects that change the
 *              face picture itself use its real size (f.W x f.H). Never put 1.0 pixel positions on f.img.
 **/

#include "cozmoAnim/animation/wallyFaceFx.h"
#include "cozmoAnim/animation/wallyButterfly.h"
#include "cozmoAnim/animation/wallyLetterFont.h"
#include "cozmoAnim/animation/wallyPlantSign.h"

#include "cannedAnimLib/proceduralFace/proceduralFace.h"
#include "cannedAnimLib/proceduralFace/proceduralFaceDrawer.h"
#include "coretech/common/engine/colorRGBA.h"
#include "coretech/common/shared/math/point.h"
#include "coretech/common/shared/math/rect.h"
#include "coretech/vision/engine/image.h"
#include "util/logging/logging.h"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <dirent.h>
#include <mutex>
#include <sys/stat.h>
#include <unordered_map>
#include <vector>

namespace Anki {
namespace Vector {
namespace WallyFaceFx {

namespace {

enum class Type : uint8_t {
  Glitch, Tremble, Static, Scatter, PowerOff, Black, Flash, Warning, Countdown, Meter, Viewfinder, Shutter, Sparkle,
  PowerOn, Stars, Effort, Treasure, Polaroid, Bell, Bars, LetterIn, LetterRead, LetterOut,
  Hearts, Confetti, Sweat, Frost, Speed, SpeedShift, Blush, Butterfly, Plant
};

struct Item { Type type; int start; int dur; int param; };

#include "cozmoAnim/animation/wallyFaceFxTable.h"

const std::unordered_map<std::string, std::vector<Item>>& Table()
{
  static const std::unordered_map<std::string, std::vector<Item>> kTable = { WALLY_FACE_FX_TABLE };
  return kTable;
}

const char* kPhotoDir     = "/data/data/com.anki.victor/persistent/photos";
const char* kTreasureFile = "/data/data/com.anki.victor/persistent/wally/treasures";

// ---------------------------------------------------------------------------------------------------------------
// helpers

inline float Clamp01(float x) { return x < 0.f ? 0.f : (x > 1.f ? 1.f : x); }
inline float EaseOut(float x) { x = Clamp01(x); return 1.f - (1.f - x) * (1.f - x) * (1.f - x); }
inline float EaseIn(float x)  { x = Clamp01(x); return x * x * x; }
inline float EaseInOut(float x) { x = Clamp01(x); return x < .5f ? 4.f * x * x * x : 1.f - std::pow(-2.f * x + 2.f, 3.f) / 2.f; }

inline u32 Hash(u32 x) { x ^= x >> 16; x *= 0x7feb352d; x ^= x >> 15; x *= 0x846ca68b; x ^= x >> 16; return x; }

struct Rng {
  u32 s;
  explicit Rng(u32 seed) : s(Hash(seed) | 1u) {}
  u32 Next() { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return s; }
  int Range(int lo, int hi) { return lo + (int)(Next() % (u32)(hi - lo + 1)); }   // inclusive
  float Unit() { return (Next() & 0xFFFF) / 65535.f; }
};

u64 NowMs()
{
  using namespace std::chrono;
  return (u64)duration_cast<milliseconds>(steady_clock::now().time_since_epoch()).count();
}

// brightness of row i after his scanlines (same rules as ProceduralFaceDrawer: DrawEye darkens even rows by
// the opacity, ApplyScanlines scales rows with bit 1 set; both follow the scan lines setting)
float RowGain(int i, float op)
{
  const float k = ProceduralFaceDrawer::GetWallyScanlineStrength();
  float g = 1.f;
  if(op > 0.f && (i % 2 == 0)) { g *= (1.f - std::min(1.f, op * k)); }
  if((i & 2) != 0) {
    g *= ProceduralFaceDrawer::WallyScanlineGain(op <= 0.f ? 0.f : std::min(1.f, op));
  }
  return g;
}

// his scanlines darken every other row completely at the default opacity; overlays keep a little light there so
// thin shapes stay readable, like the glow around his eyes
float OverlayRowGain(int i, float op) { return std::max(RowGain(i, op), 0.35f); }

struct Frame {
  Vision::ImageRGB565& img;
  float op;
  u32   frame;     // frame counter for this effect (changes every ~33 ms)
  u8    hue, sat;  // his eye colour
  int   W, H;
};

inline void GetRGB(const Vision::PixelRGB565& p, int& r, int& g, int& b) { r = p.r(); g = p.g(); b = p.b(); }
inline void SetRGB(Vision::PixelRGB565& p, int r, int g, int b)
{
  p.SetValue((u8)std::min(255, std::max(0, r)), (u8)std::min(255, std::max(0, g)), (u8)std::min(255, std::max(0, b)));
}

// the size the effects are designed for (Vector 1.0's screen)
constexpr int kW = 184, kH = 96;
inline float ToDesignX(const Frame& f, float x) { return x * kW / f.W; }
inline float ToDesignY(const Frame& f, float y) { return y * kH / f.H; }

// scratch buffers (one effect frame at a time, vic-anim's face thread)
Vision::Image& Layer()
{
  static Vision::Image s; if(s.GetNumRows() != kH || s.GetNumCols() != kW) { s.Allocate(kH, kW); }
  return s;
}

// a design-size layer at the size of his screen: the layer itself on a 1.0, an area average of it on a 2.0
Vision::Image& Fit(const Frame& f, Vision::Image& layer)
{
  if(layer.GetNumRows() == f.H && layer.GetNumCols() == f.W) { return layer; }
  static Vision::Image s; if(s.GetNumRows() != f.H || s.GetNumCols() != f.W) { s.Allocate(f.H, f.W); }
  const int LH = layer.GetNumRows(), LW = layer.GetNumCols();
  const float ky = (float)LH / f.H, kx = (float)LW / f.W;
  for(int i = 0; i < f.H; ++i) {
    const float y0 = i * ky, y1 = y0 + ky;
    u8* row = s.GetRow(i);
    for(int j = 0; j < f.W; ++j) {
      const float x0 = j * kx, x1 = x0 + kx;
      float sum = 0.f;
      for(int y = (int)y0; y < std::min(LH, (int)std::ceil(y1)); ++y) {
        const u8* src = layer.GetRow(y);
        const float wy = std::min(y1, y + 1.f) - std::max(y0, (float)y);
        for(int x = (int)x0; x < std::min(LW, (int)std::ceil(x1)); ++x) {
          if(src[x]) { sum += src[x] * wy * (std::min(x1, x + 1.f) - std::max(x0, (float)x)); }
        }
      }
      row[j] = (u8)std::min(255.f, sum / (kx * ky) + .5f);
    }
  }
  return s;
}
Vision::ImageRGB565& Tinted(int H, int W)
{
  static Vision::ImageRGB565 s; if(s.GetNumRows() != H || s.GetNumCols() != W) { s.Allocate(H, W); }
  return s;
}
Vision::ImageRGB565& Copy(const Vision::ImageRGB565& src)
{
  static Vision::ImageRGB565 s;
  if(s.GetNumRows() != src.GetNumRows() || s.GetNumCols() != src.GetNumCols()) { s.Allocate(src.GetNumRows(), src.GetNumCols()); }
  for(int i = 0; i < src.GetNumRows(); ++i) {
    std::copy(src.GetRow(i), src.GetRow(i) + src.GetNumCols(), s.GetRow(i));
  }
  return s;
}

void FillBlack(Frame& f) { f.img.FillWith(Vision::PixelRGB(0, 0, 0)); }

// The value layer (0..255, design size) is fitted to his screen and drawn like his eyes: scanlines, a little noise, then his hue/saturation, and blended
// onto the face (brighter wins), scaled by alpha.
void Composite(Frame& f, Vision::Image& design, u8 hue, u8 sat, float alpha)
{
  if(alpha <= 0.f) { return; }
  Vision::Image& layer = Fit(f, design);
  Rng rng(f.frame * 131u + 7u);
  for(int i = 0; i < f.H; ++i) {
    const float g = OverlayRowGain(i, f.op) * alpha;
    u8* row = layer.GetRow(i);
    for(int j = 0; j < f.W; ++j) {
      if(row[j]) {
        const float noise = 0.92f + 0.22f * ((rng.Next() & 0xFF) / 255.f);
        row[j] = (u8)std::min(255.f, row[j] * g * noise);
      }
    }
  }
  auto& tinted = Tinted(f.H, f.W);
  layer.ConvertV2RGB565(hue, sat, tinted);
  for(int i = 0; i < f.H; ++i) {
    const u8* l = layer.GetRow(i);
    const Vision::PixelRGB565* src = tinted.GetRow(i);
    Vision::PixelRGB565* dst = f.img.GetRow(i);
    for(int j = 0; j < f.W; ++j) {
      if(l[j]) {
        int r, g, b, r2, g2, b2;
        GetRGB(dst[j], r, g, b); GetRGB(src[j], r2, g2, b2);
        SetRGB(dst[j], std::max(r, r2), std::max(g, g2), std::max(b, b2));
      }
    }
  }
}

void ClearLayer(Vision::Image& layer) { layer.FillWith(0); }
const ColorRGBA kV255((u8)255, (u8)255, (u8)255);
inline ColorRGBA V(int v) { const u8 x = (u8)std::min(255, std::max(0, v)); return ColorRGBA(x, x, x); }

void DrawTextCentered(Vision::Image& layer, const std::string& s, float cx, float baseline, float scale, int thick, int v)
{
  const Vec2f sz = Vision::Image::GetTextSize(s, scale, thick);
  layer.DrawText(Point2f(cx - sz.x() * .5f, baseline), s, V(v), scale, false, thick);
}

// ---------------------------------------------------------------------------------------------------------------
// effects

void Glitch(Frame& f, int t, int d)
{
  const auto& src = Copy(f.img);
  const u32 step = (u32)t / 45u;
  Rng rng(step * 7919u + 11u);
  const int strips = rng.Range(4, 7);
  for(int s = 0; s < strips; ++s) {
    const int y0 = rng.Range(0, f.H - 1), h = rng.Range(2, 9), dx = rng.Range(-28, 28);
    const bool flicker = (rng.Next() % 3u) == 0u;
    for(int y = y0; y < std::min(f.H, y0 + h); ++y) {
      const Vision::PixelRGB565* srow = src.GetRow(y);
      Vision::PixelRGB565* drow = f.img.GetRow(y);
      const float gain = OverlayRowGain(y, f.op);
      for(int x = 0; x < f.W; ++x) {
        const int sx = x - dx;
        int r = 0, g = 0, b = 0;
        if(sx >= 0 && sx < f.W) { GetRGB(srow[sx], r, g, b); }
        if(flicker) {            // a white tear
          r += (int)((255 - r) * .6f * gain); g += (int)((255 - g) * .6f * gain); b += (int)((255 - b) * .6f * gain);
        }
        SetRGB(drow[x], r, g, b);
      }
    }
  }
  if(t < 70) {                     // the first flash
    for(int i = 0; i < f.H; ++i) {
      const float a = .35f * OverlayRowGain(i, f.op);
      Vision::PixelRGB565* row = f.img.GetRow(i);
      for(int j = 0; j < f.W; ++j) {
        int r, g, b; GetRGB(row[j], r, g, b);
        SetRGB(row[j], r + (int)((255 - r) * a), g + (int)((255 - g) * a), b + (int)((255 - b) * a));
      }
    }
  }
  (void)d;
}

void Shift(Frame& f, int dx, int dy)
{
  if(dx == 0 && dy == 0) { return; }
  const auto& src = Copy(f.img);
  for(int y = 0; y < f.H; ++y) {
    Vision::PixelRGB565* drow = f.img.GetRow(y);
    const int sy = y - dy;
    for(int x = 0; x < f.W; ++x) {
      const int sx = x - dx;
      if(sy >= 0 && sy < f.H && sx >= 0 && sx < f.W) { drow[x] = src.GetRow(sy)[sx]; }
      else { SetRGB(drow[x], 0, 0, 0); }
    }
  }
}

void Tremble(Frame& f, int t, int amp)
{
  Rng rng((u32)t / 33u * 31u + 5u);
  const int a = std::max(1, amp);
  Shift(f, rng.Range(-a, a), (rng.Next() & 1u) ? ((rng.Next() & 1u) ? 1 : -1) : 0);
}

void Static(Frame& f, int t, int d)
{
  const float a = std::pow(1.f - Clamp01((float)t / d), 1.5f);
  Rng rng((u32)t / 16u * 977u + 3u);
  const int band = (t / 4) % f.H;
  for(int i = 0; i < f.H; ++i) {
    const float gain = RowGain(i, f.op) * .6f + .4f;
    const float bandBoost = (std::abs(i - band) < 5) ? 1.3f : 1.f;
    Vision::PixelRGB565* row = f.img.GetRow(i);
    for(int j = 0; j < f.W; ++j) {
      const int n = (int)((rng.Next() & 0xFF) * a * .9f * gain * bandBoost);
      int r, g, b; GetRGB(row[j], r, g, b);
      const float keep = 1.f - a * .45f;           // his eyes show through
      SetRGB(row[j], std::max((int)(r * keep), n), std::max((int)(g * keep), n), std::max((int)(b * keep), n));
    }
  }
}

void Scatter(Frame& f, int t, int d)
{
  float s;
  if(t < 120)      { s = EaseOut(t / 120.f); }
  else if(t < 250) { s = 1.f; }
  else             { s = 1.f - EaseInOut((t - 250.f) / std::max(1, d - 250)); }
  const auto& src = Copy(f.img);
  FillBlack(f);
  const int B = 3;
  const float cx = f.W * .5f, cy = f.H * .5f;
  for(int by = 0; by < f.H; by += B) {
    for(int bx = 0; bx < f.W; bx += B) {
      bool lit = false;
      for(int y = by; y < std::min(f.H, by + B) && !lit; ++y) {
        for(int x = bx; x < std::min(f.W, bx + B); ++x) {
          int r, g, b; GetRGB(src.GetRow(y)[x], r, g, b);
          if(std::max(r, std::max(g, b)) > 20) { lit = true; break; }
        }
      }
      if(!lit) { continue; }
      const u32 h = Hash((u32)(by * 1000 + bx));
      float vx = bx + B * .5f - cx, vy = (by + B * .5f - cy) * 1.4f;
      const float len = std::max(1.f, std::sqrt(vx * vx + vy * vy));
      vx /= len; vy /= len;
      const float mag = 16.f + (h % 32u);
      const float jx = (float)((int)((h >> 8) % 15u) - 7), jy = (float)((int)((h >> 16) % 15u) - 7);
      const int ox = (int)std::lround((vx * mag + jx) * s), oy = (int)std::lround((vy * mag * .7f + jy) * s);
      if(s > .3f && ((h >> 24) % 10u) == 0u && ((t / 66) & 1)) { continue; }   // a few pieces flicker
      for(int y = by; y < std::min(f.H, by + B); ++y) {
        const int ty = y + oy; if(ty < 0 || ty >= f.H) { continue; }
        for(int x = bx; x < std::min(f.W, bx + B); ++x) {
          const int tx = x + ox; if(tx < 0 || tx >= f.W) { continue; }
          f.img.GetRow(ty)[tx] = src.GetRow(y)[x];
        }
      }
    }
  }
}

void DrawDot(Frame& f, float cx, float cy, float radius, float bright)
{
  for(int y = std::max(0, (int)(cy - radius - 3)); y <= std::min(f.H - 1, (int)(cy + radius + 3)); ++y) {
    Vision::PixelRGB565* row = f.img.GetRow(y);
    for(int x = std::max(0, (int)(cx - radius - 3)); x <= std::min(f.W - 1, (int)(cx + radius + 3)); ++x) {
      const float dd = std::sqrt((x - cx) * (x - cx) + (y - cy) * (y - cy));
      float v = dd <= radius ? 1.f : std::max(0.f, 1.f - (dd - radius) / 3.f) * .45f;   // dot + glow
      v *= bright;
      if(v > 0.f) { SetRGB(row[x], (int)(255 * v), (int)(250 * v), (int)(240 * v)); }
    }
  }
}

// old TV: the picture squashes to a bright line, the line to a dot, the dot fades
void PowerOff(Frame& f, int t, int d)
{
  const int a = (int)(d * .38f), b = (int)(d * .3f);
  const float cy = f.H * .5f, cx = f.W * .5f;
  if(t < a) {
    const float k = EaseIn((float)t / a);
    const float sy = 1.f - .97f * k, white = .75f * k;
    const auto& src = Copy(f.img);
    for(int y = 0; y < f.H; ++y) {
      Vision::PixelRGB565* drow = f.img.GetRow(y);
      const int sy_i = (int)std::lround(cy + (y - cy) / sy);
      for(int x = 0; x < f.W; ++x) {
        if(sy_i < 0 || sy_i >= f.H) { SetRGB(drow[x], 0, 0, 0); continue; }
        int r, g, bb; GetRGB(src.GetRow(sy_i)[x], r, g, bb);
        SetRGB(drow[x], r + (int)((255 - r) * white), g + (int)((255 - g) * white), bb + (int)((255 - bb) * white));
      }
    }
  } else if(t < a + b) {
    const float k = EaseIn((float)(t - a) / b);
    const float half = cx * (1.f - k) * (1.f - k) + 3.f;
    FillBlack(f);
    for(int y = (int)cy - 1; y <= (int)cy + 1; ++y) {
      const float v = (y == (int)cy) ? 1.f : .45f;
      Vision::PixelRGB565* row = f.img.GetRow(y);
      for(int x = std::max(0, (int)(cx - half)); x < std::min(f.W, (int)(cx + half)); ++x) {
        SetRGB(row[x], (int)(240 * v), (int)(240 * v), (int)(255 * v));
      }
    }
  } else {
    const float k = Clamp01((float)(t - a - b) / std::max(1, d - a - b));
    FillBlack(f);
    DrawDot(f, cx, cy, 2.5f * (1.f - k) + .5f, 1.f - .7f * k);
  }
}

void PowerOn(Frame& f, int t, int d)
{
  // dark, a dot, a line, then the picture opens up from the line with a flicker
  const int dot = (int)(d * .2f), line = (int)(d * .3f), open = (int)(d * .35f);
  const float cy = f.H * .5f, cx = f.W * .5f;
  if(t < dot) {
    FillBlack(f); DrawDot(f, cx, cy, 2.5f * EaseOut((float)t / dot) + .5f, .5f + .5f * EaseOut((float)t / dot));
  } else if(t < dot + line) {
    const float k = EaseOut((float)(t - dot) / line);
    const float half = cx * k + 3.f;
    FillBlack(f);
    for(int y = (int)cy - 1; y <= (int)cy + 1; ++y) {
      const float v = (y == (int)cy) ? 1.f : .45f;
      Vision::PixelRGB565* row = f.img.GetRow(y);
      for(int x = std::max(0, (int)(cx - half)); x < std::min(f.W, (int)(cx + half)); ++x) {
        SetRGB(row[x], (int)(240 * v), (int)(240 * v), (int)(255 * v));
      }
    }
  } else if(t < dot + line + open) {
    const float k = EaseOut((float)(t - dot - line) / open);
    const float sy = .03f + .97f * k, white = .75f * (1.f - k);
    const auto& src = Copy(f.img);
    for(int y = 0; y < f.H; ++y) {
      Vision::PixelRGB565* drow = f.img.GetRow(y);
      const int sy_i = (int)std::lround(cy + (y - cy) / sy);
      for(int x = 0; x < f.W; ++x) {
        if(sy_i < 0 || sy_i >= f.H) { SetRGB(drow[x], 0, 0, 0); continue; }
        int r, g, b; GetRGB(src.GetRow(sy_i)[x], r, g, b);
        SetRGB(drow[x], r + (int)((255 - r) * white), g + (int)((255 - g) * white), b + (int)((255 - b) * white));
      }
    }
  } else {
    // a couple of flickers as it warms up
    const int ft = t - dot - line - open;
    if((ft > 40 && ft < 80) || (ft > 150 && ft < 175)) {
      for(int i = 0; i < f.H; ++i) {
        Vision::PixelRGB565* row = f.img.GetRow(i);
        for(int j = 0; j < f.W; ++j) { int r, g, b; GetRGB(row[j], r, g, b); SetRGB(row[j], r / 3, g / 3, b / 3); }
      }
    }
  }
}

void Flash(Frame& f, int t, int d)
{
  const float k = Clamp01((float)t / d);
  const float a = (1.f - k) * (1.f - k);
  const float cx = f.W * .5f, cy = f.H * .5f, maxD = std::sqrt(cx * cx + cy * cy);
  const float ring = maxD * EaseOut(k * 2.5f);
  for(int y = 0; y < f.H; ++y) {
    Vision::PixelRGB565* row = f.img.GetRow(y);
    const float rg = RowGain(y, f.op) * .5f + .5f;
    for(int x = 0; x < f.W; ++x) {
      const float dd = std::sqrt((x - cx) * (x - cx) + (y - cy) * (y - cy));
      float v = a * (1.f - .55f * dd / maxD);
      const float rr = std::abs(dd - ring);
      const float ringV = (k < .4f && rr < 4.f) ? (1.f - rr / 4.f) * (1.f - k / .4f) : 0.f;   // shock ring
      v = std::max(0.f, v) * rg;
      SetRGB(row[x], (int)(255 * v + 255 * ringV), (int)(235 * v + 150 * ringV), (int)(200 * v + 40 * ringV));
    }
  }
}

void Warning(Frame& f, int t, int d)
{
  const bool on = ((t / 250) % 2) == 0;
  auto& layer = Layer();
  if(on) {
    // dark red screen, bright border, WARNING
    for(int i = 0; i < f.H; ++i) {
      const float g = OverlayRowGain(i, f.op);
      Vision::PixelRGB565* row = f.img.GetRow(i);
      for(int j = 0; j < f.W; ++j) { SetRGB(row[j], (int)(70 * g), 0, 0); }
    }
    ClearLayer(layer);
    layer.DrawRect(Rectangle<s32>(2, 2, kW - 5, kH - 5), kV255, 3);
    // warning triangle
    std::vector<Point2i> tri = { Point2i(kW / 2, 8), Point2i(kW / 2 - 13, 31), Point2i(kW / 2 + 13, 31) };
    layer.DrawFilledConvexPolygon(tri, kV255);
    Composite(f, layer, 0, 255, 1.f);
    ClearLayer(layer);
    layer.DrawFilledRect(Rectangle<s32>(kW / 2 - 1, 15, 3, 9), kV255);
    layer.DrawFilledRect(Rectangle<s32>(kW / 2 - 1, 26, 3, 3), kV255);
    const auto& cut = Fit(f, layer);
    for(int i = 0; i < f.H; ++i) {   // the "!" is cut out of the triangle
      const u8* l = cut.GetRow(i); Vision::PixelRGB565* row = f.img.GetRow(i);
      for(int j = 0; j < f.W; ++j) { if(l[j] > 127) { SetRGB(row[j], 50, 0, 0); } }
    }
    ClearLayer(layer);
    DrawTextCentered(layer, "WARNING", kW * .5f, 62.f, 1.05f, 2, 255);
    DrawTextCentered(layer, "SELF-DESTRUCT", kW * .5f, 84.f, .5f, 1, 230);
    Composite(f, layer, 0, 40, 1.f);      // nearly white text
  } else {
    ClearLayer(layer);
    layer.DrawRect(Rectangle<s32>(2, 2, kW - 5, kH - 5), kV255, 2);
    Composite(f, layer, 0, 255, .8f);
  }
  (void)d;
}

void Countdown(Frame& f, int t, int d, int from)
{
  const int n = std::max(1, from - t / 1000);
  const int local = t % 1000;
  // his eyes fade away as the countdown starts
  const float eyes = (t < 250) ? 1.f - t / 250.f : 0.f;
  for(int i = 0; i < f.H; ++i) {
    Vision::PixelRGB565* row = f.img.GetRow(i);
    for(int j = 0; j < f.W; ++j) { int r, g, b; GetRGB(row[j], r, g, b); SetRGB(row[j], (int)(r * eyes), (int)(g * eyes), (int)(b * eyes)); }
  }
  auto& layer = Layer();
  ClearLayer(layer);
  const float pop = 1.f + .28f * (1.f - EaseOut(local / 160.f));
  const float scale = 2.5f * pop;
  const int thick = 6;
  const std::string s = std::to_string(n);
  const Vec2f sz = Vision::Image::GetTextSize(s, scale, thick);
  layer.DrawText(Point2f(kW * .5f - sz.x() * .5f, kH * .5f + sz.y() * .5f), s, kV255, scale, false, thick);
  // a ring of ticks that empties through the second
  const int ticks = 12, lit = ticks - (local * ticks) / 1000;
  for(int k = 0; k < lit; ++k) {
    const float ang = -1.5708f + k * 6.2832f / ticks;
    const float r1 = 40.f, r2 = 45.f;
    layer.DrawLine(Point2f(kW * .5f + r1 * std::cos(ang), kH * .5f + r1 * std::sin(ang)),
                   Point2f(kW * .5f + r2 * std::cos(ang), kH * .5f + r2 * std::sin(ang)), V(150), 2);
  }
  const bool red = (n <= 3);
  Composite(f, layer, red ? 0 : f.hue, red ? 255 : f.sat, 1.f);
  (void)d;
}

void Meter(Frame& f, int t, int d, int segs)
{
  const float alpha = std::min(Clamp01(t / 600.f), Clamp01((d - t) / 800.f));
  auto& layer = Layer();
  ClearLayer(layer);
  const int x0 = 63, y0 = 77, w = 56, h = 15;
  layer.DrawRect(Rectangle<s32>(x0, y0, w, h), V(210), 2);
  layer.DrawFilledRect(Rectangle<s32>(x0 + w + 1, y0 + 4, 3, h - 8), V(210));
  for(int k = 1; k <= std::min(5, segs); ++k) {
    const int on = 800 + k * 450;
    if(t < on) { break; }
    int v = (t - on < 150) ? 255 : 205;
    if(k == segs && t > 800 + segs * 450 + 400) {    // the last one breathes: charging
      v = 160 + (int)(70 * (.5f + .5f * std::sin((t - on) * .006f)));
    }
    layer.DrawFilledRect(Rectangle<s32>(x0 + 4 + (k - 1) * 10, y0 + 4, 8, h - 8), V(v));
  }
  const bool low = (segs <= 1);
  Composite(f, layer, low ? 0 : f.hue, low ? 255 : f.sat, alpha);
}

void Viewfinder(Frame& f, int t)
{
  auto& layer = Layer();
  ClearLayer(layer);
  const int in = 5, arm = 16, th = 2;
  const int L = in, R = kW - in - 1, T = in, B = kH - in - 1;
  auto bracket = [&](int x, int y, int dx, int dy) {
    layer.DrawFilledRect(Rectangle<s32>(dx > 0 ? x : x - arm + 1, y, arm, th), kV255);
    layer.DrawFilledRect(Rectangle<s32>(x, dy > 0 ? y : y - arm + 1, th, arm), kV255);
  };
  bracket(L, T, 1, 1); bracket(R - th + 1, T, -1, 1); bracket(L, B - th + 1, 1, -1); bracket(R - th + 1, B - th + 1, -1, -1);
  Composite(f, layer, 0, 0, .9f);       // white corners
  if((t % 1000) < 600) {
    ClearLayer(layer);
    layer.DrawFilledCircle(Point2f(17.f, 16.f), kV255, 4);
    Composite(f, layer, 0, 255, 1.f);   // red recording dot
  }
}

void Shutter(Frame& f, int t, int d)
{
  float c;
  if(t < 150)      { c = EaseIn(t / 150.f); }
  else if(t < 210) { c = 1.f; }
  else             { c = 1.f - EaseOut((t - 210.f) / std::max(1, d - 210)); }
  const int cover = (int)std::lround(c * f.H * .5f);
  for(int y = 0; y < f.H; ++y) {
    Vision::PixelRGB565* row = f.img.GetRow(y);
    if(y < cover || y >= f.H - cover) {
      for(int x = 0; x < f.W; ++x) { SetRGB(row[x], 0, 0, 0); }
    }
  }
  if(t >= 210 && t < 320) {               // the flash
    const float a = .55f * (1.f - (t - 210) / 110.f);
    for(int y = 0; y < f.H; ++y) {
      const float g = a * OverlayRowGain(y, f.op);
      Vision::PixelRGB565* row = f.img.GetRow(y);
      for(int x = 0; x < f.W; ++x) {
        int r, gg, b; GetRGB(row[x], r, gg, b);
        SetRGB(row[x], r + (int)((255 - r) * g), gg + (int)((255 - gg) * g), b + (int)((255 - b) * g));
      }
    }
  }
}

// top-right corner of the eye on the right of the screen (follows the eye as it moves), in design pixels
bool EyeCorner(Frame& f, float& x, float& y)
{
  int minY = f.H, maxX = -1;
  for(int i = 0; i < f.H; ++i) {
    const Vision::PixelRGB565* row = f.img.GetRow(i);
    for(int j = f.W / 2; j < f.W; ++j) {
      int r, g, b; GetRGB(row[j], r, g, b);
      if(std::max(r, std::max(g, b)) > 60) { minY = std::min(minY, i); maxX = std::max(maxX, j); }
    }
  }
  if(maxX < 0) { return false; }
  x = ToDesignX(f, (float)maxX) - 4.f; y = ToDesignY(f, (float)minY) + 4.f;
  return true;
}

void Star4(Vision::Image& layer, float cx, float cy, float L, float rot, int v)
{
  if(L < .8f) { return; }
  for(int k = 0; k < 4; ++k) {
    const float a = rot + k * 1.5708f;
    layer.DrawLine(Point2f(cx, cy), Point2f(cx + L * std::cos(a), cy + L * std::sin(a)), V(v), L > 5.f ? 2 : 1);
    const float a2 = a + .7854f, l2 = L * .4f;
    layer.DrawLine(Point2f(cx, cy), Point2f(cx + l2 * std::cos(a2), cy + l2 * std::sin(a2)), V(v * 3 / 4), 1);
  }
  layer.DrawFilledCircle(Point2f(cx, cy), V(v), std::max(1, (int)(L / 4.f)));
}

void Sparkle(Frame& f, int t, int d)
{
  float x = kW * .78f, y = 18.f;
  EyeCorner(f, x, y);
  x = std::min((float)kW - 10.f, std::max(10.f, x)); y = std::min((float)kH - 10.f, std::max(10.f, y));
  const float u = (float)t / d;
  float s;
  if(u < .28f)      { s = EaseOut(u / .28f); }
  else if(u < .6f)  { s = 1.f + .08f * std::sin((u - .28f) * 40.f); }
  else              { s = 1.f - EaseIn((u - .6f) / .4f); }
  auto& layer = Layer();
  ClearLayer(layer);
  Star4(layer, x, y, 8.f * s, .35f * u, 255);                          // ~16 px across
  if(u > .3f && u < .8f) {                                             // a second little glint
    const float s2 = std::sin((u - .3f) / .5f * 3.1416f);
    Star4(layer, x - 11.f, y + 9.f, 4.f * s2, 0.f, 220);
  }
  Composite(f, layer, f.hue, (u8)(f.sat * .3f), 1.f);
}

void Stars(Frame& f, int t, int d, int count)
{
  const float alpha = std::min(Clamp01(t / 1500.f), Clamp01((d - t) / 1500.f));
  auto& layer = Layer();
  ClearLayer(layer);
  const int n = std::max(3, std::min(8, count));
  for(int i = 0; i < n; ++i) {
    const u32 h = Hash((u32)i * 2654435761u + 17u);
    const float x = 14.f + (h % 156u), y = 4.f + ((h >> 8) % 16u);
    const float ph = ((h >> 16) % 628u) / 100.f, period = 900.f + (h >> 24) % 900u;
    const float tw = .5f + .5f * std::sin(t * 6.2832f / period + ph);
    if(((h >> 20) & 1u) && tw > .7f) { Star4(layer, x, y, 2.f + 2.f * tw, 0.f, (int)(150 + 105 * tw)); }
    else { layer.DrawFilledCircle(Point2f(x, y), V((int)(90 + 140 * tw)), 1); }
  }
  Composite(f, layer, f.hue, (u8)(f.sat * .25f), alpha);
}

void Effort(Frame& f, int t, int d)
{
  const float alpha = std::min(Clamp01(t / 300.f), Clamp01((d - t) / 400.f));
  const float strain = Clamp01(t / (d * .65f));
  float level = EaseOut(strain) * (.88f + .08f * std::sin(t * .045f) + .04f * std::sin(t * .13f));
  const bool done = t > d * .68f;
  if(done) { level = 1.f; }
  auto& layer = Layer();
  ClearLayer(layer);
  const int x0 = 167, y0 = 18, w = 9, h = 60;
  layer.DrawRect(Rectangle<s32>(x0, y0, w, h), V(200), 1);
  const int fill = (int)((h - 4) * level);
  layer.DrawFilledRect(Rectangle<s32>(x0 + 2, y0 + h - 2 - fill, w - 4, fill), V(done && ((t / 120) & 1) ? 255 : 210));
  Composite(f, layer, f.hue, f.sat, alpha);
  if(level > .8f) {                               // the top glows red while he strains
    ClearLayer(layer);
    layer.DrawFilledRect(Rectangle<s32>(x0 + 2, y0 + 2, w - 4, std::max(1, (int)((h - 4) * .2f))), V(255));
    Composite(f, layer, 0, 255, alpha * (done ? .5f : 1.f));
  }
}

int g_treasureFrom = 0;
void TreasureStart()
{
  int n = 0;
  if(FILE* fp = fopen(kTreasureFile, "r")) { if(fscanf(fp, "%d", &n) != 1) { n = 0; } fclose(fp); }
  g_treasureFrom = std::max(0, n);
  if(FILE* fp = fopen(kTreasureFile, "w")) { fprintf(fp, "%d\n", g_treasureFrom + 1); fclose(fp); }
  LOG_WARNING("WallyFaceFx.Treasure", "treasures found: %d", g_treasureFrom + 1);
}

void FiveStar(Vision::Image& layer, float cx, float cy, float R, int v)
{
  const float r = R * .42f;
  std::vector<Point2i> inner;
  for(int k = 0; k < 5; ++k) {
    const float a = -1.5708f + k * 1.2566f + .6283f;
    inner.push_back(Point2i((int)std::lround(cx + r * std::cos(a)), (int)std::lround(cy + r * std::sin(a))));
  }
  layer.DrawFilledConvexPolygon(inner, V(v));
  for(int k = 0; k < 5; ++k) {
    const float a = -1.5708f + k * 1.2566f;
    std::vector<Point2i> tri = { Point2i((int)std::lround(cx + R * std::cos(a)), (int)std::lround(cy + R * std::sin(a))),
                                 inner[(k + 4) % 5], inner[k] };
    layer.DrawFilledConvexPolygon(tri, V(v));
  }
}

void Treasure(Frame& f, int t, int d)
{
  const float alpha = std::min(Clamp01(t / 300.f), Clamp01((d - t) / 400.f));
  const bool ticked = t >= 700;
  const int n = g_treasureFrom + (ticked ? 1 : 0);
  const float pop = ticked ? 1.f + .3f * (1.f - EaseOut((t - 700) / 220.f)) : 1.f;
  auto& layer = Layer();
  ClearLayer(layer);
  const std::string s = std::to_string(n);
  const float scale = .85f * pop;
  const Vec2f sz = Vision::Image::GetTextSize(s, scale, 2);
  const float total = 18.f + 5.f + sz.x();
  const float x0 = kW * .5f - total * .5f;
  FiveStar(layer, x0 + 9.f, 82.f, 9.f * (ticked ? pop : 1.f), 255);
  layer.DrawText(Point2f(x0 + 23.f, 82.f + sz.y() * .5f), s, V(235), scale, false, 2);
  Composite(f, layer, f.hue, f.sat, alpha);
}

// the newest photo thumbnail he took (persistent/photos/*thm.jpg), shrunk to the polaroid window
Vision::ImageRGB g_polaroid;
void PolaroidStart()
{
  g_polaroid = Vision::ImageRGB();
  std::string best; time_t bestT = 0;
  if(DIR* dir = opendir(kPhotoDir)) {
    while(dirent* e = readdir(dir)) {
      const std::string n = e->d_name;
      if(n.find("thm.") == std::string::npos) { continue; }
      const std::string p = std::string(kPhotoDir) + "/" + n;
      struct stat st;
      if(stat(p.c_str(), &st) == 0 && st.st_mtime >= bestT) { bestT = st.st_mtime; best = p; }
    }
    closedir(dir);
  }
  if(best.empty()) { LOG_WARNING("WallyFaceFx.Polaroid.NoPhoto", "no thumbnail in %s", kPhotoDir); return; }
  Vision::ImageRGB img;
  if(img.Load(best) != RESULT_OK || img.IsEmpty()) { LOG_WARNING("WallyFaceFx.Polaroid.LoadFailed", "%s", best.c_str()); return; }
  g_polaroid.Allocate(30, 44);
  img.Resize(g_polaroid, Vision::ResizeMethod::Linear);
}

void Polaroid(Frame& f, int t, int d)
{
  const float in = EaseOut(t / 450.f);
  const float alpha = std::min(Clamp01(t / 300.f), Clamp01((d - t) / 500.f));
  const int fw = 50, fh = 44;
  const int fx0 = 124 + (int)std::lround((1.f - in) * 70.f), fy0 = 22 - (int)std::lround(std::sin(t * .004f) * 1.5f);
  for(int sy = 0; sy < f.H; ++sy) {                                      // screen pixels; x, y: design pixels in the card
    const int y = (int)ToDesignY(f, sy + .5f) - fy0; if(y < 0 || y >= fh) { continue; }
    const float g = OverlayRowGain(sy, f.op) * alpha;
    Vision::PixelRGB565* row = f.img.GetRow(sy);
    for(int sx = 0; sx < f.W; ++sx) {
      const int x = (int)ToDesignX(f, sx + .5f) - fx0; if(x < 0 || x >= fw) { continue; }
      int r = 235, gg = 232, b = 222;                                   // the white frame
      const int px = x - 3, py = y - 3;
      if(px >= 0 && px < 44 && py >= 0 && py < 30) {                     // the photo
        if(!g_polaroid.IsEmpty()) {
          const auto& p = g_polaroid.GetRow(py)[px];
          r = p.r(); gg = p.g(); b = p.b();
        } else { r = gg = b = 40; }
      }
      int r0, g0, b0; GetRGB(row[sx], r0, g0, b0);
      SetRGB(row[sx], (int)(r0 + (r * g - r0) * alpha), (int)(g0 + (gg * g - g0) * alpha), (int)(b0 + (b * g - b0) * alpha));
    }
  }
}

void Bell(Frame& f, int t, int d)
{
  const float alpha = std::min(Clamp01(t / 200.f), Clamp01((d - t) / 300.f));
  const float decay = 1.f - .6f * Clamp01((float)t / d);
  const float ang = .55f * std::sin(t * 6.2832f / 320.f) * decay;
  const float px = kW * .5f, py = 2.f;
  auto rot = [&](float x, float y) {
    const float dx = x - px, dy = y - py;
    return Point2i((int)std::lround(px + dx * std::cos(ang) - dy * std::sin(ang)),
                   (int)std::lround(py + dx * std::sin(ang) + dy * std::cos(ang)));
  };
  auto& layer = Layer();
  ClearLayer(layer);
  // bell body: dome + flared skirt, clapper below
  std::vector<Point2i> body = { rot(px - 5, py + 5), rot(px + 5, py + 5), rot(px + 8, py + 15), rot(px + 11, py + 19),
                                rot(px - 11, py + 19), rot(px - 8, py + 15) };
  layer.DrawFilledConvexPolygon(body, V(235));
  const Point2i top = rot(px, py + 5);
  layer.DrawFilledCircle(Point2f((float)top.x(), (float)top.y()), V(235), 5);
  const Point2i cl = rot(px + 5.f * std::sin(ang * 2.f), py + 22);
  layer.DrawFilledCircle(Point2f((float)cl.x(), (float)cl.y()), V(255), 2);
  // ring lines at the ends of the swing
  if(std::abs(ang) > .35f * decay) {
    const float side = ang > 0 ? -1.f : 1.f;
    for(int k = 0; k < 3; ++k) {
      const float a = -.5f + k * .5f;
      const float bx = px + side * 17.f, by = py + 12.f;
      layer.DrawLine(Point2f(bx + side * 2.f * std::cos(a), by + 2.f * std::sin(a)),
                     Point2f(bx + side * 7.f * std::cos(a), by + 7.f * std::sin(a)), V(200), 1);
    }
  }
  Composite(f, layer, f.hue, f.sat, alpha);
}

// music bars: new heights on every dance move (each move starts on a beat), falling back until the next one
float g_barsAlpha = 0.f;
void Bars(Frame& f, int t, u32 instance)
{
  auto& layer = Layer();
  ClearLayer(layer);
  const int n = 7, bw = 7, gap = 4;
  const int x0 = (int)(kW * .5f) - (n * bw + (n - 1) * gap) / 2;
  Rng rng(instance * 2246822519u + 9u);
  for(int i = 0; i < n; ++i) {
    const float centre = 1.f - std::abs(i - (n - 1) * .5f) / n;
    const float target = 5.f + rng.Range(0, 9) * (.5f + .5f * centre);
    const float h = 2.f + target * std::exp(-t / 230.f);
    const int hh = std::max(2, (int)std::lround(h));
    layer.DrawFilledRect(Rectangle<s32>(x0 + i * (bw + gap), 94 - hh, bw, hh), V(i % 2 ? 215 : 245));
  }
  Composite(f, layer, f.hue, f.sat, g_barsAlpha);
}

// ---------------------------------------------------------------------------------------------------------------
// Letter: a message from wire-pod. His two eyes slide together into one shape, black envelope lines are drawn on it,
// the flap opens and it fills the screen; then the fill fades to black inside a thin outline and the message appears
// word by word in large letters in his eye colour (Liberation Sans Bold, cap height 16 px, at most 3 lines; longer
// messages scroll up a line at a time); then the letter fills in, shrinks and splits back into his eyes. Matches the
// approved design (wallyos-previews/ha-message/preview-v2.html: same glyphs, layout and timing). The text is in
// memory only.

std::mutex  g_letterMutex;
std::string g_letterText;            // set by the engine (WallyFaceText) just before the clips play
std::vector<std::string> g_letterLines;
size_t      g_letterChars = 0;
u64         g_readStart_ms = 0;      // first frame of the reading part
bool        g_reading = false;

const int   kTextX = 10, kMaxW = 164, kLineH = 26, kBase0 = 28, kClip0 = 8, kClip1 = 89;
const float kRate = 13.f;            // characters a second (BehaviorWallyNotify uses the same)
const float kFade = 300.f, kScrollMs = 300.f;
const float kPanel[4]  = { 4.f, 4.f, 176.f, 88.f };
const float kMerged[4] = { 32.f, 16.f, 120.f, 64.f };

inline float Seg(float t, float a, float b) { return Clamp01((t - a) / (b - a)); }
inline float Lerp(float a, float b, float p) { return a + (b - a) * p; }

inline const WallyLetterFont::Glyph& Glyph(char c)
{
  const int k = (unsigned char)c;
  return WallyLetterFont::kGlyphs[((k >= 32 && k < 127) ? k : '?') - 32];
}
int TextWidth(const std::string& s)
{
  int w = 0;
  for(char c : s) { w += Glyph(c).adv; }
  return w;
}

void WrapLetter(const std::string& text)
{
  // word wrap to kMaxW; a word longer than a line is cut
  g_letterLines.clear();
  std::string line, word;
  auto flushWord = [&]() {
    if(word.empty()) { return; }
    const std::string cand = line.empty() ? word : line + " " + word;
    if(TextWidth(cand) <= kMaxW) { line = cand; word.clear(); return; }
    if(!line.empty()) { g_letterLines.push_back(line); line.clear(); }
    while(TextWidth(word) > kMaxW && word.size() > 1) {
      size_t n = word.size() - 1;
      while(n > 1 && TextWidth(word.substr(0, n)) > kMaxW) { --n; }
      g_letterLines.push_back(word.substr(0, n));
      word = word.substr(n);
    }
    line = word; word.clear();
  };
  for(char c : text) {
    if(c == ' ') { flushWord(); } else { word.push_back(c); }
  }
  flushWord();
  if(!line.empty()) { g_letterLines.push_back(line); }
  g_letterChars = 0;
  for(const auto& l : g_letterLines) { g_letterChars += l.size() + 1; }
}

struct Box { float x, y, w, h; };

// his eyes as they are on this frame (lit pixels in each half), so the letter starts and ends on his real eyes,
// whatever their size or position; in design pixels
void FindEyes(const Frame& f, Box& l, Box& r)
{
  int x0[2] = { f.W, f.W }, x1[2] = { -1, -1 }, y0[2] = { f.H, f.H }, y1[2] = { -1, -1 };
  for(int y = 0; y < f.H; ++y) {
    const Vision::PixelRGB565* row = f.img.GetRow(y);
    for(int x = 0; x < f.W; ++x) {
      int rr, gg, bb; GetRGB(row[x], rr, gg, bb);
      if(std::max(rr, std::max(gg, bb)) < 48) { continue; }
      const int k = (x < f.W / 2) ? 0 : 1;
      x0[k] = std::min(x0[k], x); x1[k] = std::max(x1[k], x); y0[k] = std::min(y0[k], y); y1[k] = std::max(y1[k], y);
    }
  }
  const float s = EyeSize();
  const Box def[2] = { { 92.f - 30.f * s - 22.f * s, 48.f - 26.f * s, 44.f * s, 52.f * s },
                       { 92.f + 30.f * s - 22.f * s, 48.f - 26.f * s, 44.f * s, 52.f * s } };
  Box out[2];
  for(int k = 0; k < 2; ++k) {
    const bool ok = x1[k] - x0[k] >= 4 && y1[k] - y0[k] >= 4;
    out[k] = ok ? Box{ ToDesignX(f, (float)x0[k]), ToDesignY(f, (float)y0[k]), ToDesignX(f, (float)(x1[k] - x0[k] + 1)),
                      ToDesignY(f, (float)(y1[k] - y0[k] + 1)) } : def[k];
  }
  l = out[0]; r = out[1];
}

Box LerpBox(const Box& a, const float* b, float p)
{
  return { Lerp(a.x, b[0], p), Lerp(a.y, b[1], p), Lerp(a.w, b[2], p), Lerp(a.h, b[3], p) };
}

// rounded rectangle, anti-aliased, painted over what is there
void FillRound(Vision::Image& L, const Box& b, float rad, int v)
{
  rad = std::max(0.f, std::min(rad, std::min(b.w, b.h) * .5f));
  const float cx = b.x + b.w * .5f, cy = b.y + b.h * .5f, hx = b.w * .5f - rad, hy = b.h * .5f - rad;
  for(int y = std::max(0, (int)b.y - 1); y <= std::min(L.GetNumRows() - 1, (int)(b.y + b.h) + 1); ++y) {
    u8* row = L.GetRow(y);
    for(int x = std::max(0, (int)b.x - 1); x <= std::min(L.GetNumCols() - 1, (int)(b.x + b.w) + 1); ++x) {
      const float qx = std::fabs(x + .5f - cx) - hx, qy = std::fabs(y + .5f - cy) - hy;
      const float ox = std::max(qx, 0.f), oy = std::max(qy, 0.f);
      const float sd = std::sqrt(ox * ox + oy * oy) + std::min(std::max(qx, qy), 0.f) - rad;
      const float cov = Clamp01(.5f - sd);
      if(cov > 0.f) { row[x] = (u8)std::lround(row[x] * (1.f - cov) + v * cov); }
    }
  }
}

// the letter: filled (fill 1) or black inside a 2 px outline (fill 0)
void Panel(Vision::Image& L, const Box& b, float fill)
{
  const float rad = std::min(12.f, b.h * .2f);
  FillRound(L, b, rad, 255);
  if(fill < 1.f) {
    FillRound(L, Box{ b.x + 2.f, b.y + 2.f, b.w - 4.f, b.h - 4.f }, rad - 2.f, (int)std::lround(255.f * fill));
  }
}

Vision::Image& TextLayer(int H, int W)
{
  static Vision::Image s; if(s.GetNumRows() != H || s.GetNumCols() != W) { s.Allocate(H, W); }
  return s;
}

// what is shown e ms into reading: word by word at kRate characters a second after the fade; from the 4th line on,
// each new line scrolls the text up a line in kScrollMs as it starts
struct TextState { std::vector<std::string> shown; float scroll = 0.f; int curLine = -1, curW = 0; bool done = false; };
TextState LetterText(float e)
{
  TextState s;
  const float te = e - kFade;
  size_t idx = 0;
  for(size_t i = 0; i < g_letterLines.size(); ++i) {
    const std::string& ln = g_letterLines[i];
    if(i >= 3) {
      const float ts = idx / kRate * 1000.f;
      s.scroll += kLineH * EaseInOut(Seg(te, ts, ts + kScrollMs));
    }
    size_t vis = 0, pos = 0;
    while(pos <= ln.size()) {
      size_t end = ln.find(' ', pos);
      if(end == std::string::npos) { end = ln.size(); }
      if(te >= (idx + pos) / kRate * 1000.f) { vis = end; }
      pos = end + 1;
    }
    s.shown.push_back(ln.substr(0, vis));
    if(vis > 0) { s.curLine = (int)i; s.curW = TextWidth(s.shown.back()); }
    idx += ln.size() + 1;
  }
  s.done = g_letterChars == 0 || te >= (g_letterChars - 1) / kRate * 1000.f;
  return s;
}

// the text in his eye colour, full brightness (no scanlines, so it stays sharp), over what is on the face
void DrawLetterText(Frame& f, const TextState& s, float alpha, bool cursor)
{
  if(alpha <= 0.f) { return; }
  auto& T = TextLayer(kH, kW);
  T.FillWith(0);
  auto put = [&](int x, int y, int v) {
    if(x < 0 || x >= kW || y < kClip0 || y >= kClip1 || v <= 0) { return; }
    u8& p = T.GetRow(y)[x];
    p = (u8)std::max<int>(p, std::lround(v * alpha));
  };
  for(size_t i = 0; i < s.shown.size(); ++i) {
    int pen = kTextX;
    const int base = (int)std::lround(kBase0 + i * kLineH - s.scroll);
    if(base - WallyLetterFont::kAscent >= kClip1 || base + WallyLetterFont::kDescent < kClip0) { continue; }
    for(char c : s.shown[i]) {
      const auto& g = Glyph(c);
      const u8* src = WallyLetterFont::kData + g.off;
      for(int yy = 0; yy < g.h; ++yy) {
        for(int xx = 0; xx < g.w; ++xx) { put(pen + g.x + xx, base + g.y + yy, src[yy * g.w + xx]); }
      }
      pen += g.adv;
    }
  }
  if(cursor && s.curLine >= 0) {
    const int base = (int)std::lround(kBase0 + s.curLine * kLineH - s.scroll);
    for(int y = base + 1; y < base + 4; ++y) {
      for(int x = kTextX + s.curW + 3; x < kTextX + s.curW + 13; ++x) { put(x, y, 255); }
    }
  }
  auto& fitted = Fit(f, T);
  auto& tinted = Tinted(f.H, f.W);
  fitted.ConvertV2RGB565(f.hue, f.sat, tinted);
  for(int y = 0; y < f.H; ++y) {
    const u8* l = fitted.GetRow(y);
    const Vision::PixelRGB565* src = tinted.GetRow(y);
    Vision::PixelRGB565* dst = f.img.GetRow(y);
    for(int x = 0; x < f.W; ++x) {
      if(l[x]) {
        int r, g, b, r2, g2, b2;
        GetRGB(dst[x], r, g, b); GetRGB(src[x], r2, g2, b2);
        SetRGB(dst[x], std::max(r, r2), std::max(g, g2), std::max(b, b2));
      }
    }
  }
}

void DrawTwoEyes(Vision::Image& L, const Box& a, const Box& b, const float* to, float m)
{
  for(const Box* e : { &a, &b }) {
    const float cx = Lerp(e->x + e->w * .5f, to[0] + to[2] * .5f, m), cy = Lerp(e->y + e->h * .5f, to[1] + to[3] * .5f, m);
    const float w = Lerp(e->w, to[2], m), h = Lerp(e->h, to[3], m);
    FillRound(L, Box{ cx - w * .5f, cy - h * .5f, w, h }, std::min(12.f, w * .28f), 255);
  }
}

// t: ms since the clip started (his eyes are neutral; he has just said he got a message)
void LetterIn(Frame& f, int t)
{
  Box le, re; FindEyes(f, le, re);
  g_reading = false;
  FillBlack(f);
  auto& L = Layer(); ClearLayer(L);
  const float T = 900.f + t;
  if(T < 2100.f) {
    DrawTwoEyes(L, le, re, kMerged, EaseInOut(Seg(T, 900.f, 1400.f)));
    if(T >= 1400.f) {
      const float l = Seg(T, 1400.f, 1750.f), o = EaseInOut(Seg(T, 1750.f, 2100.f)), ay = Lerp(52.f, -10.f, o);
      L.DrawLine(Point2f(32.f, 80.f), Point2f(Lerp(32.f, 92.f, l * .6f), Lerp(80.f, 58.f, l * .6f)), V(0), 3);
      L.DrawLine(Point2f(152.f, 80.f), Point2f(Lerp(152.f, 92.f, l * .6f), Lerp(80.f, 58.f, l * .6f)), V(0), 3);
      const Point2f tip(Lerp(32.f, 92.f, l), Lerp(16.f, ay, l)), tip2(Lerp(152.f, 92.f, l), Lerp(16.f, ay, l));
      if(o > 0.f) {
        L.DrawFilledConvexPolygon({ Point2i(32, 16), Point2i(152, 16), Point2i(92, (int)std::lround(ay)) }, V((int)(255 * (1.f - .3f * o))));
        L.DrawLine(Point2f(32.f, 16.f), Point2f(152.f, 16.f), V(0), 3);
      }
      L.DrawLine(Point2f(32.f, 16.f), tip, V(0), 3);
      L.DrawLine(Point2f(152.f, 16.f), tip2, V(0), 3);
    }
  } else {
    const float g = EaseInOut(Seg(T, 2100.f, 2400.f));
    Panel(L, LerpBox(Box{ kMerged[0], kMerged[1], kMerged[2], kMerged[3] }, kPanel, g), 1.f);
  }
  Composite(f, L, f.hue, f.sat, 1.f);
}

void LetterRead(Frame& f)
{
  const u64 now = NowMs();
  if(!g_reading) { g_reading = true; g_readStart_ms = now; }
  const float e = (float)(now - g_readStart_ms);
  FillBlack(f);
  auto& L = Layer(); ClearLayer(L);
  Panel(L, Box{ kPanel[0], kPanel[1], kPanel[2], kPanel[3] }, 1.f - EaseInOut(Seg(e, 0.f, kFade)));
  Composite(f, L, f.hue, f.sat, 1.f);
  std::lock_guard<std::mutex> lock(g_letterMutex);
  const TextState s = LetterText(e);
  DrawLetterText(f, s, Seg(e, kFade, kFade + 150.f), !s.done && ((int)(e / 400.f) % 2) == 0);
}

// t: ms since the clip started; ends on his real eyes at 800 ms
void LetterOut(Frame& f, int t)
{
  Box le, re; FindEyes(f, le, re);
  g_reading = false;
  FillBlack(f);
  auto& L = Layer(); ClearLayer(L);
  float fill = 1.f;
  if(t < 400) {
    fill = EaseInOut(Seg((float)t, 0.f, 150.f));
    const float g = 1.f - EaseInOut(Seg((float)t, 150.f, 400.f));
    Panel(L, LerpBox(Box{ kMerged[0], kMerged[1], kMerged[2], kMerged[3] }, kPanel, g), fill);
  } else {
    DrawTwoEyes(L, le, re, kMerged, 1.f - EaseInOut(Seg((float)t, 400.f, 800.f)));
  }
  Composite(f, L, f.hue, f.sat, 1.f);
  std::lock_guard<std::mutex> lock(g_letterMutex);
  if(fill < 1.f) {
    DrawLetterText(f, LetterText(1e9f), 1.f - fill, false);
  }
  if(t >= 760) {
    // the letter is gone: forget the text
    g_letterText.clear(); g_letterLines.clear(); g_letterChars = 0;
  }
}

// ---------------------------------------------------------------------------------------------------------------
// WallyOS 1.3.5: heart eyes (a kiss), confetti (birthday), a sweat drop (too hot), frost (freeze!)

const u8 kHuePink = 234, kHueIce = 142, kHueGreen = 85, kHueOrange = 21;

// his eyes melt into two pink hearts and back: the face dims as the hearts grow in (first and last 18 %), with a
// gentle heartbeat pulse in between
void Hearts(Frame& f, int t, int d)
{
  const float u = (float)t / d;
  const float p = u < .18f ? EaseInOut(u / .18f) : (u > .82f ? EaseInOut((1.f - u) / .18f) : 1.f);
  if(p <= 0.f) { return; }
  for(int i = 0; i < f.H; ++i) {
    Vision::PixelRGB565* row = f.img.GetRow(i);
    for(int j = 0; j < f.W; ++j) {
      int r, g, b; GetRGB(row[j], r, g, b);
      const float k = 1.f - p;
      SetRGB(row[j], (int)(r * k), (int)(g * k), (int)(b * k));
    }
  }
  const float es = EyeSize();
  const float beat = (u > .18f && u < .82f) ? .06f * std::max(0.f, std::sin((t - .18f * d) * 6.2832f / 700.f)) : 0.f;
  const float R = 20.f * es * (.6f + .4f * p) * (1.f + beat);       // heart half-width in px
  auto& layer = Layer();
  ClearLayer(layer);
  const float cxs[2] = { 92.f - 30.f * es, 92.f + 30.f * es };
  const float cy = 50.f;
  for(int k = 0; k < 2; ++k) {
    const int x0 = std::max(0, (int)(cxs[k] - R * 1.4f)), x1 = std::min(kW - 1, (int)(cxs[k] + R * 1.4f));
    const int y0 = std::max(0, (int)(cy - R * 1.4f)), y1 = std::min(kH - 1, (int)(cy + R * 1.4f));
    for(int y = y0; y <= y1; ++y) {
      u8* row = layer.GetRow(y);
      for(int x = x0; x <= x1; ++x) {
        // classic heart curve (x^2 + y^2 - 1)^3 - x^2 y^3 <= 0, y up, 2x2 samples for soft edges
        int in = 0;
        for(int sy = 0; sy < 2; ++sy) {
          for(int sx = 0; sx < 2; ++sx) {
            const float X = ((x + .25f + .5f * sx) - cxs[k]) / (R * 1.1f);
            const float Y = -((y + .25f + .5f * sy) - cy) / (R * 1.1f) + .15f;
            const float a = X * X + Y * Y - 1.f;
            if(a * a * a - X * X * Y * Y * Y <= 0.f) { ++in; }
          }
        }
        if(in) { row[x] = (u8)(255 * in / 4); }
      }
    }
  }
  Composite(f, layer, kHuePink, 210, p);
}

// confetti pieces falling across the screen in five colours (one pass per colour)
void Confetti(Frame& f, int t, int d)
{
  const float alpha = std::min(Clamp01(t / 250.f), Clamp01((d - t) / 400.f));
  const u8 hues[5] = { kHuePink, kHueIce, kHueGreen, kHueOrange, 0 };
  auto& layer = Layer();
  for(int c = 0; c < 5; ++c) {
    ClearLayer(layer);
    for(int i = c; i < 20; i += 5) {
      const u32 h = Hash((u32)i * 2246822519u + 101u);
      const float x0 = 6.f + (h % 172u), speed = 30.f + ((h >> 8) % 40u);   // px per second
      const float y = std::fmod(((h >> 16) % 96u) + speed * t / 1000.f, (float)kH + 8.f) - 4.f;
      const float x = x0 + 4.f * std::sin(t / 260.f + (h % 7u));
      const bool flat = ((t / 180 + (int)(h % 3u)) % 2) == 0;                // tumbling
      const float hw = flat ? 2.f : 1.f, hh = flat ? 1.f : 2.f;
      for(int yy = (int)(y - hh); yy <= (int)(y + hh); ++yy) {
        if(yy < 0 || yy >= kH) { continue; }
        u8* row = layer.GetRow(yy);
        for(int xx = (int)(x - hw); xx <= (int)(x + hw); ++xx) {
          if(xx >= 0 && xx < kW) { row[xx] = 255; }
        }
      }
    }
    Composite(f, layer, hues[c], c == 4 ? 0 : 230, alpha);
  }
}

// a sweat drop slides down beside his eye, a new one every param ms (default 1400)
void Sweat(Frame& f, int t, int d, int period)
{
  if(period <= 0) { period = 1400; }
  float x = kW * .78f, y = 18.f;
  EyeCorner(f, x, y);
  x = std::min((float)kW - 8.f, x + 7.f);
  const float u = (float)(t % period) / period;
  const float alpha = std::min(Clamp01(u / .12f), Clamp01((1.f - u) / .2f)) * Clamp01((d - t) / 300.f);
  const float yy = y - 4.f + 22.f * EaseIn(u);
  auto& layer = Layer();
  ClearLayer(layer);
  layer.DrawFilledCircle(Point2f(x, yy + 3.f), kV255, 3);
  for(int r = 1; r < 5; ++r) {                       // the pointed top
    const float w = (5 - r) * .6f;
    layer.DrawLine(Point2f(x - w, yy + 3.f - r), Point2f(x + w, yy + 3.f - r), kV255, 1);
  }
  Composite(f, layer, kHueIce, 200, alpha);
}

// embarrassed: glowing pink cheeks under his eyes with three little strokes each; they follow his gaze a bit and glow
// up in 300 ms and away in 400 ms
void Blush(Frame& f, int t, int d)
{
  const u8 kHueBlush = 244;
  const float alpha = Clamp01(t / 300.f) * Clamp01((d - t) / 400.f) * (.92f + .08f * std::sin(t / 130.f));
  Box l, r;
  FindEyes(f, l, r);
  const float s = EyeSize() / .9f;                                             // designed at the medium eye size
  const float gx = (l.x + l.w * .5f + r.x + r.w * .5f) * .5f - 92.f, gy = (l.y + l.h * .5f + r.y + r.h * .5f) * .5f - 48.f;
  const float cy = 76.f + std::max(-4.f, std::min(3.f, gy * .25f));
  const float R = 27.f * std::min(1.08f, s), K = .58f;                         // half-width, height / width
  auto& layer = Layer();
  for(int pass = 0; pass < 2; ++pass) {
    ClearLayer(layer);
    for(int k = 0; k < 2; ++k) {
      const float cx = 92.f + (k ? 52.f : -52.f) * std::min(1.08f, s) + gx * .45f;
      const int x0 = std::max(0, (int)(cx - R)), x1 = std::min(kW - 1, (int)(cx + R) + 1);
      const int y0 = std::max(0, (int)(cy - R * K)), y1 = std::min(kH - 1, (int)(cy + R * K) + 1);
      for(int y = y0; y <= y1; ++y) {
        u8* row = layer.GetRow(y);
        for(int x = x0; x <= x1; ++x) {
          const float dx = x + .5f - cx, dy = y + .5f - cy;
          float v = 0.f;
          if(pass == 0) {
            const float q = std::sqrt(dx * dx + dy * dy / (K * K)) / R;        // soft glow
            v = q < .55f ? Lerp(1.f, .68f, q / .55f) : .68f * Clamp01((1.f - q) / .45f);
          } else if(std::fabs(dy) <= 5.f) {
            for(int i = -1; i <= 1; ++i) {                                     // the strokes: / / /
              v = std::max(v, Clamp01(1.6f - std::fabs(dx - (i * 8.f - dy * .5f))));
            }
          }
          if(v > 0.f) { row[x] = std::max(row[x], (u8)(255.f * v)); }
        }
      }
    }
    Composite(f, layer, kHueBlush, pass == 0 ? 193 : 66, alpha);
  }
}

// a butterfly flutters by and lands on his nose (wallyButterfly.h), in its own colours over his face
void Butterfly(Frame& f, int t)
{
  WallyButterfly::Draw(WallyButterfly::kIn + t, f.W, f.H, [&f](int x, int y, float r, float g, float b, float a) {
    Vision::PixelRGB565& p = f.img.GetRow(y)[x];
    int r0, g0, b0; GetRGB(p, r0, g0, b0);
    SetRGB(p, (int)Lerp(r0, r, a), (int)Lerp(g0, g, a), (int)Lerp(b0, b, a));
  });
}

// the plant sign (the owner's design, wallyPlantSign.h): his face fades to black with the glowing green sign on it, the
// glow pulses, then it fades back to his face. The pictures are drawn for both screens; another size uses the 1.0 one.
// It keeps its own colours and gets the same scan lines as his eyes (RowGain: his opacity and the scan lines setting).
void Plant(Frame& f, int t, int d)
{
  const bool v2 = (f.W == kPlantV2W && f.H == kPlantV2H);
  const int PW = v2 ? kPlantV2W : kPlantV1W, PH = v2 ? kPlantV2H : kPlantV1H;
  const uint32_t* sign = v2 ? kPlantSignV2 : kPlantSignV1;
  const uint8_t* glow = v2 ? kPlantGlowV2 : kPlantGlowV1;
  const float fade = std::min(EaseInOut(t / 600.f), EaseInOut((d - t) / 700.f));
  const float pulse = .3f + .7f * (.5f - .5f * std::cos(t * 6.2831853f / 1400.f));
  for(int i = 0; i < f.H; ++i) {
    Vision::PixelRGB565* row = f.img.GetRow(i);
    const int py = (PH == f.H) ? i : i * PH / f.H;
    const float rg = RowGain(i, f.op);
    for(int j = 0; j < f.W; ++j) {
      const int px = (PW == f.W) ? j : j * PW / f.W, k = py * PW + px;
      const float ga = glow[k] / 255.f * pulse;
      float r = 120.f * ga, g = 255.f * ga, b = 100.f * ga;
      const uint32_t c = sign[k];
      const float sa = (c >> 24) / 255.f;
      r = Lerp(r, (float)((c >> 16) & 0xFF), sa) * rg; g = Lerp(g, (float)((c >> 8) & 0xFF), sa) * rg;
      b = Lerp(b, (float)(c & 0xFF), sa) * rg;
      int r0, g0, b0; GetRGB(row[j], r0, g0, b0);
      SetRGB(row[j], (int)Lerp((float)r0, r, fade), (int)Lerp((float)g0, g, fade), (int)Lerp((float)b0, b, fade));
    }
  }
}

// frozen: icy frame around the screen with little snowflakes in the corners, eyes tinted cold
void Frost(Frame& f, int t, int d)
{
  const float alpha = std::min(Clamp01(t / 150.f), Clamp01((d - t) / 250.f));
  for(int i = 0; i < f.H; ++i) {
    Vision::PixelRGB565* row = f.img.GetRow(i);
    for(int j = 0; j < f.W; ++j) {
      int r, g, b; GetRGB(row[j], r, g, b);
      const float m = (r + g + b) / 3.f, a = .6f * alpha;
      SetRGB(row[j], (int)Lerp((float)r, m * .85f, a), (int)Lerp((float)g, m, a), (int)Lerp((float)b, std::min(255.f, m * 1.35f), a));
    }
  }
  auto& layer = Layer();
  ClearLayer(layer);
  for(int x = 3; x < kW - 3; x += 9) {                // dashed frame
    const float x2 = (float)std::min(kW - 3, x + 5);
    layer.DrawLine(Point2f((float)x, 2.f), Point2f(x2, 2.f), V(200), 1);
    layer.DrawLine(Point2f((float)x, (float)kH - 3.f), Point2f(x2, (float)kH - 3.f), V(200), 1);
  }
  for(int y = 3; y < kH - 3; y += 9) {
    const float y2 = (float)std::min(kH - 3, y + 5);
    layer.DrawLine(Point2f(2.f, (float)y), Point2f(2.f, y2), V(200), 1);
    layer.DrawLine(Point2f((float)kW - 3.f, (float)y), Point2f((float)kW - 3.f, y2), V(200), 1);
  }
  const float tw = .8f + .2f * std::sin(t / 220.f);
  Star4(layer, 12.f, 12.f, 6.f * tw, .4f, 230);
  Star4(layer, (float)kW - 12.f, (float)kH - 12.f, 6.f * tw, .1f, 230);
  Composite(f, layer, kHueIce, 90, alpha);
}

// ---------------------------------------------------------------------------------------------------------------
// formula one: the screen behind his eyes rushes past. Streaks run in from the edges towards the point straight
// ahead (between his eyes, a little above the middle) and road-edge dashes run up from the bottom to the horizon
// (the owner's approved look; kSpeedInward = false flips both).
// Builds up over the first 2.2 s, bursts on every gear shift (SpeedShift items: a short warm flash too) and slows
// down after the lift-off (param = lift-off ms). Drawn in his eye colour through his scanlines, only where his
// eyes aren't, so his own (procedural) eyes stay on top.
struct Streak { float ang, r, k; };
const float kVX = 92.f, kVY = 44.f;
const bool kSpeedInward = true;

void Speed(Frame& f, int t, int d, int lift, bool burst, int sinceShift, u32 instance)
{
  static u32 s_inst = 0;
  static int s_lastT = 0;
  static float s_phase = 0.f;
  static Streak s_streaks[34];
  static Rng s_rng(1u);
  auto spawn = [](Streak& s, bool anywhere) {
    s.ang = s_rng.Unit() * 6.2832f;
    s.r = anywhere ? .05f + 1.25f * s_rng.Unit() : (kSpeedInward ? 1.f + .3f * s_rng.Unit() : .05f + .25f * s_rng.Unit());
    s.k = .6f + .6f * s_rng.Unit();
  };
  if(instance != s_inst) {
    s_inst = instance; s_lastT = t; s_phase = 0.f; s_rng = Rng(instance * 977u + 3u);
    for(auto& s : s_streaks) { spawn(s, true); }
  }
  // dt capped at 40 ms: a late frame never moves a dash more than ~1/3 of the gap to the next one, so the road
  // can't look like it runs backwards (wagon-wheel effect)
  const float dt = (float)std::min(40, std::max(0, t - s_lastT));
  s_lastT = t;

  const float speed = (t < lift) ? .25f + .75f * Clamp01(t / 2200.f) : std::max(.2f, 1.f - (t - lift) * .0011f);
  const float alpha = std::min(Clamp01(t / 300.f), Clamp01((d - t) / 600.f));
  const float sp = speed * (burst ? 1.7f : 1.f);

  auto& layer = Layer();
  ClearLayer(layer);
  for(auto& s : s_streaks) {               // streaks: longer and brighter the further they are from the point
    const float step = .035f * s.k * sp * (.4f + s.r) * dt / 33.f;
    s.r += kSpeedInward ? -step : step;
    if(s.r < .04f || s.r > 1.3f) { spawn(s, false); }
    const float r0 = s.r * 110.f, r1 = r0 + 6.f + s.r * 28.f * sp;
    const float c = std::cos(s.ang), sn = std::sin(s.ang) * .62f;
    layer.DrawLine(Point2f(kVX + c * r0, kVY + sn * r0), Point2f(kVX + c * r1, kVY + sn * r1),
                   V((int)(40.f + std::min(1.f, s.r) * 150.f)), 1);
  }
  s_phase += (kSpeedInward ? -1.f : 1.f) * .0009f * (.4f + .6f * speed) * (burst ? 1.5f : 1.f) * dt;
  for(int k = 0; k < 7; ++k) {              // road edges: dashes between the bottom and the horizon
    float p = std::fmod(s_phase + k / 7.f, 1.f); if(p < 0.f) { p += 1.f; }
    p = std::pow(p, 1.8f);
    for(int side = -1; side <= 1; side += 2) {
      layer.DrawLine(Point2f(kVX + side * (3.f + p * 95.f), kVY + 6.f + p * 50.f),
                     Point2f(kVX + side * (3.f + (p + .05f) * 95.f), kVY + 6.f + (p + .05f) * 50.f), V(110), 1 + (int)(p * 3.f));
    }
  }
  // keep it behind his eyes: nothing where the face is lit (rows next to a lit row count too, his scanlines darken
  // every other row inside the eyes), plus one pixel round them so the edges stay clean
  auto& fitted = Fit(f, layer);
  for(int i = 0; i < f.H; ++i) {
    u8* row = fitted.GetRow(i);
    for(int j = 0; j < f.W; ++j) {
      if(!row[j]) { continue; }
      bool eye = false;
      for(int di = -2; di <= 2 && !eye; ++di) {
        const int y = i + di; if(y < 0 || y >= f.H) { continue; }
        const Vision::PixelRGB565* frow = f.img.GetRow(y);
        for(int dj = -1; dj <= 1 && !eye; ++dj) {
          const int x = j + dj; if(x < 0 || x >= f.W) { continue; }
          int r, g, b; GetRGB(frow[x], r, g, b);
          eye = std::max(r, std::max(g, b)) > 40;
        }
      }
      if(eye) { row[j] = 0; }
    }
  }
  Composite(f, fitted, f.hue, f.sat, alpha);
  if(sinceShift >= 0 && sinceShift < 70) {   // the shift: a brief warm flash over the whole screen
    const float a = .18f * (1.f - sinceShift / 70.f);
    for(int i = 0; i < f.H; ++i) {
      Vision::PixelRGB565* row = f.img.GetRow(i);
      for(int j = 0; j < f.W; ++j) {
        int r, g, b; GetRGB(row[j], r, g, b);
        SetRGB(row[j], (int)Lerp((float)r, 255.f, a), (int)Lerp((float)g, 230.f, a), (int)Lerp((float)b, 180.f, a));
      }
    }
  }
}

bool IsDanceMove(const std::string& name, bool& fadeOut)
{
  fadeOut = false;
  static const std::string kJam = "anim_wally_fx_jam_", kDance = "anim_dancebeat_";
  if(name.compare(0, kJam.size(), kJam) == 0) { return true; }
  if(name.compare(0, kDance.size(), kDance) != 0) { return false; }
  static const char* kNot[] = { "listening", "getin", "getready", "cantdothat", "quit", "nobeat" };
  for(const char* k : kNot) { if(name.find(k) != std::string::npos) { return false; } }
  fadeOut = name.find("getout") != std::string::npos;
  return true;
}

} // namespace

f32 EyeSize()
{
  static f32 s_size = 1.f;
  static u64 s_checked_ms = 0;
  const u64 now = NowMs();
  if( s_checked_ms == 0 || now - s_checked_ms >= 1000 ) {
    s_checked_ms = now;
    f32 size = 1.f;
    if( FILE* fp = fopen("/data/data/com.anki.victor/persistent/wally/eye_size", "r") ) {
      char buf[16] = {0};
      if( fgets(buf, sizeof(buf), fp) != nullptr ) {
        const std::string v(buf);
        if( v.compare(0, 5, "small") == 0 )       { size = 1.21f / 1.517f; }   // Cozmo's eyes
        else if( v.compare(0, 6, "medium") == 0 ) { size = 0.9f; }
        else if( v.compare(0, 5, "large") == 0 )  { size = 1.1f; }
      }
      fclose(fp);
    }
    if( size != s_size ) { LOG_WARNING("WallyFaceFx.EyeSize", "eye size %.2f of Vector's", size); }
    s_size = size;
  }
  return s_size;
}

namespace {
// one line of a persistent/wally file ("" when there is none)
std::string ReadSetting(const char* name)
{
  std::string v;
  const std::string path = std::string("/data/data/com.anki.victor/persistent/wally/") + name;
  if( FILE* fp = fopen(path.c_str(), "r") ) {
    char buf[32] = {0};
    if( fgets(buf, sizeof(buf), fp) != nullptr ) { v = buf; }
    fclose(fp);
  }
  v.erase(v.find_last_not_of(" \t\r\n") + 1);
  return v;
}
} // namespace

void ApplyFaceSettings()
{
  static u64 s_checked_ms = 0;
  static f32 s_strength = -1.f;
  static int s_overlay = -2;          // -2: not read yet
  static int s_opacity = -1;
  static time_t s_customMtime = 0;
  const u64 now = NowMs();
  if( s_checked_ms != 0 && now - s_checked_ms < 1000 ) { return; }
  s_checked_ms = now;

  // scan lines: off / faint / light / normal (no file = normal = his usual look)
  const std::string sl = ReadSetting("scanlines");
  f32 strength = 1.f;
  if( sl == "off" )        { strength = 0.f; }
  else if( sl == "faint" ) { strength = 0.35f; }
  else if( sl == "light" ) { strength = 0.65f; }
  if( strength != s_strength ) {
    if( s_strength >= 0.f || strength != 1.f ) { LOG_WARNING("WallyFaceFx.Scanlines", "scan lines %.2f", strength); }
    s_strength = strength;
    ProceduralFaceDrawer::SetWallyScanlineStrength(strength);
  }

  // face overlay: none (no file) / one of the shipped pictures / custom, and its opacity (10-100, default 80)
  static const char* kOverlays[9] = { "lesbian", "gay", "bi", "trans", "pan", "frog", "all", "galaxy", "custom" };
  const std::string ov = ReadSetting("face_overlay");
  int overlay = -1;
  for( int i = 0; i < 9; ++i ) {
    if( ov == kOverlays[i] ) { overlay = i; }
  }
  const std::string op = ReadSetting("face_overlay_opacity");
  int opacity = op.empty() ? 80 : std::atoi(op.c_str());
  if( opacity < 10 || opacity > 100 ) { opacity = 80; }
  time_t customMtime = 0;
  if( overlay == 8 ) {
    struct stat st;
    if( stat("/data/data/customFaceOverlay.jpg", &st) == 0 ) { customMtime = st.st_mtime; }
  }
  if( overlay != s_overlay || opacity != s_opacity || customMtime != s_customMtime ) {
    // the first read with nothing set leaves the console switches alone (as before)
    if( s_overlay != -2 || overlay >= 0 ) {
      ProceduralFaceDrawer::SetWallyFaceOverlay(overlay, opacity / 100.f);
      LOG_WARNING("WallyFaceFx.FaceOverlay", "%s, opacity %d%%", overlay >= 0 ? kOverlays[overlay] : "none", opacity);
    }
    s_overlay = overlay;
    s_opacity = opacity;
    s_customMtime = customMtime;
  }
}

void SetLetterText(const std::string& text)
{
  std::lock_guard<std::mutex> lock(g_letterMutex);
  g_letterText = text;
  WrapLetter(g_letterText);
  g_reading = false;
}

void Apply(const std::string& animName, u32 t_ms, f32 scanlineOpacity, Vision::ImageRGB565& face)
{
  // a new play of a clip: the name changed or its time went back
  static std::string s_lastName;
  static u32 s_lastT = 0;
  static u32 s_instance = 0;
  const bool newInstance = (animName != s_lastName) || (t_ms + 5 < s_lastT);
  if(newInstance) { ++s_instance; s_lastName = animName; }
  s_lastT = t_ms;

  const std::vector<Item>* items = nullptr;
  const auto& table = Table();
  const auto it = table.find(animName);
  if(it != table.end()) { items = &it->second; }

  bool fadeOut = false;
  const bool dance = (items == nullptr) && IsDanceMove(animName, fadeOut);
  if(items == nullptr && !dance) { return; }

  Frame f{ face, scanlineOpacity, t_ms / 33u, (u8)std::lround(255.f * ProceduralFace::GetHue()),
           (u8)std::lround(255.f * ProceduralFace::GetSaturation()), face.GetNumCols(), face.GetNumRows() };

  if(dance) {
    // a dance gets music bars about 7 times out of 10 (decided when the dance starts)
    static u64 s_lastDance_ms = 0;
    static bool s_on = false;
    const u64 now = NowMs();
    if(now - s_lastDance_ms > 5000) {
      s_on = (Hash((u32)now) % 10u) < 7u;
      g_barsAlpha = 0.f;
      if(s_on) { LOG_WARNING("WallyFaceFx.Bars", "music bars on for this dance"); }
    }
    const float dt = (s_lastDance_ms == 0 || now < s_lastDance_ms) ? 0.f : (float)(now - s_lastDance_ms);
    s_lastDance_ms = now;
    if(!s_on) { return; }
    g_barsAlpha = fadeOut ? std::max(0.f, g_barsAlpha - dt / 600.f) : std::min(1.f, g_barsAlpha + dt / 500.f);
    Bars(f, (int)t_ms, s_instance);
    return;
  }

  if(newInstance) {
    for(const auto& item : *items) {
      if(item.type == Type::Treasure) { TreasureStart(); }
      if(item.type == Type::Polaroid) { PolaroidStart(); }
    }
  }

  for(const auto& item : *items) {
    const int t = (int)t_ms - item.start;
    if(t < 0 || t >= item.dur) { continue; }
    switch(item.type) {
      case Type::Glitch:     Glitch(f, t, item.dur); break;
      case Type::Tremble:    Tremble(f, t, item.param); break;
      case Type::Static:     Static(f, t, item.dur); break;
      case Type::Scatter:    Scatter(f, t, item.dur); break;
      case Type::PowerOff:   PowerOff(f, t, item.dur); break;
      case Type::PowerOn:    PowerOn(f, t, item.dur); break;
      case Type::Black:      FillBlack(f); break;
      case Type::Flash:      Flash(f, t, item.dur); break;
      case Type::Warning:    Warning(f, t, item.dur); break;
      case Type::Countdown:  Countdown(f, t, item.dur, item.param); break;
      case Type::Meter:      Meter(f, t, item.dur, item.param); break;
      case Type::Viewfinder: Viewfinder(f, t); break;
      case Type::Shutter:    Shutter(f, t, item.dur); break;
      case Type::Sparkle:    Sparkle(f, t, item.dur); break;
      case Type::Stars:      Stars(f, t, item.dur, item.param); break;
      case Type::Effort:     Effort(f, t, item.dur); break;
      case Type::Treasure:   Treasure(f, t, item.dur); break;
      case Type::Polaroid:   Polaroid(f, t, item.dur); break;
      case Type::Bell:       Bell(f, t, item.dur); break;
      case Type::Bars:       Bars(f, t, s_instance); break;
      case Type::LetterIn:   LetterIn(f, t); break;
      case Type::LetterRead: LetterRead(f); break;
      case Type::LetterOut:  LetterOut(f, t); break;
      case Type::Hearts:     Hearts(f, t, item.dur); break;
      case Type::Confetti:   Confetti(f, t, item.dur); break;
      case Type::Sweat:      Sweat(f, t, item.dur, item.param); break;
      case Type::Frost:      Frost(f, t, item.dur); break;
      case Type::Blush:      Blush(f, t, item.dur); break;
      case Type::Butterfly:  Butterfly(f, t); break;
      case Type::Plant:      Plant(f, t, item.dur); break;
      case Type::Speed: {
        bool burst = false; int since = -1;
        for(const auto& sh : *items) {
          const int ts = (int)t_ms - sh.start;
          if(sh.type == Type::SpeedShift && ts >= 0 && ts < sh.dur) { burst = true; since = ts; }
        }
        Speed(f, t, item.dur, item.param, burst, since, s_instance);
        break;
      }
      case Type::SpeedShift: break;            // read by Speed
    }
  }
}

} // namespace WallyFaceFx
} // namespace Vector
} // namespace Anki
