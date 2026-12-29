/**
 * File: conditionWallyDeepSleep.h
 *
 *
 * Description: WallyOS. True while Deep sleep is on (behaviorWallyDeepSleep.h)
 *
 *
 **/

#ifndef __Engine_AiComponent_BeiConditions_Conditions_ConditionWallyDeepSleep_H__
#define __Engine_AiComponent_BeiConditions_Conditions_ConditionWallyDeepSleep_H__

#include "engine/aiComponent/beiConditions/iBEICondition.h"

namespace Anki {
namespace Vector {

class ConditionWallyDeepSleep : public IBEICondition
{
public:
  
  explicit ConditionWallyDeepSleep(const Json::Value& config);

protected:
  
  virtual bool AreConditionsMetInternal(BehaviorExternalInterface& behaviorExternalInterface) const override;
};
  
} // namespace
} // namespace


#endif
