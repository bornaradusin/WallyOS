/**
 * File: conditionFindHomeGaveUp.h
 *
 * Description: WallyOS. True when the charger search gave up minGiveUps times or has been going on for
 *              maxSearch_s since he was last on the charger, picked up or touched. With "helpAsked": false
 *              only until he asked for help, with "helpAsked": true only after that (or askTimeout_s after
 *              giving up). Picking him up, touching him or putting him on the charger starts over.
 *
 **/

#ifndef __Engine_AiComponent_BeiConditions_Conditions_ConditionFindHomeGaveUp_H__
#define __Engine_AiComponent_BeiConditions_Conditions_ConditionFindHomeGaveUp_H__

#include "engine/aiComponent/beiConditions/iBEICondition.h"

namespace Anki {
namespace Vector {

class ConditionFindHomeGaveUp : public IBEICondition
{
public:
  explicit ConditionFindHomeGaveUp(const Json::Value& config);

protected:
  virtual bool AreConditionsMetInternal(BehaviorExternalInterface& behaviorExternalInterface) const override;

private:
  int   _minGiveUps   = 2;
  float _maxSearch_s  = 600.0f;
  float _askTimeout_s = 180.0f;
  float _staleAfter_s = 600.0f;
  bool  _helpAsked    = false;
};

} // namespace
} // namespace

#endif
