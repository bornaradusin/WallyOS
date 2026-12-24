/**
 * File: wallyNotify.cpp
 *
 * Description: WallyOS. Queue for messages and announcements from wire-pod (see wallyNotify.h).
 **/

#include "engine/aiComponent/behaviorComponent/behaviors/wally/wallyNotify.h"

#include "coretech/common/engine/utils/timer.h"
#include "coretech/common/engine/utils/wallyEvent.h"
#include "util/logging/logging.h"

#include <atomic>
#include <deque>

namespace Anki {
namespace Vector {
namespace WallyNotify {

namespace {
  const size_t kMaxItems   = 20;     // when full, the oldest goes
  const float  kMaxAge_s   = 12.f * 3600.f;
  const size_t kMaxText    = 255;

  std::deque<Item>& Queue() { static std::deque<Item> s; return s; }
  float Now() { return BaseStationTimer::getInstance()->GetCurrentTimeInSeconds(); }

  std::string Clean(const std::string& in)
  {
    std::string s;
    s.reserve(in.size());
    for( unsigned char c : in ) {
      s.push_back( (c < 0x20 || c == 0x7f) ? ' ' : (char)c );
    }
    const auto a = s.find_first_not_of(' ');
    if( a == std::string::npos ) { return ""; }
    s = s.substr(a, s.find_last_not_of(' ') - a + 1);
    if( s.size() > kMaxText ) { s.resize(kMaxText); }
    return s;
  }

  void DropOld()
  {
    auto& q = Queue();
    const float now = Now();
    while( !q.empty() && now - q.front().received_s > kMaxAge_s ) {
      Report(q.front(), "dropped");
      LOG_WARNING("WallyNotify.Dropped", "%s too old", KindName(q.front().kind));
      q.pop_front();
    }
  }
}

const char* KindName(Kind kind)
{
  switch( kind ) {
    case Kind::Message:  return "message";
    case Kind::Announce: return "announce";
    case Kind::Say:      return "say";
  }
  return "?";
}

bool Push(const std::string& param)
{
  const auto bar1 = param.find('|');
  const auto bar2 = (bar1 == std::string::npos) ? std::string::npos : param.find('|', bar1 + 1);
  Item item;
  item.received_s = Now();
  const std::string kind = (bar1 == std::string::npos) ? param : param.substr(0, bar1);
  bool ok = (bar2 != std::string::npos);
  if( kind == "message" )       { item.kind = Kind::Message; }
  else if( kind == "announce" ) { item.kind = Kind::Announce; }
  else if( kind == "say" )      { item.kind = Kind::Say; }
  else                          { ok = false; }
  if( ok ) {
    // flags: comma-separated, unknown ones ignored
    const std::string flags = param.substr(bar1 + 1, bar2 - bar1 - 1);
    size_t p = 0;
    while( p <= flags.size() ) {
      const auto c = flags.find(',', p);
      const std::string f = flags.substr(p, c == std::string::npos ? std::string::npos : c - p);
      if( f == "urgent" ) { item.urgent = true; }
      if( c == std::string::npos ) { break; }
      p = c + 1;
    }
    item.text = Clean(param.substr(bar2 + 1));
    ok = !item.text.empty();
  }
  if( !ok ) {
    Report(item, "dropped");
    LOG_WARNING("WallyNotify.Bad", "ignoring a request (%zu bytes): want <message|announce|say>|<flags>|<text>",
                param.size());
    return false;
  }
  auto& q = Queue();
  if( q.size() >= kMaxItems ) {
    Report(q.front(), "dropped");
    LOG_WARNING("WallyNotify.Dropped", "%s: queue full", KindName(q.front().kind));
    q.pop_front();
  }
  q.push_back(item);
  // never the text itself in the log
  LOG_WARNING("WallyNotify.Queued", "%s%s, %zu bytes, %zu waiting", KindName(item.kind),
              item.urgent ? " (urgent)" : "", item.text.size(), q.size());
  return true;
}

const Item* Front()
{
  DropOld();
  auto& q = Queue();
  return q.empty() ? nullptr : &q.front();
}

void Pop()
{
  auto& q = Queue();
  if( !q.empty() ) { q.pop_front(); }
}

void Report(const Item& item, const char* result)
{
  WallyEvent::Post(std::string("notify=") + KindName(item.kind) + ":" + result);
}

std::string ToScreenText(const std::string& in)
{
  // Latin-1 supplement and Latin Extended-A letters to their plain letter
  static const char* kLatin1 =   // U+00C0 .. U+00FF
    "AAAAAAACEEEEIIIIDNOOOOOxOUUUUYTs"
    "aaaaaaaceeeeiiiidnooooo/ouuuuyty";
  static const char* kExtA =     // U+0100 .. U+017F
    "AaAaAaCcCcCcCcDdDdEeEeEeEeEeGgGgGgGgHhHhIiIiIiIiIiJjJjKkkLlLlLlLlLlNnNnNnnNnOoOoOoOoRrRrRrSsSsSsSsTtTtTtUuUuUuUuUuUuWwYyYZzZzZzs";
  std::string out;
  for( size_t i = 0; i < in.size(); ) {
    const unsigned char c = (unsigned char)in[i];
    unsigned cp = 0; size_t n = 1;
    if( c < 0x80 )                { cp = c; }
    else if( (c & 0xE0) == 0xC0 ) { cp = c & 0x1F; n = 2; }
    else if( (c & 0xF0) == 0xE0 ) { cp = c & 0x0F; n = 3; }
    else if( (c & 0xF8) == 0xF0 ) { cp = c & 0x07; n = 4; }
    else                          { cp = '?'; }
    if( n > 1 ) {
      if( i + n > in.size() ) { out.push_back('?'); break; }
      for( size_t k = 1; k < n; ++k ) { cp = (cp << 6) | ((unsigned char)in[i + k] & 0x3F); }
    }
    i += n;
    if( cp >= 0x20 && cp < 0x7F )        { out.push_back((char)cp); }
    else if( cp >= 0xC0 && cp <= 0xFF )  { out.push_back(kLatin1[cp - 0xC0]); if( cp == 0xDF ) { out.push_back('s'); } }
    else if( cp >= 0x100 && cp <= 0x17F ){ out.push_back(kExtA[cp - 0x100]); }
    else if( cp == 0x2018 || cp == 0x2019 ) { out.push_back('\''); }
    else if( cp == 0x201C || cp == 0x201D ) { out.push_back('"'); }
    else if( cp == 0x2013 || cp == 0x2014 ) { out.push_back('-'); }
    else if( cp == 0x2026 )              { out += "..."; }
    else if( cp == 0xA0 || cp < 0x20 )   { out.push_back(' '); }
    else                                 { out.push_back('?'); }
  }
  return out;
}

namespace {
  std::atomic<bool> g_readPromptOpen{false};
}

void SetReadPromptOpen(bool open) { g_readPromptOpen = open; }
bool ReadPromptOpen() { return g_readPromptOpen; }

} // namespace WallyNotify
} // namespace Vector
} // namespace Anki

