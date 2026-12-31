/**
 * File: wallyFriends.cpp
 *
 * Description: WallyOS 1.4.9. Queue for news about robot friends (see wallyFriends.h).
 **/

#include "engine/aiComponent/behaviorComponent/behaviors/wally/wallyFriends.h"

#include "coretech/common/engine/utils/timer.h"
#include "util/logging/logging.h"

#include <cstdio>
#include <deque>

namespace Anki {
namespace Vector {
namespace WallyFriends {

namespace {
  const char*  kSettingFile = "/data/data/com.anki.victor/persistent/wally/friends";
  const size_t kMaxItems    = 12;     // when full, the oldest goes
  const size_t kMaxName     = 32;
  const size_t kMaxDetail   = 200;
  const float  kCheckEvery_s = 5.f;   // the setting file is read at most this often

  std::deque<Item>& Queue() { static std::deque<Item> s; return s; }
  float Now() { return BaseStationTimer::getInstance()->GetCurrentTimeInSeconds(); }

  // how long news of each kind stays worth telling; 0 = unknown kind
  float MaxAge(const std::string& kind)
  {
    if( kind == "message" ) { return 3.f * 3600.f; }
    if( kind == "home" )    { return 30.f * 60.f; }
    if( kind == "miss" )    { return 30.f * 60.f; }
    if( kind == "awake" || kind == "bedtime" ) { return 10.f * 60.f; }
    if( kind == "pet" )     { return 3.f * 60.f; }
    return 0.f;
  }

  std::string Clean(const std::string& in, size_t max)
  {
    std::string s;
    s.reserve(in.size());
    for( unsigned char c : in ) {
      s.push_back( (c < 0x20 || c == 0x7f || c == '{' || c == '}') ? ' ' : (char)c );
    }
    const auto a = s.find_first_not_of(' ');
    if( a == std::string::npos ) { return ""; }
    s = s.substr(a, s.find_last_not_of(' ') - a + 1);
    if( s.size() > max ) {
      // cut at a character boundary (never inside a UTF-8 sequence)
      size_t cut = max;
      while( cut > 0 && ((unsigned char)s[cut] & 0xC0) == 0x80 ) { --cut; }
      s.resize(cut);
    }
    return s;
  }

  bool Fresh(const Item& item, float now) { return now - item.received_s <= MaxAge(item.kind); }

  void DropOld()
  {
    auto& q = Queue();
    const float now = Now();
    for( auto it = q.begin(); it != q.end(); ) {
      if( Fresh(*it, now) ) {
        ++it;
      } else {
        LOG_WARNING("WallyFriends.Dropped", "%s news too old", it->kind.c_str());
        it = q.erase(it);
      }
    }
  }
}

bool Enabled(bool fresh)
{
  static float checked_s = -1000.f;
  static bool on = false;
  const float now = Now();
  if( fresh || now - checked_s >= kCheckEvery_s || now < checked_s ) {
    checked_s = now;
    on = false;
    if( FILE* f = fopen(kSettingFile, "r") ) {
      char buf[8] = {0};
      on = (fgets(buf, sizeof(buf), f) != nullptr) && buf[0] == 'o' && buf[1] == 'n';
      fclose(f);
    }
  }
  return on;
}

bool Push(const std::string& param)
{
  const auto bar1 = param.find('|');
  const auto bar2 = (bar1 == std::string::npos) ? std::string::npos : param.find('|', bar1 + 1);
  if( bar2 == std::string::npos ) {
    LOG_WARNING("WallyFriends.Bad", "not kind|friend|detail");
    return false;
  }
  Item item;
  item.kind       = param.substr(0, bar1);
  item.friendName = Clean(param.substr(bar1 + 1, bar2 - bar1 - 1), kMaxName);
  item.detail     = Clean(param.substr(bar2 + 1), kMaxDetail);
  item.received_s = Now();
  const bool needsDetail = (item.kind == "home" || item.kind == "message");
  if( MaxAge(item.kind) <= 0.f || item.friendName.empty() || (needsDetail && item.detail.empty()) ) {
    LOG_WARNING("WallyFriends.Bad", "ignoring '%s' news", item.kind.c_str());
    return false;
  }
  if( !Enabled(true) ) {   // news is rare: read the setting now, it may have just been turned on
    LOG_WARNING("WallyFriends.Off", "robot friends is off, ignoring %s news", item.kind.c_str());
    return false;
  }
  DropOld();
  auto& q = Queue();
  // the same news twice (wire-pod retried): keep one
  for( const auto& old : q ) {
    if( old.kind == item.kind && old.friendName == item.friendName && old.detail == item.detail ) {
      return true;
    }
  }
  while( q.size() >= kMaxItems ) {
    q.pop_front();
  }
  q.push_back(item);
  PRINT_NAMED_WARNING("WallyFriends.News", "%s from a friend", item.kind.c_str());
  return true;
}

bool Has(const std::string& kind)
{
  const float now = Now();
  for( const auto& item : Queue() ) {
    if( item.kind == kind && Fresh(item, now) ) {
      return true;
    }
  }
  return false;
}

bool Take(const std::string& kind, Item& out)
{
  DropOld();
  auto& q = Queue();
  for( auto it = q.begin(); it != q.end(); ++it ) {
    if( it->kind == kind ) {
      out = *it;
      q.erase(it);
      return true;
    }
  }
  return false;
}

} // namespace WallyFriends
} // namespace Vector
} // namespace Anki
