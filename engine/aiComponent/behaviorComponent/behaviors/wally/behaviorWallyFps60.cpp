/**
 * File: behaviorWallyFps60.cpp
 *
 * Description: WallyOS. App intent intent_wally_fps60, param "on" / "off": smoother animations (60 fps).
 *              Writes or removes persistent/wally/fps60 (read in cozmoConfig.h when a process starts).
 **/

#include "engine/aiComponent/behaviorComponent/behaviors/wally/behaviorWallyFps60.h"

#include "engine/aiComponent/behaviorComponent/userIntentComponent.h"
#include "engine/aiComponent/behaviorComponent/userIntentData.h"
#include "util/fileUtils/fileUtils.h"
#include "util/logging/logging.h"

#include <algorithm>
#include <cctype>

#define LOG_CHANNEL "Behaviors"

namespace Anki {
namespace Vector {

namespace {
  const char* kWallyDir   = "/data/data/com.anki.victor/persistent/wally";
  const char* kFps60Path  = "/data/data/com.anki.victor/persistent/wally/fps60";
}

BehaviorWallyFps60::BehaviorWallyFps60(const Json::Value& config)
: ICozmoBehavior(config)
{
}

void BehaviorWallyFps60::OnBehaviorActivated()
{
  // the base class already activated the intent (respondToUserIntents)
  UserIntentPtr intentData = GetBehaviorComp<UserIntentComponent>().GetUserIntentIfActive(USER_INTENT(wally_fps60));
  if( intentData == nullptr ) {
    return;
  }
  std::string req = intentData->intent.Get_wally_fps60().on_off;
  std::transform(req.begin(), req.end(), req.begin(), [](unsigned char c){ return std::tolower(c); });

  const bool wasOn = Util::FileUtils::FileExists(kFps60Path);
  bool on;
  if( req == "on" || req == "true" || req == "1" ) {
    on = true;
  } else if( req == "off" || req == "false" || req == "0" ) {
    on = false;
  } else {
    LOG_WARNING("BehaviorWallyFps60.BadParam", "ignoring '%s' (on or off)", req.c_str());
    return;
  }

  if( on && !wasOn ) {
    Util::FileUtils::CreateDirectory(kWallyDir, false, true);
    if( !Util::FileUtils::WriteFile(kFps60Path, "1") ) {
      LOG_ERROR("BehaviorWallyFps60.WriteFailed", "could not write %s", kFps60Path);
      return;
    }
  } else if( !on && wasOn ) {
    Util::FileUtils::DeleteFile(kFps60Path);
  }
  LOG_INFO("BehaviorWallyFps60.Set", "60 fps %s -> %s (applies after a restart)",
           wasOn ? "on" : "off", on ? "on" : "off");
}

} // namespace Vector
} // namespace Anki
