/**
 * File: behaviorWallyDeepSleep.h
 *
 * Description: WallyOS. Deep sleep (setting "deep_sleep" on / off from wire-pod, kept in persistent/wally/deep_sleep):
 *              he sleeps where he is until it is switched off, also after a restart. No wake word, no reaction to
 *              touch, sound, light or being moved, no stirring and no sounds of his own.
 *              Sits in ModeSelector below what must still work: switching him off, the backup alarm, going to his
 *              charger with a low battery, and an SDK client with OVERRIDE control. When those are done he sleeps
 *              again. If his charger contact is lost he backs onto it again, as in normal sleep.
 **/

#ifndef __Engine_Behaviors_BehaviorWallyDeepSleep_H__
#define __Engine_Behaviors_BehaviorWallyDeepSleep_H__

#include "engine/aiComponent/behaviorComponent/behaviors/iCozmoBehavior.h"

namespace Anki {
namespace Vector {

class BehaviorWallyDeepSleep : public ICozmoBehavior
{
protected:
  friend class BehaviorFactory;
  explicit BehaviorWallyDeepSleep(const Json::Value& config);

public:
  virtual ~BehaviorWallyDeepSleep() override {}
  virtual bool WantsToBeActivatedBehavior() const override { return IsOn(); }

  // the setting (engine main thread only)
  static bool IsOn();
  static void Set(bool on);

protected:
  virtual void GetBehaviorOperationModifiers(BehaviorOperationModifiers& modifiers) const override {
    modifiers.wantsToBeActivatedWhenOnCharger = true;
    modifiers.wantsToBeActivatedWhenOffTreads = true;
    modifiers.wantsToBeActivatedWhenCarryingObject = true;
  }
  virtual void GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const override {}
  virtual void InitBehavior() override;
  virtual void GetAllDelegates(std::set<IBehavior*>& delegates) const override;
  virtual void OnBehaviorActivated() override;
  virtual void OnBehaviorDeactivated() override;
  virtual void BehaviorUpdate() override;

private:
  void Sleep();
  void StopSleeping();

  ICozmoBehaviorPtr _wiggleBehavior;
  ICozmoBehaviorPtr _wakeUpBehavior;

  struct DynamicVariables {
    bool asleep = false;
    bool wiggling = false;
    bool wasOnContacts = false;
  };
  DynamicVariables _dVars;
};

} // namespace Vector
} // namespace Anki

#endif
