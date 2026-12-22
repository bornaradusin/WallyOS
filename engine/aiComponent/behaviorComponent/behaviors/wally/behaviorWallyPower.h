/**
 * File: behaviorWallyPower.h
 *
 * Description: WallyOS. "Hey Wally, power off" / "restart" (user intents wally_power_off / wally_restart, which
 *              wire-pod only sends for those exact phrases). He says goodbye with a short animation, then either
 *              powers down cleanly (sync, then the same power-off the backpack button uses) or restarts.
 **/

#ifndef __Engine_Behaviors_BehaviorWallyPower_H__
#define __Engine_Behaviors_BehaviorWallyPower_H__

#include "engine/aiComponent/behaviorComponent/behaviors/iCozmoBehavior.h"

namespace Anki {
namespace Vector {

class BehaviorWallyPower : public ICozmoBehavior
{
protected:
  friend class BehaviorFactory;
  explicit BehaviorWallyPower(const Json::Value& config);

public:
  virtual ~BehaviorWallyPower() override {}
  virtual bool WantsToBeActivatedBehavior() const override { return true; }

protected:
  virtual void GetBehaviorOperationModifiers(BehaviorOperationModifiers& modifiers) const override {
    modifiers.wantsToBeActivatedWhenOnCharger = true;
    modifiers.wantsToBeActivatedWhenOffTreads = true;
  }
  virtual void GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const override {}
  virtual void OnBehaviorActivated() override;

private:
  void Execute(bool powerOff);
};

} // namespace Vector
} // namespace Anki

#endif
