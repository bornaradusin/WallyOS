/**
 * File: behaviorWallyAlarm.h
 *
 * Description: WallyOS. Rings the backup alarm (wallyAlarm.h) when wire-pod did not: his own timer ring clips, one
 *              after the other, at the alarm's volume, without driving. Sits near the top of ModeSelector, so it also
 *              rings in Deep sleep, Quiet mode, low-battery sleep and while an SDK client holds control.
 *              Stops when his back is touched or its button pressed, when he hears his wake word (works without
 *              Wi-Fi, not while his microphones are off), when wire-pod sends "none" or another alarm, or after the
 *              alarm's max seconds. His own volume setting is not changed: it is applied again at the end, and at
 *              start-up like always.
 **/

#ifndef __Engine_Behaviors_BehaviorWallyAlarm_H__
#define __Engine_Behaviors_BehaviorWallyAlarm_H__

#include "engine/aiComponent/behaviorComponent/behaviors/iCozmoBehavior.h"

namespace Anki {
namespace Vector {

class BehaviorWallyAlarm : public ICozmoBehavior
{
protected:
  friend class BehaviorFactory;
  explicit BehaviorWallyAlarm(const Json::Value& config);

public:
  virtual ~BehaviorWallyAlarm() override {}
  virtual bool WantsToBeActivatedBehavior() const override;

protected:
  virtual void GetBehaviorOperationModifiers(BehaviorOperationModifiers& modifiers) const override {
    modifiers.wantsToBeActivatedWhenOnCharger = true;
    modifiers.wantsToBeActivatedWhenOffTreads = true;
    modifiers.wantsToBeActivatedWhenCarryingObject = true;
  }
  virtual void GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const override {}
  virtual void OnBehaviorActivated() override;
  virtual void OnBehaviorDeactivated() override;
  virtual void BehaviorUpdate() override;

private:
  void Ring();
  void ApplyVolume();

  struct DynamicVariables {
    bool  stopping = false;
    bool  released = false;      // his back was not touched at some moment since the ringing started
    float nextVolume_s = 0.f;
  };
  DynamicVariables _dVars;
};

} // namespace Vector
} // namespace Anki

#endif
