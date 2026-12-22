/**
 * File: behaviorWallyPickedUp.h
 *
 * Description: WallyOS. The first reaction when he is picked up (takes the place of InitialPickupAnimation in
 *              WhileInAirDispatcher). If he had just asked "pick me up!" (WallyComeToHand), a happy snuggle;
 *              otherwise exactly the stock reaction (InitialPickupAnimation, same rules as before).
 **/

#ifndef __Engine_Behaviors_BehaviorWallyPickedUp_H__
#define __Engine_Behaviors_BehaviorWallyPickedUp_H__

#include "engine/aiComponent/behaviorComponent/behaviors/iCozmoBehavior.h"

namespace Anki {
namespace Vector {

class BehaviorWallyPickedUp : public ICozmoBehavior
{
protected:
  friend class BehaviorFactory;
  explicit BehaviorWallyPickedUp(const Json::Value& config);

public:
  virtual ~BehaviorWallyPickedUp() override {}
  virtual bool WantsToBeActivatedBehavior() const override;

protected:
  virtual void GetBehaviorOperationModifiers(BehaviorOperationModifiers& modifiers) const override {
    modifiers.wantsToBeActivatedWhenOnCharger = false;
    modifiers.wantsToBeActivatedWhenCarryingObject = true;
    modifiers.wantsToBeActivatedWhenOffTreads = true;
    modifiers.behaviorAlwaysDelegates = true;
  }
  virtual void GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const override {}
  virtual void GetAllDelegates(std::set<IBehavior*>& delegates) const override;
  virtual void InitBehavior() override;
  virtual void OnBehaviorActivated() override;

private:
  ICozmoBehaviorPtr _stockReaction;
};

} // namespace Vector
} // namespace Anki

#endif
