/**
 * File: behaviorWallyChargerGrace.cpp
 *
 * Description: WallyOS. Stay put for up to a minute when the charger contact drops while charging and still.
 **/

#include "engine/aiComponent/behaviorComponent/behaviors/wally/behaviorWallyChargerGrace.h"

#include "coretech/common/engine/utils/timer.h"
#include "coretech/common/engine/utils/wallyEvent.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/behaviorExternalInterface.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/beiRobotInfo.h"
#include "engine/aiComponent/behaviorComponent/userIntentComponent.h"
#include "engine/components/movementComponent.h"
#include "util/console/consoleInterface.h"
#include "util/logging/logging.h"

#define LOG_CHANNEL "Behaviors"

namespace Anki {
namespace Vector {

namespace {
#define CONSOLE_GROUP "Wally.ChargerGrace"
  CONSOLE_VAR(float, kWallyChargerGrace_s, CONSOLE_GROUP, 60.0f);
  // the contact must have been there, charging and still, this recently for a drop to count as a flicker
  CONSOLE_VAR(float, kWallyChargerStillWindow_s, CONSOLE_GROUP, 0.5f);
#undef CONSOLE_GROUP
}

BehaviorWallyChargerGrace::BehaviorWallyChargerGrace(const Json::Value& config)
: ICozmoBehavior(config)
{
}

bool BehaviorWallyChargerGrace::WantsToBeActivatedBehavior() const
{
  if( _graceStart_s < 0.0f ) {
    return false;
  }
  const auto& robotInfo = GetBEI().GetRobotInfo();
  const float now_s = BaseStationTimer::getInstance()->GetCurrentTimeInSeconds();
  const auto& uic = GetBehaviorComp<UserIntentComponent>();
  const bool hasIntent = uic.IsAnyUserIntentPending() || uic.IsAnyUserIntentActive();
  return !robotInfo.IsOnChargerContacts() &&
         (robotInfo.GetOffTreadsState() == OffTreadsState::OnTreads) &&
         ((now_s - _graceStart_s) < kWallyChargerGrace_s) &&
         !hasIntent;
}

void BehaviorWallyChargerGrace::OnBehaviorActivated()
{
  // nothing to do: just stay still while active
  LOG_WARNING("BehaviorWallyChargerGrace.Start", "charger contact dropped while charging, waiting up to %.0f s",
              kWallyChargerGrace_s);
}

void BehaviorWallyChargerGrace::BehaviorUpdate()
{
  const auto& robotInfo = GetBEI().GetRobotInfo();
  const float now_s = BaseStationTimer::getInstance()->GetCurrentTimeInSeconds();
  const bool onContacts = robotInfo.IsOnChargerContacts();
  const bool charging = robotInfo.IsCharging();
  const bool moving = robotInfo.GetMoveComponent().IsMoving();
  const bool onTreads = (robotInfo.GetOffTreadsState() == OffTreadsState::OnTreads);

  if( onContacts && charging && !moving && onTreads ) {
    _lastStillCharging_s = now_s;
  }

  if( _wasOnContacts && !onContacts ) {
    // contact dropped: a flicker only if he was charging and sitting still just now (not driving off on purpose,
    // not picked up, not full)
    const bool full = (robotInfo.GetBatteryLevel() == BatteryLevel::Full);
    const bool wasStill = (_lastStillCharging_s >= 0.0f) && ((now_s - _lastStillCharging_s) <= kWallyChargerStillWindow_s);
    if( _wasCharging && wasStill && !moving && onTreads && !full ) {
      if( _graceStart_s < 0.0f ) {
        _graceStart_s = now_s; // a flapping contact doesn't restart the minute
      }
    }
  }

  if( _graceStart_s >= 0.0f ) {
    if( onContacts ) {
      if( IsActivated() ) {
        LOG_WARNING("BehaviorWallyChargerGrace.ContactBack", "contact back after %.1f s", now_s - _graceStart_s);
      }
      // a real flicker (he sat still and charging, the contact came back by itself): wire-pod counts them for the
      // Battery card. Once per drop, only when it happens.
      WallyEvent::Post("charger_flicker=1");
      _graceStart_s = -1.0f;
      if( IsActivated() ) {
        CancelSelf();
      }
    } else if( (now_s - _graceStart_s) >= kWallyChargerGrace_s || !onTreads ) {
      if( IsActivated() ) {
        LOG_WARNING("BehaviorWallyChargerGrace.End", "%s", onTreads ? "no contact after the grace minute" : "picked up");
      }
      _graceStart_s = -1.0f;
      if( IsActivated() ) {
        CancelSelf();
      }
    }
  }

  // never hold up "hey Wally" or a voice command while waiting (and never past the grace minute)
  if( IsActivated() ) {
    const auto& uic = GetBehaviorComp<UserIntentComponent>();
    if( uic.IsTriggerWordPending() || uic.IsAnyUserIntentPending() || uic.IsAnyUserIntentActive() ) {
      LOG_WARNING("BehaviorWallyChargerGrace.Voice", "someone is talking to him: grace ends");
      _graceStart_s = -1.0f;
      CancelSelf();
    } else if( _graceStart_s < 0.0f ) {
      CancelSelf();
    }
  }

  _wasOnContacts = onContacts;
  _wasCharging = charging;
}

} // namespace Vector
} // namespace Anki
