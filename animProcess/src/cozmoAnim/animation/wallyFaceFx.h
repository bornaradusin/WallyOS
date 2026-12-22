/**
 * File: wallyFaceFx.h
 *
 * Description: WallyOS screen effects. While one of Wally's effect clips plays (table: wallyFaceFxTable.h, made by
 *              wallyos/tools/gen_fx.py), the effect is drawn onto his real rendered face picture: glitch, static,
 *              pixel scatter, old-TV power off/on, explosion flash, warning, countdown, charge meter, viewfinder,
 *              shutter, sparkle, stars, effort meter, treasure counter, polaroid, bell and music bars.
 *              Overlays in his eye colour go through the same scanline / noise / hue conversion as his eyes.
 *              Nothing runs when no effect clip is playing.
 **/

#ifndef __Anki_Cozmo_WallyFaceFx_H__
#define __Anki_Cozmo_WallyFaceFx_H__

#include "coretech/common/shared/types.h"
#include <string>

namespace Anki {
namespace Vision {
class ImageRGB565;
}
namespace Vector {
namespace WallyFaceFx {

// animName: the streaming clip; t_ms: time since it started; scanlineOpacity: of the face being shown
void Apply(const std::string& animName, u32 t_ms, f32 scanlineOpacity, Vision::ImageRGB565& face);

} // namespace WallyFaceFx
} // namespace Vector
} // namespace Anki

#endif
