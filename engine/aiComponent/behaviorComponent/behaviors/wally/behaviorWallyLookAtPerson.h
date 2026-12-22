/**
 * File: behaviorWallyLookAtPerson.h
 *
 * Description: WallyOS. "Let me see!" before he takes a photo for a question like "what am I holding?" or
 *              "what do you see?". He turns to the person first (a face he saw a moment ago, else the direction
 *              the voice came from), looks for a face and turns to it, then:
 *              - "holding": tips his head down a little to where hands hold things up (in front of the chest)
 *              - "see":     keeps looking at the person / scene
 *              No face within ~4 s: he keeps the voice direction and carries on. Never longer than ~5.5 s.
 *              On the charger only his head and lift move; off it he may turn in place. Never drives.
 *              App intent intent_wally_look_at_person (Param "holding" / "see"). wire-pod sends it while it holds
 *              SDK control; BehaviorSDKInterface runs this behaviour and reports back when it is done.
 **/

#ifndef __Engine_Behaviors_BehaviorWallyLookAtPerson_H__
#define __Engine_Behaviors_BehaviorWallyLookAtPerson_H__

#include "engine/aiComponent/behaviorComponent/behaviors/iCozmoBehavior.h"
#include "coretech/common/engine/robotTimeStamp.h"
#include "engine/smartFaceId.h"

#include <string>

namespace Anki {
namespace Vector {

class BehaviorWallyLookAtPerson : public ICozmoBehavior
{
protected:
  friend class BehaviorFactory;
  explicit BehaviorWallyLookAtPerson(const Json::Value& config);

public:
  virtual ~BehaviorWallyLookAtPerson() override {}
  virtual bool WantsToBeActivatedBehavior() const override;

  // "holding" (look a little lower, at the hands) or anything else ("see")
  void SetMode(const std::string& mode);

protected:
  virtual void GetBehaviorOperationModifiers(BehaviorOperationModifiers& modifiers) const override {
    modifiers.wantsToBeActivatedWhenOnCharger = true;
    modifiers.wantsToBeActivatedWhenCarryingObject = true;
    modifiers.wantsToBeActivatedWhenOffTreads = false;
    modifiers.behaviorAlwaysDelegates = false;
  }
  virtual void GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const override {}
  virtual void OnBehaviorActivated() override;
  virtual void BehaviorUpdate() override;

private:
  enum class State : uint8_t { Idle, GetIn, Searching, Facing, Aiming, Done };

  bool  _pendingHolding = false;   // set by SetMode (SDK path)
  State _state = State::Idle;
  bool  _holding = false;
  bool  _onCharger = false;
  bool  _foundFace = false;
  int   _searchStep = 0;
  float _start_s = 0.0f;
  float _stateStart_s = 0.0f;
  RobotTimeStamp_t _searchSince = 0;

  void SetState(State s, const char* name);
  void TransitionToSearching();
  void TransitionToFacing(const SmartFaceID& face);
  void TransitionToAiming();
};

} // namespace Vector
} // namespace Anki

#endif
