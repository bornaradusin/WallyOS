/**
 * File: behaviorWallyChargeMeter.cpp
 *
 * Description: WallyOS. Charge meter after docking, combined with his proud moment on the charger.
 **/

#include "engine/aiComponent/behaviorComponent/behaviors/wally/behaviorWallyChargeMeter.h"

#include "coretech/common/engine/utils/timer.h"
#include "engine/actions/animActions.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/behaviorExternalInterface.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/beiRobotInfo.h"
#include "engine/components/battery/batteryComponent.h"
#include "engine/moodSystem/moodManager.h"
#include "util/logging/logging.h"

#include <cmath>
#include <vector>

namespace Anki {
namespace Vector {

namespace {
  const char* kProudKey     = "proudAnimName";
  const char* kFreshKey     = "freshDock_s";
  const char* kCooldownKey  = "cooldown_s";
  const char* kConfidentKey = "minConfident";
  const float kEmpty_V = 3.6f, kFull_V = 4.1f;   // Vector's usable range, off the charger
  const u8 kLocked = (u8)AnimTrackFlag::BODY_TRACK;   // the lift is part of his proud moment
  float Now() { return BaseStationTimer::getInstance()->GetCurrentTimeInSeconds(); }
}

BehaviorWallyChargeMeter::BehaviorWallyChargeMeter(const Json::Value& config)
: ICozmoBehavior(config)
{
  _proudAnim    = config.get(kProudKey, "anim_wally_proud_01").asString();
  _freshDock_s  = config.get(kFreshKey, _freshDock_s).asFloat();
  _cooldown_s   = config.get(kCooldownKey, _cooldown_s).asFloat();
  _minConfident = config.get(kConfidentKey, _minConfident).asFloat();
}

void BehaviorWallyChargeMeter::GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const
{
  expectedKeys.insert({ kProudKey, kFreshKey, kCooldownKey, kConfidentKey });
}

bool BehaviorWallyChargeMeter::FreshDock(float& volts, int& dockId) const
{
  const auto& info = GetBEI().GetRobotInfo();
  if( !info.IsOnChargerContacts() ) { return false; }
  const float onFor = info.GetOnChargerDurationSec();
  dockId = (int)std::lround(Now() - onFor);       // when he got on the contacts
  volts = info.GetBatteryComponent().GetBatteryVoltsAtLastDock();
  return onFor < _freshDock_s && volts > 3.0f && dockId != _lastMeterDock;
}

bool BehaviorWallyChargeMeter::WantsToBeActivatedBehavior() const
{
  float volts; int dock;
  if( FreshDock(volts, dock) ) { return true; }
  return (Now() - _lastProud_s) >= _cooldown_s &&
         GetBEI().GetMoodManager().GetEmotionValue(EmotionType::Confident) >= _minConfident &&
         GetBEI().GetMoodManager().GetEmotionValue(EmotionType::Grumpy) < 0.3f;   // WallyOS: not while grumpy
}

void BehaviorWallyChargeMeter::OnBehaviorActivated()
{
  float volts = 0.f; int dock = -1;
  _lastProud_s = Now();
  if( FreshDock(volts, dock) ) {
    _lastMeterDock = dock;
    const float level = (volts - kEmpty_V) / (kFull_V - kEmpty_V);
    const int segs = std::max(1, std::min(5, (int)std::lround(level * 5.f)));
    const std::string anim = "anim_wally_fx_charge_meter_" + std::to_string(segs);
    LOG_WARNING("WallyChargeMeter.Meter", "docked at %.2f V -> %d of 5", volts, segs);
    DelegateIfInControl(new PlayAnimationAction(anim, 1, true, kLocked));
    return;
  }
  // "anim_a|anim_b": one of them at random
  std::vector<std::string> alts;
  size_t start = 0, bar;
  while( (bar = _proudAnim.find('|', start)) != std::string::npos ) { alts.push_back(_proudAnim.substr(start, bar - start)); start = bar + 1; }
  alts.push_back(_proudAnim.substr(start));
  // the same behaviour also runs off the charger (one shared cooldown): the body only stays still on the charger
  const u8 locked = GetBEI().GetRobotInfo().IsOnChargerContacts() ? kLocked : (u8)AnimTrackFlag::NO_TRACKS;
  DelegateIfInControl(new PlayAnimationAction(alts[GetRNG().RandInt((int)alts.size())], 1, true, locked));
}

} // namespace Vector
} // namespace Anki
