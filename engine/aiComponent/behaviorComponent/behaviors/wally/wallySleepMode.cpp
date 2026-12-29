/**
 * File: wallySleepMode.cpp
 *
 * Description: WallyOS. The setting "deep_sleep" (see wallySleepMode.h).
 **/

#include "engine/aiComponent/behaviorComponent/behaviors/wally/wallySleepMode.h"

#include "coretech/common/engine/utils/wallyEvent.h"
#include "util/logging/logging.h"

#include <cstdio>
#include <unistd.h>

#define LOG_CHANNEL "Behaviors"

#ifndef WALLY_SLEEP_MODE_FILE
#define WALLY_SLEEP_MODE_FILE "/data/data/com.anki.victor/persistent/wally/deep_sleep"
#endif

namespace Anki {
namespace Vector {
namespace WallySleepMode {

namespace {
  const float kEnough_s = 2.f * 60.f * 60.f;

  bool s_loaded = false;
  bool s_switchedOn = false;
  Mode s_mode = Mode::Off;

  bool Parse(const std::string& value, Mode& mode)
  {
    if( value == "off" )        { mode = Mode::Off; }
    else if( value == "sleep" ) { mode = Mode::Sleep; }
    else if( value == "on" )    { mode = Mode::On; }
    else                        { return false; }
    return true;
  }
}

Mode Get()
{
  if( !s_loaded ) {
    s_loaded = true;
    char buf[16] = {0};
    if( FILE* f = fopen(WALLY_SLEEP_MODE_FILE, "r") ) {
      if( fscanf(f, "%15s", buf) != 1 ) { buf[0] = 0; }
      fclose(f);
    }
    if( !Parse(buf, s_mode) ) { s_mode = Mode::Off; }
  }
  return s_mode;
}

bool Set(const std::string& value)
{
  const Mode before = Get();
  if( !Parse(value, s_mode) ) {
    return false;
  }
  s_switchedOn = (s_mode == Mode::On) && (s_switchedOn || before != Mode::On);
  LOG_INFO("WallySleepMode.Set", "%s", value.c_str());
  if( FILE* f = fopen(WALLY_SLEEP_MODE_FILE, "w") ) {
    fputs((value + "\n").c_str(), f);
    fflush(f);
    fsync(fileno(f));
    fclose(f);
  } else {
    LOG_ERROR("WallySleepMode.Set.Failed", "Can't write %s", WALLY_SLEEP_MODE_FILE);
  }
  WallyEvent::ReportNow();
  return true;
}

bool TakeSwitchedOn()
{
  const bool switchedOn = s_switchedOn;
  s_switchedOn = false;
  return switchedOn;
}

bool SleptEnough(float asleep_s, bool isNight)
{
  return (Get() == Mode::Sleep) && !isNight && (asleep_s >= kEnough_s);
}

} // namespace WallySleepMode
} // namespace Vector
} // namespace Anki
