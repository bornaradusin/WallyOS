/**
 * File: conditionNoFaceWhileAwake.cpp
 *
 * Description: WallyOS. True when the robot has been awake for at least minTime_s and has not seen a face
 *              during that time.
 *
 **/

#include "engine/aiComponent/beiConditions/conditions/conditionNoFaceWhileAwake.h"

#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/behaviorExternalInterface.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/beiRobotInfo.h"
#include "engine/aiComponent/behaviorComponent/sleepTracker.h"
#include "engine/faceWorld.h"

namespace Anki {
namespace Vector {

namespace {
  const char* const kMinTimeKey = "minTime_s";
}

ConditionNoFaceWhileAwake::ConditionNoFaceWhileAwake(const Json::Value& config)
  : IBEICondition(config)
{
  _minTime_s = config.get( kMinTimeKey, 2700.0f ).asFloat();
}

bool ConditionNoFaceWhileAwake::AreConditionsMetInternal(BehaviorExternalInterface& bei) const
{
  const auto& sleepTracker = bei.GetSleepTracker();
  if( sleepTracker.IsAsleep() || (sleepTracker.GetTimeAwake_s() < _minTime_s) ) {
    return false;
  }

  // any face seen in the last minTime_s?
  const RobotTimeStamp_t latestImageTimestamp = bei.GetRobotInfo().GetLastImageTimeStamp();
  const auto window_ms = static_cast<u32>( 1000.0f * _minTime_s );
  const RobotTimeStamp_t since = (latestImageTimestamp > window_ms) ? (latestImageTimestamp - window_ms) : 0;
  const bool sawFace = !bei.GetFaceWorld().GetFaceIDs( since ).empty();
  return !sawFace;
}

} // namespace
} // namespace
