/**
 * File: conditionRoomLit.cpp
 *
 * Description: WallyOS. See the header.
 *
 **/

#include "engine/aiComponent/beiConditions/conditions/conditionRoomLit.h"

#include "json/json.h"

#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/behaviorExternalInterface.h"
#include "engine/components/visionComponent.h"

namespace Anki {
namespace Vector {

ConditionRoomLit::ConditionRoomLit(const Json::Value& config)
  : IBEICondition(config)
{
}

void ConditionRoomLit::GetRequiredVisionModes(std::set<VisionModeRequest>& requests) const
{
  requests.insert({ VisionMode::Illumination, EVisionUpdateFrequency::Low });
}

bool ConditionRoomLit::AreConditionsMetInternal(BehaviorExternalInterface& bei) const
{
  if( !bei.HasVisionComponent() ) {
    return true;
  }
  return bei.GetVisionComponent().GetLastIlluminationState() != IlluminationState::Darkened;
}

} // namespace
} // namespace
