/**
 * File: wallyStyles.h
 *
 * Description: WallyOS style switch: Viccyware; WireOS (with Vector's own) and Wally's own are always on. Each
 *              shipped clip and sound belongs to the group it came from (config/engine/wally_styles.json, written at build time by
 *              wallyos/tools/style_map.py; nothing is shipped twice). persistent/wally/styles lists the groups
 *              that are on, e.g. "wireos,wallyos" (no file = all on, today's behaviour; wireos and wallyos are always on).
 *              A clip or sound of a group that is off isn't picked where there is a choice: an animation group
 *              (vic-engine) or the choices of one sound moment in a clip (vic-anim). The setting file is checked at
 *              most once a second, so a change applies without a restart. Header only: used by vic-engine and
 *              vic-anim. See docs/wirepod-interface.md.
 **/

#ifndef __Coretech_Common_Engine_Utils_WallyStyles_H__
#define __Coretech_Common_Engine_Utils_WallyStyles_H__

#include "json/json.h"

#include <cstdint>
#include <cstdio>
#include <ctime>
#include <fstream>
#include <mutex>
#include <string>
#include <sys/stat.h>
#include <unordered_map>

namespace Anki {
namespace WallyStyles {

enum : uint8_t { kWireOS = 1, kViccyware = 2, kWallyOS = 4, kAll = 7 };

constexpr const char* kSettingFile = "/data/data/com.anki.victor/persistent/wally/styles";
constexpr const char* kMapFile     = "/anki/data/assets/cozmo_resources/config/engine/wally_styles.json";

// "wireos,viccyware,wallyos" -> bits; anything unknown is ignored; WireOS and WallyOS are always on (no switch); nothing valid = all on
inline uint8_t Parse(const std::string& text)
{
  uint8_t on = kWireOS | kWallyOS;
  bool any = false;
  size_t start = 0;
  while( start <= text.size() ) {
    size_t end = text.find(',', start);
    if( end == std::string::npos ) { end = text.size(); }
    std::string w = text.substr(start, end - start);
    std::string t;
    for( char c : w ) {
      if( c != ' ' && c != '\t' && c != '\r' && c != '\n' ) { t += (char)((c >= 'A' && c <= 'Z') ? c - 'A' + 'a' : c); }
    }
    if( t == "wireos" ) { on |= kWireOS; any = true; }
    else if( t == "viccyware" ) { on |= kViccyware; any = true; }
    else if( t == "wallyos" ) { on |= kWallyOS; any = true; }
    start = end + 1;
  }
  return any ? on : kAll;  // an empty or broken file = all on
}

struct State {
  std::mutex mu;
  uint8_t on = kAll;
  bool mapLoaded = false;
  std::unordered_map<std::string, uint8_t> clips;   // clip name -> group (unlisted: always allowed)
  std::unordered_map<uint32_t, uint8_t> sounds;     // event id -> group (unlisted: WireOS)
  struct timespec mtime = {-1, 0};
  off_t size = -1;
  double nextCheck_s = 0.0;
};

inline State& Get()
{
  static State s;
  return s;
}

inline void LoadMap(State& s)
{
  s.mapLoaded = true;
  std::ifstream f(kMapFile);
  Json::Value root;
  Json::Reader reader;
  if( !f || !reader.parse(f, root) || !root.isObject() ) { return; }
  const std::pair<const char*, uint8_t> groups[] = { {"wireos", kWireOS}, {"viccyware", kViccyware}, {"wallyos", kWallyOS} };
  for( const auto& g : groups ) {
    for( const auto& n : root["clips"][g.first] ) {
      if( n.isString() ) { s.clips[n.asString()] = g.second; }
    }
    for( const auto& n : root["sounds"][g.first] ) {
      if( n.isUInt() ) { s.sounds[n.asUInt()] = g.second; }
    }
  }
}

// caller holds s.mu
inline void Refresh(State& s)
{
  struct timespec now;
  clock_gettime(CLOCK_MONOTONIC, &now);
  const double t = now.tv_sec + now.tv_nsec * 1e-9;
  if( t < s.nextCheck_s ) { return; }
  s.nextCheck_s = t + 1.0;
  struct stat st;
  const bool exists = (stat(kSettingFile, &st) == 0);
  const struct timespec m = exists ? st.st_mtim : timespec{0, 0};
  const off_t size = exists ? st.st_size : 0;
  if( m.tv_sec == s.mtime.tv_sec && m.tv_nsec == s.mtime.tv_nsec && size == s.size ) { return; }
  s.mtime = m;
  s.size = size;
  uint8_t on = kAll;
  if( exists ) {
    char buf[96] = {0};
    if( FILE* f = fopen(kSettingFile, "r") ) {
      const size_t got = fread(buf, 1, sizeof(buf) - 1, f);
      buf[got] = 0;
      fclose(f);
      on = Parse(buf);
    }
  }
  s.on = on;
  if( on != kAll && !s.mapLoaded ) { LoadMap(s); }
}

// all three groups on (today's behaviour): nothing to filter
inline bool AllOn()
{
  State& s = Get();
  std::lock_guard<std::mutex> lock(s.mu);
  Refresh(s);
  return s.on == kAll;
}

// false if the clip belongs to a group that is off; names that aren't clips (sub-groups) are always allowed
inline bool ClipAllowed(const std::string& name)
{
  State& s = Get();
  std::lock_guard<std::mutex> lock(s.mu);
  Refresh(s);
  if( s.on == kAll ) { return true; }
  const auto it = s.clips.find(name);
  return it == s.clips.end() || (it->second & s.on) != 0;
}

// false if the sound event belongs to a group that is off (an event that isn't listed is WireOS's)
inline bool SoundAllowed(uint32_t eventId)
{
  State& s = Get();
  std::lock_guard<std::mutex> lock(s.mu);
  Refresh(s);
  if( s.on == kAll ) { return true; }
  const auto it = s.sounds.find(eventId);
  return ((it == s.sounds.end() ? kWireOS : it->second) & s.on) != 0;
}

} // namespace WallyStyles
} // namespace Anki

#endif
