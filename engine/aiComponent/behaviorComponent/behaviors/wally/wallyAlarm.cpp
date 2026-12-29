/**
 * File: wallyAlarm.cpp
 *
 * Description: WallyOS. The backup alarm kept on the robot (see wallyAlarm.h).
 **/

#include "engine/aiComponent/behaviorComponent/behaviors/wally/wallyAlarm.h"

#include "coretech/common/engine/utils/wallyEvent.h"
#include "util/logging/logging.h"

#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <fcntl.h>
#include <unistd.h>

#define LOG_CHANNEL "Behaviors"

#ifndef WALLY_ALARM_DIR
#define WALLY_ALARM_DIR "/data/data/com.anki.victor/persistent/wally/"
#endif
#ifndef WALLY_ALARM_RINGING
#define WALLY_ALARM_RINGING "/tmp/wally_alarm_ringing"
#endif

namespace Anki {
namespace Vector {
namespace WallyAlarm {

namespace {
  const char* kFile     = WALLY_ALARM_DIR "alarm";
  const char* kDoneFile = WALLY_ALARM_DIR "alarm_done";   // time of the last alarm he rang himself
  const char* kRinging  = WALLY_ALARM_RINGING;            // exists while he rings (read by wally-services.sh)

  const long long kGrace_s  = 20;     // wire-pod's time to ring it first
  const long long kMinWindow_s = 40;  // so an alarm with a very short max seconds can still ring after the grace
  const int kMaxMax_s = 7200;

  struct Alarm {
    long long at = 0;                 // unix time, 0 = none
    int volume = 3;
    int max_s = 0;
  };

  Alarm     s_alarm;
  long long s_done = 0;
  bool      s_loaded = false;
  bool      s_ringing = false;
  long long s_ringStart_s = 0;        // monotonic

  long long Monotonic_s()
  {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (long long)ts.tv_sec;
  }

  bool Number(const std::string& s, size_t maxDigits, long long& out)
  {
    if( s.empty() || s.size() > maxDigits || s.find_first_not_of("0123456789") != std::string::npos ) {
      return false;
    }
    out = std::atoll(s.c_str());
    return true;
  }

  bool Parse(const std::string& value, Alarm& out)
  {
    const auto a = value.find(';');
    const auto b = (a == std::string::npos) ? a : value.find(';', a + 1);
    long long at = 0, volume = 0, max_s = 0;
    if( b == std::string::npos ||
        !Number(value.substr(0, a), 11, at) || at <= 0 ||
        !Number(value.substr(a + 1, b - a - 1), 1, volume) || volume < 1 || volume > 5 ||
        !Number(value.substr(b + 1), 4, max_s) || max_s < 1 || max_s > kMaxMax_s ) {
      return false;
    }
    out.at = at;
    out.volume = (int)volume;
    out.max_s = (int)max_s;
    return true;
  }

  std::string ReadLine(const char* path)
  {
    char buf[64] = {0};
    if( FILE* f = fopen(path, "r") ) {
      if( fgets(buf, sizeof(buf), f) == nullptr ) { buf[0] = 0; }
      fclose(f);
    }
    std::string s(buf);
    s.erase(s.find_last_not_of(" \t\r\n") + 1);
    return s;
  }

  // written to a new file first, so a power cut leaves the old or the new value
  void WriteLine(const char* path, const std::string& value)
  {
    const std::string tmp = std::string(path) + ".new";
    FILE* f = fopen(tmp.c_str(), "w");
    if( f == nullptr ) {
      LOG_ERROR("WallyAlarm.WriteLine.Failed", "Can't write %s", path);
      return;
    }
    bool ok = (fputs((value + "\n").c_str(), f) >= 0) && (fflush(f) == 0);
    fsync(fileno(f));
    ok = (fclose(f) == 0) && ok;
    if( !ok || rename(tmp.c_str(), path) != 0 ) {
      LOG_ERROR("WallyAlarm.WriteLine.Failed", "Can't write %s", path);
      remove(tmp.c_str());
    }
  }

  void Save()
  {
    WriteLine(kFile, s_alarm.at == 0 ? "none"
                                     : std::to_string(s_alarm.at) + ";" + std::to_string(s_alarm.volume) + ";" +
                                       std::to_string(s_alarm.max_s));
  }

  void Load()
  {
    if( s_loaded ) { return; }
    s_loaded = true;
    remove(kRinging);                  // left behind if he restarted while ringing
    long long done = 0;
    if( Number(ReadLine(kDoneFile), 11, done) ) { s_done = done; }
    if( !Parse(ReadLine(kFile), s_alarm) ) { s_alarm = Alarm(); }
  }

  bool TooOld(const Alarm& alarm)
  {
    return (long long)time(nullptr) > alarm.at + std::max((long long)alarm.max_s, kMinWindow_s);
  }

  void Marker(bool on)
  {
    if( on ) {
      if( FILE* f = fopen(kRinging, "w") ) { fclose(f); }
    } else {
      remove(kRinging);
    }
  }

  // the alarm he is ringing is over: remember it, so wire-pod sending the same one again doesn't start it again
  void Over(const char* reason)
  {
    LOG_INFO("WallyAlarm.Over", "%s", reason);
    s_done = s_alarm.at;
    WriteLine(kDoneFile, std::to_string(s_done));
    s_ringing = false;
    s_alarm = Alarm();
    Save();
    Marker(false);
  }
}

bool Set(const std::string& value)
{
  Load();
  Alarm alarm;
  if( value != "none" && !Parse(value, alarm) ) {
    return false;
  }
  if( s_ringing ) {
    if( alarm.at == s_alarm.at ) {
      // the one that is ringing, sent again
      s_alarm = alarm;
      Save();
      WallyEvent::ReportNow();
      return true;
    }
    Over("stopped by wire-pod");
  }
  if( alarm.at != 0 && (alarm.at == s_done || TooOld(alarm)) ) {
    LOG_INFO("WallyAlarm.Set.Dropped", "Already rung or too old");
    alarm = Alarm();
  }
  s_alarm = alarm;
  Save();
  WallyEvent::ReportNow();
  return true;
}

bool ShouldRing()
{
  Load();
  if( s_alarm.at == 0 ) {
    return false;
  }
  if( TooOld(s_alarm) ) {
    LOG_INFO("WallyAlarm.TooOld", "Dropped");
    s_alarm = Alarm();
    Save();
    WallyEvent::ReportNow();
    return false;
  }
  return (long long)time(nullptr) >= s_alarm.at + kGrace_s;
}

void SetRinging(bool ringing)
{
  if( ringing == s_ringing ) {
    return;
  }
  s_ringing = ringing;
  if( ringing ) {
    LOG_INFO("WallyAlarm.Ringing", "wire-pod did not ring this alarm");
    s_ringStart_s = Monotonic_s();
  }
  Marker(ringing);
  WallyEvent::ReportNow();
}

bool KeepRinging()
{
  if( s_ringing && (Monotonic_s() - s_ringStart_s >= s_alarm.max_s) ) {
    Finish("max seconds");
  }
  return s_ringing;
}

void Finish(const char* reason)
{
  if( s_ringing ) {
    Over(reason);
    WallyEvent::ReportNow();
  }
}

int Volume()
{
  return s_alarm.volume;
}

} // namespace WallyAlarm
} // namespace Vector
} // namespace Anki
