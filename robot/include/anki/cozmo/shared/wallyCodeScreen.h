/**
 * File: wallyCodeScreen.h
 *
 * Description: WallyOS: screens with a QR code on the left and two short lines of text beside it. The codes are
 *              fixed, so they are stored as finished patterns (version 3, level L), one row each, leftmost
 *              module in the highest bit.
 **/

#ifndef __Anki_Cozmo_Shared_WallyCodeScreen_H__
#define __Anki_Cozmo_Shared_WallyCodeScreen_H__

#include "anki/cozmo/shared/cozmoConfig.h"

#include "opencv2/imgproc.hpp"

#include <cstdint>
#include <string>

namespace Anki {
namespace Vector {
namespace WallyCodeScreen {

constexpr int kSize = 29;

// https://bornaradusin.github.io/WallyOS/setup/
static const uint32_t kSetup[kSize] = {
  0x1fc9ce7f, 0x1053e941, 0x175f5b5d, 0x174ed65d, 0x1750b05d, 0x105a6741,
  0x1fd5557f, 0x00196b00, 0x1a64b276, 0x0d0610c9, 0x157c070e, 0x1420b036,
  0x1cc1bbcb, 0x1db74f00, 0x1479896f, 0x1fb1eeea, 0x1cff09a2, 0x0238d0e9,
  0x12750c63, 0x05b64a53, 0x116bc5f4, 0x0012f117, 0x1fd49952, 0x104fd11c,
  0x174bb9f2, 0x1750527e, 0x17474e1d, 0x1056dd32, 0x1fd4291a
};

// https://github.com/bornaradusin/WallyOS/wiki/Errors
static const uint32_t kErrors[kSize] = {
  0x1fc2ae7f, 0x10563441, 0x17514e5d, 0x174bc75d, 0x1752745d, 0x10592241,
  0x1fd5557f, 0x001d6f00, 0x1a657276, 0x1fa1dd49, 0x165d5f9e, 0x0492a116,
  0x0c50d9cb, 0x082d8b80, 0x0873cd7f, 0x1990ddca, 0x04641922, 0x0c33b1e9,
  0x10d080b3, 0x031b49b3, 0x1373f3f4, 0x00130f17, 0x1fd8c152, 0x1047951d,
  0x1743b9f1, 0x17588f7c, 0x1746871d, 0x105eef92, 0x1fdb29fa
};

// Draws one line of text centered beside the code, smaller if it doesn't fit
inline void DrawLine(cv::Mat_<cv::Vec4b>& mat, const std::string& text, double scale, int y, const cv::Scalar& color)
{
  const int room = mat.cols - mat.rows;
  int baseline = 0;
  int width = cv::getTextSize(text, cv::FONT_HERSHEY_SIMPLEX, scale, 1, &baseline).width;
  if(width > room - 4)
  {
    scale *= (room - 4) / (double)width;
    width = cv::getTextSize(text, cv::FONT_HERSHEY_SIMPLEX, scale, 1, &baseline).width;
  }
  cv::putText(mat, text, cv::Point(mat.rows + (room - width)/2, y), cv::FONT_HERSHEY_SIMPLEX, scale, color, 1,
              cv::LINE_AA);
}

// mat: the face in RGBA. Black on white with a border and in whole pixels, so a phone can read it.
inline void Draw(cv::Mat_<cv::Vec4b> mat, const uint32_t (&code)[kSize], const std::string& first,
                 const std::string& second, const cv::Scalar& firstColor = cv::Scalar(255, 255, 255, 255))
{
  const cv::Vec4b white(255, 255, 255, 255);
  const cv::Vec4b black(0, 0, 0, 255);
  mat.setTo(cv::Scalar(0, 0, 0, 255));

  const int side = mat.rows;
  const int scale = side / (kSize + 2);
  const int border = (side - kSize*scale) / 2;
  for(int y = 0; y < side; ++y)
  {
    for(int x = 0; x < side; ++x)
    {
      const int row = (y - border) / scale;
      const int col = (x - border) / scale;
      const bool inCode = y >= border && x >= border && row < kSize && col < kSize;
      mat(y, x) = (inCode && ((code[row] >> (kSize - 1 - col)) & 1)) ? black : white;
    }
  }

  DrawLine(mat, first, 0.6, side/2 - 8, firstColor);
  DrawLine(mat, second, 0.75, side/2 + 18, cv::Scalar(255, 255, 255, 255));
}

// The setup page, with his name beside it: "Vector" above the four characters that tell robots apart
inline void DrawSetup(cv::Mat_<cv::Vec4b> mat, const std::string& robotName)
{
  const size_t space = robotName.rfind(' ');
  const bool twoParts = (space != std::string::npos);
  Draw(mat, kSetup, twoParts ? robotName.substr(0, space) : "", twoParts ? robotName.substr(space + 1) : robotName);
}

// The page that explains error numbers, with the number beside it
inline void DrawError(cv::Mat_<cv::Vec4b> mat, uint16_t code)
{
  Draw(mat, kErrors, "Error", std::to_string(code), cv::Scalar(255, 60, 60, 255));
}

} // namespace WallyCodeScreen
} // namespace Vector
} // namespace Anki

#endif
