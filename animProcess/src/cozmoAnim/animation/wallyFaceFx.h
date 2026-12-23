/**
 * File: wallyFaceFx.h
 *
 * Description: WallyOS screen effects. While one of Wally's effect clips plays (table: wallyFaceFxTable.h, made by
 *              wallyos/tools/gen_fx.py), the effect is drawn onto his real rendered face picture: glitch, static,
 *              pixel scatter, old-TV power off/on, explosion flash, warning, countdown, charge meter, viewfinder,
 *              shutter, sparkle, stars, effort meter, treasure counter, polaroid, bell, music bars and the letter
 *              of a message from wire-pod.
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
// The eye size setting (persistent/wally/eye_size: small = Cozmo-size eyes, medium, normal = Vector's own size,
// large; no file = normal). Returns the size relative to Vector's eyes (1 = normal); checked at most once a second.
f32 EyeSize();

void Apply(const std::string& animName, u32 t_ms, f32 scanlineOpacity, Vision::ImageRGB565& face);

// The text of a message from wire-pod (plain ASCII), drawn by the Letter effects; memory only, forgotten when the
// letter closes.
void SetLetterText(const std::string& text);

} // namespace WallyFaceFx
} // namespace Vector
} // namespace Anki

#endif
