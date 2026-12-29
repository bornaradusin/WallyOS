/**
 * File: behaviorWallyAlarm.cpp
 *
 * Description: WallyOS. Rings the backup alarm (see behaviorWallyAlarm.h).
 **/

#include "engine/aiComponent/behaviorComponent/behaviors/wally/behaviorWallyAlarm.h"

#include "audioEngine/multiplexer/audioCladMessageHelper.h"
#include "coretech/common/engine/utils/timer.h"
#include "engine/actions/animActions.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/behaviorExternalInterface.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/beiRobotInfo.h"
#include "engine/aiComponent/behaviorComponent/behaviors/wally/wallyAlarm.h"
#include "engine/aiComponent/behaviorComponent/userIntentComponent.h"
#include "engine/audio/engineRobotAudioClient.h"
#include "engine/components/sensors/touchSensorComponent.h"
#include "engine/components/settingsManager.h"

namespace Anki {
namespace Vector {

namespace {
  const float kVolumeEvery_s = 1.0f;   // something else may set the volume meanwhile (Quiet mode, an SDK client)
  const u8 kNoDriving = (u8)AnimTrackFlag::BODY_TRACK;
}

BehaviorWallyAlarm::BehaviorWallyAlarm(const Json::Value& config)
: ICozmoBehavior(config)
{
}

bool BehaviorWallyAlarm::WantsToBeActivatedBehavior() const
{
  return WallyAlarm::ShouldRing();
}

void BehaviorWallyAlarm::OnBehaviorActivated()
{
  _dVars = DynamicVariables();

  // his wake word stops it; he doesn't listen for a command after it
  namespace AECH = AudioEngine::Multiplexer::CladMessageHelper;
  const auto earCon = AudioMetaData::GameEvent::GenericEvent::Play__Robot_Vic_Sfx__Wake_Word_On;
  SmartPushResponseToTriggerWord(AnimationTrigger::Count,
                                 AECH::CreatePostAudioEvent(earCon, AudioMetaData::GameObjectType::Behavior, 0),
                                 StreamAndLightEffect::StreamingDisabled);

  WallyAlarm::SetRinging(true);
  ApplyVolume();
  DelegateIfInControl(new TriggerAnimationAction(AnimationTrigger::TimerRingGetIn, 1, true, kNoDriving),
                      [this]() { Ring(); });
}

void BehaviorWallyAlarm::Ring()
{
  DelegateIfInControl(new TriggerAnimationAction(AnimationTrigger::TimerRing, 1, true, kNoDriving),
                      [this]() { Ring(); });
}

void BehaviorWallyAlarm::ApplyVolume()
{
  _dVars.nextVolume_s = BaseStationTimer::getInstance()->GetCurrentTimeInSeconds() + kVolumeEvery_s;
  GetBEI().GetRobotAudioClient().SetRobotMasterVolume(static_cast<external_interface::Volume>(WallyAlarm::Volume()));
}

void BehaviorWallyAlarm::BehaviorUpdate()
{
  if( !IsActivated() || _dVars.stopping ) {
    return;
  }

  auto& uic = GetBehaviorComp<UserIntentComponent>();
  const bool pressed = GetBEI().GetTouchSensorComponent().GetIsPressed() ||
                       GetBEI().GetRobotInfo().IsPowerButtonPressed();
  if( pressed && _dVars.released ) {
    WallyAlarm::Finish("touched");
  } else if( uic.IsTriggerWordPending() ) {
    uic.ClearPendingTriggerWord();
    WallyAlarm::Finish("wake word");
  }
  _dVars.released |= !pressed;

  if( !WallyAlarm::KeepRinging() ) {
    _dVars.stopping = true;
    CancelDelegates(false);
    DelegateIfInControl(new TriggerAnimationAction(AnimationTrigger::TimerRingGetOut, 1, true, kNoDriving),
                        [this]() { CancelSelf(); });
    return;
  }

  if( BaseStationTimer::getInstance()->GetCurrentTimeInSeconds() >= _dVars.nextVolume_s ) {
    ApplyVolume();
  }
}

void BehaviorWallyAlarm::OnBehaviorDeactivated()
{
  // interrupted (he is being switched off): the alarm stays stored
  WallyAlarm::SetRinging(false);

  const auto& settings = GetBEI().GetSettingsManager();
  const auto volume = settings.GetRobotSettingAsUInt(external_interface::RobotSetting::master_volume);
  GetBEI().GetRobotAudioClient().SetRobotMasterVolume(static_cast<external_interface::Volume>(volume));
}

} // namespace Vector
} // namespace Anki
