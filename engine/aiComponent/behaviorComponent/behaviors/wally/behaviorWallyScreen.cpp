/**
 * File: behaviorWallyScreen.cpp
 *
 * Description: WallyOS. App intent intent_wally_brightness ("auto" / "low" / "medium" / "high") for his face
 *              screen. PowerStateManager saves and applies it.
 **/

#include "engine/aiComponent/behaviorComponent/behaviors/wally/behaviorWallyScreen.h"

#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/behaviorExternalInterface.h"
#include "engine/aiComponent/behaviorComponent/userIntentComponent.h"
#include "engine/aiComponent/behaviorComponent/userIntentData.h"
#include "engine/components/powerStateManager.h"
#include "util/logging/logging.h"

#include <algorithm>
#include <cctype>

#define LOG_CHANNEL "Behaviors"

namespace Anki {
namespace Vector {

namespace {
  std::string Lower(std::string s) {
    std::transform(s.begin(), s.end(), s.begin(), [](unsigned char c){ return std::tolower(c); });
    return s;
  }
}

BehaviorWallyScreen::BehaviorWallyScreen(const Json::Value& config)
: ICozmoBehavior(config)
{
}

void BehaviorWallyScreen::OnBehaviorActivated()
{
  auto& uic = GetBehaviorComp<UserIntentComponent>();
  auto& psm = GetBEI().GetPowerStateManager();

  // the base class already activated the intent (respondToUserIntents)
  UserIntentPtr brightness = uic.GetUserIntentIfActive(USER_INTENT(wally_brightness));
  if( brightness != nullptr ) {
    const std::string req = Lower(brightness->intent.Get_wally_brightness().level);
    int setting = -1;
    if( req == "low" || req == "1" ) {
      setting = 0;
    } else if( req == "medium" || req == "normal" || req == "2" ) {
      setting = 1;
    } else if( req == "high" || req == "3" ) {
      setting = 2;
    } else if( req == "auto" ) {
      setting = 3;
    }
    if( setting < 0 ) {
      LOG_WARNING("BehaviorWallyScreen.BadBrightness", "ignoring '%s' (auto, low, medium or high)", req.c_str());
    } else {
      psm.SetWallyBrightness(setting);
    }
    return;
  }
}

} // namespace Vector
} // namespace Anki
