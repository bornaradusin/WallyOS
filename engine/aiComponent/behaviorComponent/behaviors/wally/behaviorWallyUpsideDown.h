/**
 * File: behaviorWallyUpsideDown.h
 *
 * Description: WallyOS. Held upside down: his eyes slide to the top of the screen as if gravity pulled them, with a
 *              playful "whoa" and a dizzy wobble (a giggle now and then). Turned back upright, they fall back into
 *              place with a little bounce and a relieved shake. Only when he is really upside down (screen and
 *              treads flipped), so lying on his face or back still gets the normal reactions.
 **/

#ifndef __Engine_Behaviors_BehaviorWallyUpsideDown_H__
#define __Engine_Behaviors_BehaviorWallyUpsideDown_H__

#include "engine/aiComponent/behaviorComponent/behaviors/iCozmoBehavior.h"

namespace Anki {
namespace Vector {

class BehaviorWallyUpsideDown : public ICozmoBehavior
{
protected:
  friend class BehaviorFactory;
  explicit BehaviorWallyUpsideDown(const Json::Value& config);

public:
  virtual ~BehaviorWallyUpsideDown() override {}
  virtual bool WantsToBeActivatedBehavior() const override;

protected:
  virtual void GetBehaviorOperationModifiers(BehaviorOperationModifiers& modifiers) const override {
    modifiers.wantsToBeActivatedWhenOnCharger = false;
    modifiers.wantsToBeActivatedWhenOffTreads = true;
  }
  virtual void GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const override {}
  virtual void OnBehaviorActivated() override;
  virtual void OnBehaviorDeactivated() override;
  virtual void BehaviorUpdate() override;

private:
  float Upness() const;   // +1 upright, -1 upside down

  mutable float _upsideSince_s = -1.f;
  float _lastEnd_s = -1000.f;
  float _start_s = 0.f;
  float _uprightSince_s = -1.f;
  bool  _gettingOut = false;
};

} // namespace Vector
} // namespace Anki

#endif
