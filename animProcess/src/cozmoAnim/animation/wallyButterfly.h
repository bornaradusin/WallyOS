/**
 * File: wallyButterfly.h
 *
 * Description: WallyOS. The butterfly that flutters across his screen and lands on his nose: its path (the same as fly()
 *              in wallyos/tools/gen_butterfly.py, his eyes follow it) and how it is drawn. The wing picture is
 *              wallyButterflyWing.h. Nothing here depends on the rest of vic-anim.
 **/

#ifndef __CozmoAnim_WallyButterfly_H__
#define __CozmoAnim_WallyButterfly_H__

#include "cozmoAnim/animation/wallyButterflyWing.h"

#include <algorithm>
#include <cmath>

namespace WallyButterfly {

constexpr int kIn = 700, kLand = 4100, kOff = 7000, kGone = 9000;     // ms in the clip

// the path and sizes are in pixels of Vector 1.0's 184x96 screen; Draw scales them to a 2.0's 160x80
constexpr float kDesignW = 184.f, kDesignH = 96.f;

// where it is (design px) and how open its wings are at t ms in the clip
inline bool Fly(float t, float& x, float& y, float& open)
{
  static const float P[6][2] = { {205, 8}, {140, 70}, {20, -6}, {16, 62}, {88, 10}, {92, 79} };   // last: his nose
  if(t < kIn || t > kGone) { return false; }
  open = std::fabs(std::sin(t / 52.f));
  if(t < kLand) {
    const float u = (t - kIn) / (kLand - kIn), s = u * u * (3.f - 2.f * u) * 5.f;
    const int i = std::min(4, (int)s);
    const float f = s - i, w = std::pow(1.f - u, .3f);
    float c[2];
    for(int a = 0; a < 2; ++a) {
      const float p0 = P[std::max(0, i - 1)][a], p1 = P[i][a], p2 = P[i + 1][a], p3 = P[std::min(5, i + 2)][a];
      c[a] = .5f * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f * f * f);
    }
    x = c[0] + 3.f * std::sin(t / 90.f) * w;
    y = c[1] + 4.f * std::sin(t / 70.f) * w;
  } else if(t < kOff) {                                                // sitting, wings opening and closing slowly
    x = P[5][0]; y = P[5][1];
    open = .35f + .65f * (.5f + .5f * std::cos((t - kLand) / 210.f));
  } else {
    const float u = (t - kOff) / (kGone - kOff);
    x = P[5][0] + 95.f * std::pow(u, 1.6f) + 10.f * std::sin(u * 9.f) * (1.f - u);
    y = P[5][1] - 105.f * std::pow(u, 1.2f) + 3.f * std::sin(t / 70.f);
  }
  return true;
}

inline float SegDist(float x, float y, float x0, float y0, float x1, float y1)
{
  const float dx = x1 - x0, dy = y1 - y0;
  const float k = std::max(0.f, std::min(1.f, ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy)));
  return std::hypot(x - x0 - k * dx, y - y0 - k * dy);
}

// blend(px, py, r, g, b, alpha 0..1) for every pixel it covers on a W x H screen
template <class Blend>
void Draw(float t, int W, int H, Blend blend)
{
  float x, y, open;
  if(!Fly(t, x, y, open)) { return; }
  const float w = .18f + .82f * open, ang = std::sin(t / 300.f) * .12f, ca = std::cos(ang), sa = std::sin(ang);
  constexpr int N = 3;                                                 // N x N samples per pixel
  const float kx = kDesignW / W, ky = kDesignH / H;                    // design px per screen px
  for(int py = std::max(0, (int)((y - 21.f) / ky)); py <= std::min(H - 1, (int)((y + 21.f) / ky)); ++py) {
    for(int px = std::max(0, (int)((x - 21.f) / kx)); px <= std::min(W - 1, (int)((x + 21.f) / kx)); ++px) {
      float r = 0, g = 0, b = 0, a = 0, line = 0;
      for(int k = 0; k < N * N; ++k) {
        const float dx = (px + (k % N + .5f) / N) * kx - x, dy = (py + (k / N + .5f) / N) * ky - y;
        const float u = dx * ca + dy * sa, v = -dx * sa + dy * ca, au = std::fabs(u);
        if(SegDist(u, v, 0, -4, 0, 6) < 1.1f || SegDist(au, v, 0, -4, 1.4f, -8.4f) < .5f || SegDist(au, v, 1.4f, -8.4f, 4, -11) < .5f) {
          line += 1; continue;                                         // body and feelers
        }
        const int tx = (int)(au / w * kWingScale), ty = (int)std::floor((v - kWingTop) * kWingScale);
        if(tx >= kWingW || ty < 0 || ty >= kWingH) { continue; }
        const uint32_t c = kWing[ty * kWingW + tx];
        const float ca8 = (c >> 24) / 255.f;
        r += ((c >> 16) & 255) * ca8; g += ((c >> 8) & 255) * ca8; b += (c & 255) * ca8; a += ca8;
      }
      const float sum = a + line;
      if(sum > 0.f) {
        blend(px, py, (r + 255 * line) / sum, (g + 243 * line) / sum, (b + 214 * line) / sum, sum / (N * N));
      }
    }
  }
}

}

#endif
