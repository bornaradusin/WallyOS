/**
 * File: conditionFindHomeGaveUp.cpp
 *
 * Description: WallyOS. See the header.
 *
 **/

#include "engine/aiComponent/beiConditions/conditions/conditionFindHomeGaveUp.h"

#include "json/json.h"

#include "coretech/common/engine/utils/timer.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/behaviorExternalInterface.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/beiRobotInfo.h"
#include "engine/aiComponent/behaviorComponent/behaviors/basicWorldInteractions/wallyFindHomeState.h"
#include "engine/components/sensors/touchSensorComponent.h"

namespace Anki {
namespace Vector {

ConditionFindHomeGaveUp::ConditionFindHomeGaveUp(const Json::Value& config)
  : IBEICondition(config)
{
  _minGiveUps   = config.get( "minGiveUps", _minGiveUps ).asInt();
  _maxSearch_s  = config.get( "maxSearch_s", _maxSearch_s ).asFloat();
  _askTimeout_s = config.get( "askTimeout_s", _askTimeout_s ).asFloat();
  _staleAfter_s = config.get( "staleAfter_s", _staleAfter_s ).asFloat();
  _helpAsked    = config.get( "helpAsked", _helpAsked ).asBool();
}

bool ConditionFindHomeGaveUp::AreConditionsMetInternal(BehaviorExternalInterface& bei) const
{
  auto& state = WallyFindHomeState::Get();
  if( !state.Active() ) {
    return false;
  }

  const float now = BaseStationTimer::getInstance()->GetCurrentTimeInSeconds();
  const auto& robotInfo = bei.GetRobotInfo();

  // anything that means someone helped him (or he's home) starts the search over
  if( robotInfo.IsOnChargerContacts() ) {
    state.Reset("on charger");
    return false;
  }
  if( robotInfo.GetOffTreadsState() != OffTreadsState::OnTreads ) {
    state.Reset("picked up");
    return false;
  }
  if( bei.GetTouchSensorComponent().GetIsPressed() ) {
    state.Reset("touched");
    return false;
  }
  // an old search that didn't end in giving up doesn't count
  if( (state.gaveUpAt_s < 0.0f) && (now - state.lastActivity_s > _staleAfter_s) ) {
    state.Reset("old search");
    return false;
  }

  const bool gaveUp = (state.gaveUpAt_s >= 0.0f) || (state.numGiveUps >= _minGiveUps) ||
                      (now - state.firstSearch_s >= _maxSearch_s);
  if( !gaveUp ) {
    return false;
  }
  if( state.gaveUpAt_s < 0.0f ) {
    state.gaveUpAt_s = now;
  }
  const bool asked = state.helpAsked || (now - state.gaveUpAt_s >= _askTimeout_s);
  return _helpAsked ? asked : !asked;
}

} // namespace
} // namespace
