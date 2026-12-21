/**
 * File: behaviorWallyFps60.h
 *
 * Description: WallyOS. App intent intent_wally_fps60, param "on" / "off": smoother animations (60 fps) on or off.
 *              Saved on the robot as persistent/wally/fps60 (exists = on, default off). The anim and engine
 *              processes read it when they start, so the change applies after the robot restarts.
 **/

#ifndef __Engine_Behaviors_BehaviorWallyFps60_H__
#define __Engine_Behaviors_BehaviorWallyFps60_H__

#include "engine/aiComponent/behaviorComponent/behaviors/iCozmoBehavior.h"

namespace Anki {
namespace Vector {

class BehaviorWallyFps60 : public ICozmoBehavior
{
protected:
  friend class BehaviorFactory;
  explicit BehaviorWallyFps60(const Json::Value& config);

public:
  virtual ~BehaviorWallyFps60() override {}
  virtual bool WantsToBeActivatedBehavior() const override { return true; }

protected:
  virtual void GetBehaviorOperationModifiers(BehaviorOperationModifiers& modifiers) const override {}
  virtual void GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const override {}
  virtual void OnBehaviorActivated() override;
};

} // namespace Vector
} // namespace Anki

#endif
