/**
 * File: behaviorWallyLookAtPerson.cpp
 *
 * Description: WallyOS. Turn to the person before a photo (see the header).
 **/

#include "engine/aiComponent/behaviorComponent/behaviors/wally/behaviorWallyLookAtPerson.h"

#include "engine/actions/animActions.h"
#include "engine/actions/basicActions.h"
#include "engine/actions/compoundActions.h"
#include "engine/aiComponent/behaviorComponent/behaviors/wally/wallyPerson.h"
#include "engine/aiComponent/behaviorComponent/userIntentComponent.h"
#include "engine/aiComponent/behaviorComponent/userIntentData.h"
#include "engine/components/sensors/cliffSensorComponent.h"
#include "util/logging/logging.h"
#include "util/math/math.h"
#include "anki/cozmo/shared/cozmoConfig.h"

#include <algorithm>
#include <cctype>

#define LOG_CHANNEL "Behaviors"

namespace Anki {
namespace Vector {

namespace {
  const char* kAnimGetIn = "anim_wally_letmesee_01";
  const char* kAnimFocus = "anim_wally_letmesee_focus_01";

  constexpr float kMaxTime_s        = 5.5f;  // wire-pod waits up to ~6.5 s for us
  constexpr float kFaceSearch_s     = 4.0f;  // no face by then: keep the voice direction
  constexpr u32   kRecentFace_ms    = 3000;
  constexpr float kVoiceMaxAge_s    = 25.0f;
  constexpr float kLookUp_deg       = 24.0f; // where a sitting person's face usually is
  constexpr float kLookUpHigh_deg   = 36.0f; // a standing person
  constexpr float kHandsBelowFace_deg = 18.0f;
  constexpr float kHoldingNoFace_deg = 12.0f;
  constexpr float kSeeNoFace_deg     = 16.0f;

  const u8 kLockHeadBody = (u8)AnimTrackFlag::HEAD_TRACK | (u8)AnimTrackFlag::BODY_TRACK;

