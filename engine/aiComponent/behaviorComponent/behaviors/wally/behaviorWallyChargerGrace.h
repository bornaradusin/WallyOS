/**
 * File: behaviorWallyChargerGrace.h
 *
 * Description: WallyOS. If the charger contacts drop while he is sitting still and charging (bad contact, the
 *              pins flicker), he stays put for up to a minute to see if the contact comes back, instead of
 *              wandering off half charged. Being picked up, a voice command or the contact coming back ends it.
 **/

#ifndef __Engine_Behaviors_BehaviorWallyChargerGrace_H__
#define __Engine_Behaviors_BehaviorWallyChargerGrace_H__

#include "engine/aiComponent/behaviorComponent/behaviors/iCozmoBehavior.h"

namespace Anki {
namespace Vector {

class BehaviorWallyChargerGrace : public ICozmoBehavior
{
protected:
  friend class BehaviorFactory;
  explicit BehaviorWallyChargerGrace(const Json::Value& config);

public:
  virtual ~BehaviorWallyChargerGrace() override {}
  virtual bool WantsToBeActivatedBehavior() const override;

protected:
  virtual void GetBehaviorOperationModifiers(BehaviorOperationModifiers& modifiers) const override {
    modifiers.wantsToBeActivatedWhenOnCharger = true;
    modifiers.wantsToBeActivatedWhenOffTreads = false; // picked up -> the grace ends
    modifiers.behaviorAlwaysDelegates = false;         // it just waits (nothing delegated), ended in BehaviorUpdate
  }
  virtual void GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const override {}
  virtual void OnBehaviorActivated() override;
  virtual void BehaviorUpdate() override;

private:
  bool  _wasOnContacts = false;
  bool  _wasCharging = false;
  float _lastStillCharging_s = -1.0f; // last tick he was on the contacts, charging and not driving
  float _graceStart_s = -1.0f;        // when the contact dropped (or < 0: no grace)
};

} // namespace Vector
} // namespace Anki

#endif
