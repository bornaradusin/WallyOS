/**
 * File: behaviorWallyScreen.h
 *
 * Description: WallyOS. App intent intent_wally_brightness, param "auto" / "low" / "medium" / "high", for his
 *              face screen. Auto = medium in light, low after the room has been dark for a while.
 *              Saved on the robot (persistent/wally/brightness) and applied right away.
 **/

#ifndef __Engine_Behaviors_BehaviorWallyScreen_H__
#define __Engine_Behaviors_BehaviorWallyScreen_H__

#include "engine/aiComponent/behaviorComponent/behaviors/iCozmoBehavior.h"

namespace Anki {
namespace Vector {

class BehaviorWallyScreen : public ICozmoBehavior
{
protected:
  friend class BehaviorFactory;
  explicit BehaviorWallyScreen(const Json::Value& config);

public:
  virtual ~BehaviorWallyScreen() override {}
  virtual bool WantsToBeActivatedBehavior() const override { return true; }

  // checks and saves one setting ("key=value"). UserIntentComponent calls it the moment wire-pod's app intent arrives,
  // so settings also arrive while he sleeps, rings or is under SDK control, and never wake him.
  static void ApplySetting(const std::string& keyValue);

protected:
  virtual void GetBehaviorOperationModifiers(BehaviorOperationModifiers& modifiers) const override {
    modifiers.wantsToBeActivatedWhenOnCharger = true;
    modifiers.wantsToBeActivatedWhenOffTreads = true;
  }
  virtual void GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const override {}
  virtual void OnBehaviorActivated() override;

private:
  static void ApplyLightCustom(const std::string& value);
};

} // namespace Vector
} // namespace Anki

#endif
