/**
 * File: conditionDateRange.cpp
 *
 * Description: WallyOS. True when today's local date is inside a yearly range, for example from "12-01" to
 *              "01-06" (month-day, both days included; a range may run over New Year). False while the robot
 *              doesn't know the date.
 *
 **/

#include "engine/aiComponent/beiConditions/conditions/conditionDateRange.h"

#include "osState/wallTime.h"
#include "util/logging/logging.h"

#include <cstdio>
#include <ctime>

namespace Anki {
namespace Vector {

namespace {
  const char* const kFromKey = "from";
  const char* const kToKey = "to";

  int ParseMonthDay(const std::string& s)
  {
    int m = 0, d = 0;
    if( (sscanf(s.c_str(), "%d-%d", &m, &d) != 2) || (m < 1) || (m > 12) || (d < 1) || (d > 31) ) {
      return -1;
    }
    return m * 100 + d;
  }
}

ConditionDateRange::ConditionDateRange(const Json::Value& config)
  : IBEICondition(config)
{
  _from = ParseMonthDay( config.get( kFromKey, "" ).asString() );
  _to = ParseMonthDay( config.get( kToKey, "" ).asString() );
  if( (_from < 0) || (_to < 0) ) {
    PRINT_NAMED_WARNING("ConditionDateRange.BadConfig", "from/to must be \"MM-DD\"");
    _from = _to = -1;
  }
}

bool ConditionDateRange::AreConditionsMetInternal(BehaviorExternalInterface& bei) const
{
  if( _from < 0 ) {
    return false;
  }
  struct tm local;
  if( !WallTime::getInstance()->GetLocalTime(local) ) {
    return false;
  }
  const int today = (local.tm_mon + 1) * 100 + local.tm_mday;
  if( _from <= _to ) {
    return (today >= _from) && (today <= _to);
  }
  return (today >= _from) || (today <= _to);   // runs over New Year
}

} // namespace
} // namespace
