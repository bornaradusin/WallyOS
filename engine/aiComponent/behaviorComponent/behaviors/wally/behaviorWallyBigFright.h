/**
 * File: behaviorWallyBigFright.h
 *
 * Description: WallyOS. A really big fright: a real drop (free fall) or being snatched up very fast. A burst of TV
 *              static over his wide, trembling eyes with a crackle and a gasp; he stays a bit scared (trembling,
 *              looking around) until things are calm, then sighs with relief. Rare: once in a while at most.
 *              Every pick-up logs its peak acceleration (WallyBigFright.Pickup) so the threshold can be tuned.
 **/

#ifndef __Engine_Behaviors_BehaviorWallyBigFright_H__
#define __Engine_Behaviors_BehaviorWallyBigFright_H__

#include "engine/aiComponent/behaviorComponent/behaviors/iCozmoBehavior.h"
#include "clad/types/offTreadsStates.h"

#include <deque>

namespace Anki {
namespace Vector {

class BehaviorWallyBigFright : public ICozmoBehavior
{
protected:
  friend class BehaviorFactory;
  explicit BehaviorWallyBigFright(const Json::Value& config);

public:
  virtual ~BehaviorWallyBigFright() override {}
  virtual bool WantsToBeActivatedBehavior() const override;

protected:
  virtual void GetBehaviorOperationModifiers(BehaviorOperationModifiers& modifiers) const override {
    modifiers.wantsToBeActivatedWhenOnCharger = false;
    modifiers.wantsToBeActivatedWhenOffTreads = true;
    modifiers.behaviorAlwaysDelegates = false;
  }
  virtual void GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const override;
  virtual void OnBehaviorActivated() override;
  virtual void BehaviorUpdate() override;
  virtual void AlwaysHandleInScope(const RobotToEngineEvent& event) override;

private:
  void WaitUntilCalm();
  void Relief();

  struct InstanceConfig {
    float minFall_ms      = 120.f;   // free fall at least this long = a real drop
    float fastPickup_mmps2 = 9000.f; // peak |accel - g| in the half second before a pick-up
    float cooldown_s      = 120.f;
    float window_s        = 1.5f;    // react within this time of the fright
    float maxScared_s     = 12.f;
    float calm_s          = 2.0f;
  };
  InstanceConfig _iConfig;

  // in scope
  float _frightAt_s = -1.f;
  float _lastRun_s = -1000.f;
  float _lastAgitated_s = 0.f;
  OffTreadsState _lastTreads = OffTreadsState::OnTreads;
  std::deque<float> _devs;      // recent |accel| - g, mm/s^2

  // active
  enum class State { Static, Scared, Relief } _state = State::Static;
  float _scaredSince_s = 0.f;
};

} // namespace Vector
} // namespace Anki

#endif
