/**
 * File: behaviorWallyChargeMeter.h
 *
 * Description: WallyOS. His proud moment on the charger. Right after he gets onto the charger, a small battery
 *              meter fades in under his eyes and fills up to his real battery level (one chirp per segment) while
 *              he watches it, blinks and looks proud (or relieved when it's low); after about 10 s it fades out.
 *              Otherwise, when he feels confident, the usual proud animation. One reaction, never both in a row.
 *                "proudAnimName"   the normal proud animation
 *                "freshDock_s"     the meter only shows this soon after docking (default 180)
 *                "cooldown_s"      proud (or the meter) at most this often (default 2700); a new docking always
 *                                  gets its meter
 *                "minConfident"    confidence needed for the plain proud animation (default 0.4)
 **/

#ifndef __Engine_Behaviors_BehaviorWallyChargeMeter_H__
#define __Engine_Behaviors_BehaviorWallyChargeMeter_H__

#include "engine/aiComponent/behaviorComponent/behaviors/iCozmoBehavior.h"
#include <string>

namespace Anki {
namespace Vector {

class BehaviorWallyChargeMeter : public ICozmoBehavior
{
protected:
  friend class BehaviorFactory;
  explicit BehaviorWallyChargeMeter(const Json::Value& config);

public:
  virtual ~BehaviorWallyChargeMeter() override {}
  virtual bool WantsToBeActivatedBehavior() const override;

protected:
  virtual void GetBehaviorOperationModifiers(BehaviorOperationModifiers& modifiers) const override {
    modifiers.wantsToBeActivatedWhenOnCharger = true;
  }
  virtual void GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const override;
  virtual void OnBehaviorActivated() override;

private:
  bool FreshDock(float& volts, int& dockId) const;

  std::string _proudAnim;
  float _freshDock_s  = 180.f;
  float _cooldown_s   = 2700.f;
  float _minConfident = 0.4f;
  float _lastProud_s  = -100000.f;
  int   _lastMeterDock = -1;
};

} // namespace Vector
} // namespace Anki

#endif
