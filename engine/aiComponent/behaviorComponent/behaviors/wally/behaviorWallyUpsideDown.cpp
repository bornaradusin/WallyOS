/**
 * File: behaviorWallyUpsideDown.cpp
 *
 * Description: WallyOS. Eyes slide up when he is held upside down, fall back when he is upright again.
 **/

#include "engine/aiComponent/behaviorComponent/behaviors/wally/behaviorWallyUpsideDown.h"

#include "coretech/common/engine/utils/timer.h"
#include "engine/actions/animActions.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/behaviorExternalInterface.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/beiRobotInfo.h"
#include "util/logging/logging.h"

#include <cmath>

namespace Anki {
namespace Vector {

namespace {
  const char* kGetIn  = "anim_wally_fx_upside_getin_01";
  const char* kLoop   = "anim_wally_fx_upside_loop_01";
  const char* kGetOut = "anim_wally_fx_upside_getout_01";
  const float kUpsideDown  = -0.6f;   // body "up" pointing more than ~127 deg away from up
  const float kUpright     = 0.6f;
  const float kHold_s      = 0.4f;    // upside down this long before he reacts
  const float kBack_s      = 0.3f;    // upright this long before the eyes fall back
  const float kCooldown_s  = 20.f;
  const float kMax_s       = 60.f;
  const u8 kLocked = (u8)AnimTrackFlag::BODY_TRACK;
  float Now() { return BaseStationTimer::getInstance()->GetCurrentTimeInSeconds(); }
}

BehaviorWallyUpsideDown::BehaviorWallyUpsideDown(const Json::Value& config)
: ICozmoBehavior(config)
{
}

float BehaviorWallyUpsideDown::Upness() const
{
  const auto& info = GetBEI().GetRobotInfo();
  return std::cos(info.GetPitchAngle().ToFloat()) * std::cos(info.GetRollAngle().ToFloat());
}

bool BehaviorWallyUpsideDown::WantsToBeActivatedBehavior() const
{
  const float now = Now();
  if( Upness() > kUpsideDown || GetBEI().GetRobotInfo().IsOnChargerContacts() ) {
    _upsideSince_s = -1.f;
    return false;
  }
  if( _upsideSince_s < 0.f ) { _upsideSince_s = now; }
  return (now - _upsideSince_s) >= kHold_s && (now - _lastEnd_s) >= kCooldown_s;
}

void BehaviorWallyUpsideDown::OnBehaviorActivated()
{
  _start_s = Now();
  _uprightSince_s = -1.f;
  _gettingOut = false;
  const auto& info = GetBEI().GetRobotInfo();
  LOG_WARNING("WallyUpsideDown.Start", "upside down (pitch %.0f roll %.0f deg)",
              info.GetPitchAngle().getDegrees(), info.GetRollAngle().getDegrees());
  DelegateIfInControl(new PlayAnimationAction(kGetIn, 1, true, kLocked), [this]() {
    DelegateIfInControl(new PlayAnimationAction(kLoop, 0, true, kLocked));
  });
}

void BehaviorWallyUpsideDown::OnBehaviorDeactivated()
{
  _lastEnd_s = Now();
  _upsideSince_s = -1.f;
}

void BehaviorWallyUpsideDown::BehaviorUpdate()
{
  if( !IsActivated() || _gettingOut ) { return; }
  const float now = Now();
  if( Upness() >= kUpright ) {
    if( _uprightSince_s < 0.f ) { _uprightSince_s = now; }
  } else {
    _uprightSince_s = -1.f;
  }
  const bool upright = _uprightSince_s >= 0.f && (now - _uprightSince_s) >= kBack_s;
  if( upright || (now - _start_s) >= kMax_s ) {
    _gettingOut = true;
    CancelDelegates(false);
    LOG_WARNING("WallyUpsideDown.End", "%s after %.1f s", upright ? "upright again" : "time limit", now - _start_s);
    DelegateIfInControl(new PlayAnimationAction(kGetOut, 1, true, kLocked));
  }
}

} // namespace Vector
} // namespace Anki
