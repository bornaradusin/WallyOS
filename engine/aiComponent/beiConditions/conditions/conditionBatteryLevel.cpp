/**
 * File: conditionBatteryLevel
 *
 * Author: Matt Michini
 * Created: 2018-03-07
 *
 * Description: Checks if the battery level matches the one supplied in config
 *
 * Copyright: Anki, Inc. 2018
 *
 **/

#include "engine/aiComponent/beiConditions/conditions/conditionBatteryLevel.h"
#include "engine/components/battery/batteryComponent.h"

#include "clad/types/batteryTypes.h"
#include "coretech/common/engine/jsonTools.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/behaviorExternalInterface.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/beiRobotInfo.h"

namespace Anki {
namespace Vector {

ConditionBatteryLevel::ConditionBatteryLevel(const Json::Value& config)
  : IBEICondition(config)
{
  const std::string& targetLevelStr = JsonTools::ParseString(config, "targetBatteryLevel", "ConditionBatteryLevel.Config");
  ANKI_VERIFY(BatteryLevelFromString(targetLevelStr, _targetBatteryLevel),
              "ConditionBatteryLevel.Config.IncorrectString",
              "%s is not a valid BatteryLevel",
              targetLevelStr.c_str());
  _maxVolts = config.get("maxVolts", 0.f).asFloat();
}

bool ConditionBatteryLevel::AreConditionsMetInternal(BehaviorExternalInterface& bei) const
{
  const auto currBatteryLevel = bei.GetRobotInfo().GetBatteryLevel();
  if( currBatteryLevel != _targetBatteryLevel ) {
    return false;
  }
  if( _maxVolts > 0.f ) {
    const auto& robotInfo = bei.GetRobotInfo();
    const float volts = robotInfo.GetBatteryComponent().GetBatteryVolts();
    return !robotInfo.IsOnChargerContacts() && (volts > 0.f) && (volts <= _maxVolts);
  }
  return true;
}

}
}
