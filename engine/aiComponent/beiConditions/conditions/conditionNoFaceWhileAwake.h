/**
 * File: conditionNoFaceWhileAwake.h
 *
 * Description: WallyOS. True when the robot has been awake for at least minTime_s and has not seen a face
 *              during that time.
 *
 **/

#ifndef __Engine_AiComponent_BeiConditions_Conditions_ConditionNoFaceWhileAwake_H__
#define __Engine_AiComponent_BeiConditions_Conditions_ConditionNoFaceWhileAwake_H__

#include "engine/aiComponent/beiConditions/iBEICondition.h"

namespace Anki {
namespace Vector {

class ConditionNoFaceWhileAwake : public IBEICondition
{
public:

  explicit ConditionNoFaceWhileAwake(const Json::Value& config);

protected:

  virtual bool AreConditionsMetInternal(BehaviorExternalInterface& behaviorExternalInterface) const override;

private:
  float _minTime_s = 2700.0f;
};

} // namespace
} // namespace


#endif
