/**
 * File: behaviorWallyBigFright.cpp
 *
 * Description: WallyOS. Static burst after a real drop or a very fast pick-up, then a relieved sigh.
 **/

#include "engine/aiComponent/behaviorComponent/behaviors/wally/behaviorWallyBigFright.h"

#include "clad/robotInterface/messageRobotToEngine.h"
#include "coretech/common/engine/jsonTools.h"
#include "coretech/common/engine/utils/timer.h"
#include "engine/actions/animActions.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/behaviorExternalInterface.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/beiRobotInfo.h"
#include "util/logging/logging.h"

#include <cmath>

namespace Anki {
namespace Vector {

namespace {
  const char* kMinFallKey    = "minFall_ms";
  const char* kFastPickupKey = "fastPickup_mmps2";
  const char* kCooldownKey   = "cooldown_s";
  const char* kStaticAnim    = "anim_wally_fx_static_01";
  const char* kScaredAnim    = "anim_wally_fx_scared_loop_01";
  const char* kReliefAnim    = "anim_wally_fx_relief_01";
  const float kGravity_mmps2 = 9810.f;
  const size_t kWindow       = 15;      // ~0.5 s of robot state messages
  const float kAgitated_mmps2 = 1500.f; // more than this = still being moved around
  const u8 kLocked = (u8)AnimTrackFlag::BODY_TRACK | (u8)AnimTrackFlag::LIFT_TRACK;
  float Now() { return BaseStationTimer::getInstance()->GetCurrentTimeInSeconds(); }
}

BehaviorWallyBigFright::BehaviorWallyBigFright(const Json::Value& config)
: ICozmoBehavior(config)
{
  _iConfig.minFall_ms       = config.get(kMinFallKey, _iConfig.minFall_ms).asFloat();
  _iConfig.fastPickup_mmps2 = config.get(kFastPickupKey, _iConfig.fastPickup_mmps2).asFloat();
  _iConfig.cooldown_s       = config.get(kCooldownKey, _iConfig.cooldown_s).asFloat();
  SubscribeToTags(std::set<RobotInterface::RobotToEngineTag>{ RobotInterface::RobotToEngineTag::state,
                                                             RobotInterface::RobotToEngineTag::fallingEvent });
}

void BehaviorWallyBigFright::GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const
{
  expectedKeys.insert({ kMinFallKey, kFastPickupKey, kCooldownKey });
}

void BehaviorWallyBigFright::AlwaysHandleInScope(const RobotToEngineEvent& event)
{
  const float now = Now();
  switch( event.GetData().GetTag() ) {
    case RobotInterface::RobotToEngineTag::fallingEvent:
    {
      const auto& msg = event.GetData().Get_fallingEvent();
      const bool nearCharger = (now - _lastOnCharger_s) < _iConfig.chargerQuiet_s;
      float peak = 0.f;
      for( float d : _devs ) { peak = std::max(peak, d); }
      LOG_WARNING("WallyBigFright.Fall", "free fall %u ms, bump so far %.0f mm/s2%s", msg.duration_ms, peak,
                  nearCharger ? " (just left the charger: ignored)" : "");
      // a real drop: a long free fall, not a lift off the charger, and a landing bump (now or very soon)
      if( (msg.duration_ms >= _iConfig.minFall_ms) && !nearCharger ) {
        _fallAt_s = now;
        _fallPeak = peak;
      }
      break;
    }
    case RobotInterface::RobotToEngineTag::state:
    {
      const auto& a = event.GetData().Get_state().accel;
      const float dev = std::abs(std::sqrt(a.x * a.x + a.y * a.y + a.z * a.z) - kGravity_mmps2);
      _devs.push_back(dev);
      if( _devs.size() > kWindow ) { _devs.pop_front(); }
      if( dev > kAgitated_mmps2 ) { _lastAgitated_s = now; }
      if( GetBEI().GetRobotInfo().IsOnChargerContacts() ) { _lastOnCharger_s = now; }
      if( _fallAt_s >= 0.f ) {
        _fallPeak = std::max(_fallPeak, dev);
        if( _fallPeak >= _iConfig.impact_mmps2 ) {
          LOG_WARNING("WallyBigFright.Drop", "landed with %.0f mm/s2: big fright", _fallPeak);
          _frightAt_s = now;
          _fallAt_s = -1.f;
        } else if( now - _fallAt_s > 0.4f ) {
          LOG_WARNING("WallyBigFright.NoDrop", "no landing bump (%.0f mm/s2): not a drop", _fallPeak);
          _fallAt_s = -1.f;
        }
      }
      const OffTreadsState treads = GetBEI().GetRobotInfo().GetOffTreadsState();
      if( _lastTreads == OffTreadsState::OnTreads && treads == OffTreadsState::InAir ) {
        float peak = 0.f;
        size_t high = 0;
        for( float d : _devs ) { peak = std::max(peak, d); if( d >= _iConfig.fastPickup_mmps2 ) { ++high; } }
        const bool nearCharger = (now - _lastOnCharger_s) < _iConfig.chargerQuiet_s;
        // snatched: a hard jerk lasting several samples (a brisk normal pick-up is one short spike), not off the charger
        const bool snatched = (high >= 3) && !nearCharger;
        LOG_WARNING("WallyBigFright.Pickup", "picked up, peak %.0f mm/s2, %zu samples over %.0f%s -> %s", peak, high,
                    _iConfig.fastPickup_mmps2, nearCharger ? " (just left the charger)" : "", snatched ? "big fright" : "fine");
        if( snatched ) {
          _frightAt_s = now;
        }
      }
      _lastTreads = treads;
      break;
    }
    default:
      break;
  }
}

bool BehaviorWallyBigFright::WantsToBeActivatedBehavior() const
{
  const float now = Now();
  if( _frightAt_s < 0.f || (now - _frightAt_s) > _iConfig.window_s ) { return false; }
  if( (now - _lastRun_s) < _iConfig.cooldown_s ) { return false; }
  return !GetBEI().GetRobotInfo().IsOnChargerContacts();
}

void BehaviorWallyBigFright::OnBehaviorActivated()
{
  _frightAt_s = -1.f;
  _lastRun_s = Now();
  _state = State::Static;
  LOG_WARNING("WallyBigFright.Start", "static burst");
  DelegateIfInControl(new PlayAnimationAction(kStaticAnim, 1, true, kLocked), [this]() {
    // still on his treads or in someone's hands: stay a little scared until it is calm; on his back or side
    // the physical reactions take over
    const OffTreadsState treads = GetBEI().GetRobotInfo().GetOffTreadsState();
    if( treads == OffTreadsState::OnTreads || treads == OffTreadsState::InAir ) {
      WaitUntilCalm();
    } else {
      CancelSelf();
    }
  });
}

void BehaviorWallyBigFright::WaitUntilCalm()
{
  _state = State::Scared;
  _scaredSince_s = Now();
  DelegateIfInControl(new PlayAnimationAction(kScaredAnim, 0, true, kLocked));
}

void BehaviorWallyBigFright::Relief()
{
  _state = State::Relief;
  CancelDelegates(false);
  LOG_WARNING("WallyBigFright.Relief", "calm again after %.1f s", Now() - _scaredSince_s);
  DelegateIfInControl(new PlayAnimationAction(kReliefAnim, 1, true, kLocked), [this]() { CancelSelf(); });
}

void BehaviorWallyBigFright::BehaviorUpdate()
{
  if( !IsActivated() ) { return; }
  const float now = Now();
  // never hold on with nothing to do (that would block voice commands and everything below), and never
  // longer than the scared time plus the clips
  if( !IsControlDelegated() || (now - _lastRun_s) > (_iConfig.maxScared_s + 10.f) ) {
    LOG_WARNING("WallyBigFright.End", "done (state %d, %.1f s)", (int)_state, now - _lastRun_s);
    CancelSelf();
    return;
  }
  if( _state != State::Scared ) { return; }
  const auto& info = GetBEI().GetRobotInfo();
  const OffTreadsState treads = info.GetOffTreadsState();
  if( treads != OffTreadsState::OnTreads && treads != OffTreadsState::InAir ) {
    CancelSelf();   // on his back / side / face: let the physical reactions handle it
    return;
  }
  const bool still = (now - _lastAgitated_s) >= _iConfig.calm_s;  // nobody moving him around any more
  if( still || (now - _scaredSince_s) >= _iConfig.maxScared_s ) {
    Relief();
  }
}

} // namespace Vector
} // namespace Anki
