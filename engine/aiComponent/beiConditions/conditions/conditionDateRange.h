/**
 * File: conditionDateRange.h
 *
 * Description: WallyOS. True when today's local date is inside a yearly range, for example from "12-01" to
 *              "01-06" (month-day, both days included; a range may run over New Year). False while the robot
 *              doesn't know the date.
 *
 **/

#ifndef __Engine_AiComponent_BeiConditions_Conditions_ConditionDateRange_H__
#define __Engine_AiComponent_BeiConditions_Conditions_ConditionDateRange_H__

#include "engine/aiComponent/beiConditions/iBEICondition.h"

namespace Anki {
namespace Vector {

class ConditionDateRange : public IBEICondition
{
public:

  explicit ConditionDateRange(const Json::Value& config);

protected:

  virtual bool AreConditionsMetInternal(BehaviorExternalInterface& behaviorExternalInterface) const override;

private:
  int _from = 0;   // month * 100 + day
  int _to = 0;
};

} // namespace
} // namespace


#endif