  bool IsHolding(std::string s) {
    std::transform(s.begin(), s.end(), s.begin(), [](unsigned char c){ return std::tolower(c); });
    return s == "holding" || s == "hold" || s == "hand" || s == "hands";
  }
}

BehaviorWallyLookAtPerson::BehaviorWallyLookAtPerson(const Json::Value& config)
: ICozmoBehavior(config)
{
}

void BehaviorWallyLookAtPerson::SetMode(const std::string& mode)
{
  _pendingHolding = IsHolding(mode);
}

bool BehaviorWallyLookAtPerson::WantsToBeActivatedBehavior() const
{
  const auto& robotInfo = GetBEI().GetRobotInfo();
  return !robotInfo.IsPickedUp() && robotInfo.GetOffTreadsState() == OffTreadsState::OnTreads;
}

void BehaviorWallyLookAtPerson::SetState(State s, const char* name)
{
  _state = s;
  _stateStart_s = WallyPerson::Now_s();
  PRINT_NAMED_WARNING("WallyLookAtPerson.State", "%s %s (%s, %s, %.1f s)", GetDebugLabel().c_str(), name,
                      _holding ? "holding" : "see", _onCharger ? "on charger" : "off charger",
                      _stateStart_s - _start_s);
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void BehaviorWallyLookAtPerson::OnBehaviorActivated()
{
  auto& uic = GetBehaviorComp<UserIntentComponent>();
  UserIntentPtr intent = uic.GetUserIntentIfActive(USER_INTENT(wally_look_at_person));
  _holding = (intent != nullptr) ? IsHolding(intent->intent.Get_wally_look_at_person().level) : _pendingHolding;
  _pendingHolding = false;

  auto& bei = GetBEI();
  _onCharger = bei.GetRobotInfo().IsOnChargerPlatform();
  _foundFace = false;
  _searchStep = 0;
  _start_s = WallyPerson::Now_s();
  SetState(State::GetIn, "GetIn");

  // first look where the person is: a face seen a moment ago, else where the voice came from.
  // The "let me see" animation plays at the same time (eyes, lift and sound; head and wheels belong to the turn).
  IActionRunner* turn = nullptr;
  bool turningToFace = false;
  SmartFaceID face;
  float heading = 0.0f;
  if( WallyPerson::RecentFace(bei, kRecentFace_ms, false, face) ) {
    auto* a = new TurnTowardsFaceAction(face, _onCharger ? 0.0f : M_PI_F);
    a->SetRequireFaceConfirmation(false);
    turn = a;
    turningToFace = true;
    PRINT_NAMED_WARNING("WallyLookAtPerson.Start", "turning to a face seen a moment ago");
  } else if( !_onCharger && WallyPerson::VoiceHeading(bei, kVoiceMaxAge_s, heading) ) {
    turn = new PanAndTiltAction(Radians(heading), Radians(DEG_TO_RAD(kLookUp_deg)), true, true);
    PRINT_NAMED_WARNING("WallyLookAtPerson.Start", "turning %.0f deg to the voice",
                        RAD_TO_DEG(WallyPerson::TurnTo(bei, heading)));
  } else {
    turn = new MoveHeadToAngleAction(DEG_TO_RAD(kLookUp_deg));
    PRINT_NAMED_WARNING("WallyLookAtPerson.Start", "no face or voice direction: looking up");
  }
  auto* both = new CompoundActionParallel();
  both->AddAction(new PlayAnimationAction(kAnimGetIn, 1, true, kLockHeadBody));
  both->AddAction(turn);
  if( turningToFace ) {
    _foundFace = true;
    DelegateIfInControl(both, [this]() { TransitionToAiming(); });
  } else {
    DelegateIfInControl(both, [this]() { TransitionToSearching(); });
  }
}

void BehaviorWallyLookAtPerson::TransitionToSearching()
{
  SetState(State::Searching, "Searching");
  _searchSince = GetBEI().GetRobotInfo().GetLastImageTimeStamp();
  // the turn may already have put a face in view
  SmartFaceID face;
  if( WallyPerson::RecentFace(GetBEI(), 400, false, face) ) {
    TransitionToFacing(face);
  }
}

void BehaviorWallyLookAtPerson::TransitionToFacing(const SmartFaceID& face)
{
  _foundFace = true;
  SetState(State::Facing, "Facing (face found)");
  CancelDelegates(false);
  auto* a = new TurnTowardsFaceAction(face, _onCharger ? 0.0f : M_PI_F);
  a->SetRequireFaceConfirmation(false);
  DelegateIfInControl(a, [this]() { TransitionToAiming(); });
}

void BehaviorWallyLookAtPerson::TransitionToAiming()
{
  SetState(State::Aiming, _foundFace ? "Aiming (at the face)" : "Aiming (voice direction)");
  CancelDelegates(false);
  float head_deg = RAD_TO_DEG(GetBEI().GetRobotInfo().GetHeadAngle());
  if( _foundFace ) {
    if( _holding ) {
      head_deg -= kHandsBelowFace_deg;  // things are held up in front of the chest, below the face
    }
  } else {
    head_deg = _holding ? kHoldingNoFace_deg : kSeeNoFace_deg;
  }
  head_deg = Util::Clamp(head_deg, RAD_TO_DEG(MIN_HEAD_ANGLE) + 2.0f, RAD_TO_DEG(MAX_HEAD_ANGLE) - 2.0f);
  auto* both = new CompoundActionParallel();
  both->AddAction(new MoveHeadToAngleAction(DEG_TO_RAD(head_deg)));
  both->AddAction(new PlayAnimationAction(kAnimFocus, 1, true, kLockHeadBody));
  DelegateIfInControl(both, [this]() {
    SetState(State::Done, "Done");
    CancelSelf();
  });
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void BehaviorWallyLookAtPerson::BehaviorUpdate()
{
  if( !IsActivated() ) {
    return;
  }
  const auto& robotInfo = GetBEI().GetRobotInfo();
  if( robotInfo.IsPickedUp() || robotInfo.GetOffTreadsState() != OffTreadsState::OnTreads ) {
    PRINT_NAMED_WARNING("WallyLookAtPerson.Stop", "picked up");
    CancelSelf();
    return;
  }
  const float now = WallyPerson::Now_s();
  if( now - _start_s > kMaxTime_s ) {
    // the photo must not wait for us
    PRINT_NAMED_WARNING("WallyLookAtPerson.Timeout", "%.1f s: carrying on", now - _start_s);
    CancelSelf();
    return;
  }

  if( _state == State::GetIn ) {
    // a face showed up while turning to the voice: no need to wait for the turn to finish
    SmartFaceID face;
    if( !_foundFace && now - _stateStart_s > 0.4f && WallyPerson::RecentFace(GetBEI(), 300, false, face) ) {
      TransitionToFacing(face);
    }
    return;
  }

  if( _state != State::Searching ) {
    return;
  }
  // a new face since we started looking?
  SmartFaceID face;
  const auto& faceWorld = GetBEI().GetFaceWorld();
  for( const auto& id : faceWorld.GetSmartFaceIDs(_searchSince) ) {
    face = id;
    TransitionToFacing(face);
    return;
  }
  const float inState = now - _stateStart_s;
  if( now - _start_s > kFaceSearch_s ) {
    TransitionToAiming();
  } else if( !IsControlDelegated() ) {
    // a standing person's face is higher: look up a bit more, then back
    if( _searchStep == 0 && inState > 0.9f ) {
      ++_searchStep;
      DelegateIfInControl(new MoveHeadToAngleAction(DEG_TO_RAD(kLookUpHigh_deg)));
    } else if( _searchStep == 1 && inState > 2.0f ) {
      ++_searchStep;
      DelegateIfInControl(new MoveHeadToAngleAction(DEG_TO_RAD(kLookUp_deg)));
    }
  }
}

} // namespace Vector
} // namespace Anki
