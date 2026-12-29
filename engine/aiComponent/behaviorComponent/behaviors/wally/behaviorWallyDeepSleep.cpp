/**
 * File: behaviorWallyDeepSleep.cpp
 *
 * Description: WallyOS. Deep sleep (see behaviorWallyDeepSleep.h).
 **/

#include "engine/aiComponent/behaviorComponent/behaviors/wally/behaviorWallyDeepSleep.h"

#include "coretech/common/engine/utils/wallyEvent.h"
#include "engine/actions/animActions.h"
#include "engine/actions/basicActions.h"
#include "engine/aiComponent/behaviorComponent/behaviorContainer.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/behaviorExternalInterface.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/beiRobotInfo.h"
#include "engine/aiComponent/behaviorComponent/sleepTracker.h"
#include "engine/components/backpackLights/engineBackpackLightComponent.h"
#include "util/logging/logging.h"

#include <cstdio>
#include <cstring>
#include <unistd.h>

#define LOG_CHANNEL "Behaviors"

namespace Anki {
namespace Vector {

namespace {
  const char* kFile = "/data/data/com.anki.victor/persistent/wally/deep_sleep";
  const float kHold_s = 600.f;
  const u8 kFaceOnly = (u8)AnimTrackFlag::AUDIO_TRACK | (u8)AnimTrackFlag::HEAD_TRACK |
                       (u8)AnimTrackFlag::LIFT_TRACK | (u8)AnimTrackFlag::BODY_TRACK;
  const u8 kSilent = (u8)AnimTrackFlag::AUDIO_TRACK | (u8)AnimTrackFlag::BODY_TRACK;

  bool s_loaded = false;
  bool s_on = false;
  bool s_getIn = false;     // just switched on: close his eyes the usual way (not after a restart or an SDK client)
}

bool BehaviorWallyDeepSleep::IsOn()
{
  if( !s_loaded ) {
    s_loaded = true;
    char buf[8] = {0};
    if( FILE* f = fopen(kFile, "r") ) {
      if( fgets(buf, sizeof(buf), f) == nullptr ) { buf[0] = 0; }
      fclose(f);
    }
    s_on = (strncmp(buf, "on", 2) == 0);
  }
  return s_on;
}

void BehaviorWallyDeepSleep::Set(bool on)
{
  s_getIn = on && !IsOn();
  s_on = on;
  LOG_INFO("BehaviorWallyDeepSleep.Set", "%s", on ? "on" : "off");
  if( FILE* f = fopen(kFile, "w") ) {
    fputs(on ? "on\n" : "off\n", f);
    fflush(f);
    fsync(fileno(f));
    fclose(f);
  } else {
    LOG_ERROR("BehaviorWallyDeepSleep.Set.Failed", "Can't write %s", kFile);
  }
  WallyEvent::ReportNow();
}

BehaviorWallyDeepSleep::BehaviorWallyDeepSleep(const Json::Value& config)
: ICozmoBehavior(config)
{
}

void BehaviorWallyDeepSleep::InitBehavior()
{
  const auto& BC = GetBEI().GetBehaviorContainer();
  _wiggleBehavior = BC.FindBehaviorByID(BEHAVIOR_ID(WiggleBackOntoChargerFromPlatform));
  _wakeUpBehavior = BC.FindBehaviorByID(BEHAVIOR_ID(SleepingWakeUp));
}

void BehaviorWallyDeepSleep::GetAllDelegates(std::set<IBehavior*>& delegates) const
{
  delegates.insert(_wiggleBehavior.get());
  delegates.insert(_wakeUpBehavior.get());
}

void BehaviorWallyDeepSleep::OnBehaviorActivated()
{
  _dVars = DynamicVariables();
  _dVars.asleep = true;
  _dVars.wasOnContacts = GetBEI().GetRobotInfo().IsOnChargerContacts();

  // his wake word and the back button's "listen" do nothing
  SmartPushEmptyResponseToTriggerWord();
  SmartDisableEngineResponseToTriggerWord();
  SmartRequestPowerSaveMode();
  SmartDisableKeepFaceAlive();
  GetBEI().GetSleepTracker().SetIsSleeping(true);

  if( s_getIn ) {
    s_getIn = false;
    DelegateIfInControl(new TriggerAnimationAction(AnimationTrigger::GoToSleepGetIn, 1, true, kSilent),
                        [this]() { Sleep(); });
  } else {
    Sleep();
  }
}

void BehaviorWallyDeepSleep::Sleep()
{
  GetBEI().GetBackpackLightComponent().SetBackpackAnimation(BackpackAnimationTrigger::Sleeping);
  // his sleeping face without the snoring and stirring, then nothing for a while
  DelegateIfInControl(new TriggerAnimationAction(AnimationTrigger::GoToSleepSleeping, 1, true, kFaceOnly),
                      [this]() {
    DelegateIfInControl(new WaitAction(kHold_s), [this]() { Sleep(); });
  });
}

void BehaviorWallyDeepSleep::StopSleeping()
{
  if( _dVars.asleep ) {
    _dVars.asleep = false;
    GetBEI().GetSleepTracker().SetIsSleeping(false);
    GetBEI().GetBackpackLightComponent().ClearAllBackpackLightConfigs();
  }
}

void BehaviorWallyDeepSleep::BehaviorUpdate()
{
  if( !IsActivated() || !_dVars.asleep ) {
    return;
  }

  if( !IsOn() ) {
    // switched off: wake up like in the morning
    StopSleeping();
    CancelDelegates(false);
    SmartRemovePowerSaveModeRequest();
    SmartReEnableKeepFaceAlive();
    if( !_wakeUpBehavior->WantsToBeActivated() ||
        !DelegateIfInControl(_wakeUpBehavior.get(), [this]() { CancelSelf(); }) ) {
      CancelSelf();
    }
    return;
  }

  // same as SleepCycle: back onto his charger if he was on it and the contact is lost
  const bool onContacts = GetBEI().GetRobotInfo().IsOnChargerContacts();
  if( !_dVars.wiggling && _dVars.wasOnContacts && !onContacts && _wiggleBehavior->WantsToBeActivated() ) {
    _dVars.wiggling = true;
    CancelDelegates(false);
    DelegateIfInControl(_wiggleBehavior.get(), [this]() {
      // one try, until he has contact again
      _dVars.wiggling = false;
      _dVars.wasOnContacts = false;
      Sleep();
    });
    return;
  }
  if( !_dVars.wiggling && onContacts ) {
    _dVars.wasOnContacts = true;
  }
}

void BehaviorWallyDeepSleep::OnBehaviorDeactivated()
{
  StopSleeping();
}

} // namespace Vector
} // namespace Anki
