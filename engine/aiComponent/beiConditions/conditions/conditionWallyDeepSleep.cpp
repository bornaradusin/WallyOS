/**
 * File: conditionWallyDeepSleep.cpp
 *
 *
 * Description: WallyOS. True while Deep sleep is on (behaviorWallyDeepSleep.h)
 *
 *
 **/

#include "engine/aiComponent/beiConditions/conditions/conditionWallyDeepSleep.h"

#include "engine/aiComponent/behaviorComponent/behaviors/wally/behaviorWallyDeepSleep.h"

namespace Anki {
namespace Vector {

ConditionWallyDeepSleep::ConditionWallyDeepSleep(const Json::Value& config)
  : IBEICondition(config)
{
}
  
bool ConditionWallyDeepSleep::AreConditionsMetInternal(BehaviorExternalInterface& bei) const
{
  return BehaviorWallyDeepSleep::IsOn();
}
  
} // namespace
} // namespace
