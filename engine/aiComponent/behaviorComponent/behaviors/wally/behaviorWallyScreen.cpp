/**
 * File: behaviorWallyScreen.cpp
 *
 * Description: WallyOS. App intent intent_wally_brightness ("auto" / "low" / "medium" / "high") for his face
 *              screen. PowerStateManager saves and applies it.
 *              App intent intent_wally_eye_size ("small" = Cozmo-size eyes, "medium", "normal" = Vector-size,
 *              "large"): saved in
 *              persistent/wally/eye_size; vic-anim picks it up within a second and draws every face that size.
 *              App intent intent_wally_setting ("key=value", from wire-pod's robot page): the WallyOS settings
 *              kept in persistent/wally/<key> (remote_log, count, net_name, speech_glow, question_len, button_press,
 *              light_pack, habitat, styles, sleep_times, scanlines, face_overlay, face_overlay_opacity, startle_wait; light_custom is
 *              merged into light_custom.json), alarm (wallyAlarm.h) and deep_sleep (wallySleepMode.h). These
 *              arrive through UserIntentComponent, which also handles mic and listen. "update=now" is an action, not a setting: it starts a WallyOS update
 *              straight away (/anki/bin/wally-update.sh). See docs/wirepod-interface.md.
 **/

#include "engine/aiComponent/behaviorComponent/behaviors/wally/behaviorWallyScreen.h"

#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/behaviorExternalInterface.h"
#include "engine/aiComponent/behaviorComponent/behaviors/wally/wallyAlarm.h"
#include "engine/aiComponent/behaviorComponent/behaviors/wally/wallySleepMode.h"
#include "engine/aiComponent/behaviorComponent/userIntentComponent.h"
#include "engine/aiComponent/behaviorComponent/userIntentData.h"
#include "engine/components/powerStateManager.h"
#include "util/logging/logging.h"
#include "json/json.h"

#include <algorithm>
#include <cctype>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <set>
#include <sys/stat.h>

#define LOG_CHANNEL "Behaviors"

namespace Anki {
namespace Vector {

namespace {
  std::string Lower(std::string s) {
    std::transform(s.begin(), s.end(), s.begin(), [](unsigned char c){ return std::tolower(c); });
    return s;
  }
  const char* kLightPacksDir = "/anki/data/assets/cozmo_resources/config/engine/lights/lightPacks/";
  bool FileExists(const std::string& path) { struct stat st; return stat(path.c_str(), &st) == 0; }
}

BehaviorWallyScreen::BehaviorWallyScreen(const Json::Value& config)
: ICozmoBehavior(config)
{
}

void BehaviorWallyScreen::OnBehaviorActivated()
{
  auto& uic = GetBehaviorComp<UserIntentComponent>();
  auto& psm = GetBEI().GetPowerStateManager();

  // the base class already activated the intent (respondToUserIntents)
  UserIntentPtr brightness = uic.GetUserIntentIfActive(USER_INTENT(wally_brightness));
  if( brightness != nullptr ) {
    const std::string req = Lower(brightness->intent.Get_wally_brightness().level);
    int setting = -1;
    if( req == "low" || req == "1" ) {
      setting = 0;
    } else if( req == "medium" || req == "normal" || req == "2" ) {
      setting = 1;
    } else if( req == "high" || req == "3" ) {
      setting = 2;
    } else if( req == "auto" ) {
      setting = 3;
    }
    if( setting < 0 ) {
      LOG_WARNING("BehaviorWallyScreen.BadBrightness", "ignoring '%s' (auto, low, medium or high)", req.c_str());
    } else {
      psm.SetWallyBrightness(setting);
    }
    return;
  }

  UserIntentPtr setting = uic.GetUserIntentIfActive(USER_INTENT(wally_setting));
  if( setting != nullptr ) {
    ApplySetting(setting->intent.Get_wally_setting().level);
    return;
  }

  UserIntentPtr eyes = uic.GetUserIntentIfActive(USER_INTENT(wally_eye_size));
  if( eyes != nullptr ) {
    const std::string req = Lower(eyes->intent.Get_wally_eye_size().level);
    const char* kEyeSizeFile = "/data/data/com.anki.victor/persistent/wally/eye_size";
    std::string size = req;
    if( size == "cozmo" ) { size = "small"; }
    if( size == "vector" || size == "default" ) { size = "normal"; }
    if( size == "big" ) { size = "large"; }
    if( size == "small" || size == "medium" || size == "large" ) {
      if( FILE* f = fopen(kEyeSizeFile, "w") ) { fputs((size + "\n").c_str(), f); fclose(f); }
      LOG_WARNING("BehaviorWallyScreen.EyeSize", "%s eyes", size.c_str());
    } else if( size == "normal" ) {
      remove(kEyeSizeFile);
      LOG_WARNING("BehaviorWallyScreen.EyeSize", "normal (Vector-size) eyes");
    } else {
      LOG_WARNING("BehaviorWallyScreen.BadEyeSize", "ignoring '%s' (small, medium, normal or large)", req.c_str());
    }
  }
}

void BehaviorWallyScreen::ApplyLightCustom(const std::string& value)
{
  // light_custom: a JSON object of states, each {"color":"RRGGBB","pattern":"pNNN"[,"color2":"RRGGBB"]}, merged
  // into persistent/wally/light_custom.json; "reset" clears it. Anything invalid: the whole request is ignored.
  const char* kFile = "/data/data/com.anki.victor/persistent/wally/light_custom.json";
  static const std::set<std::string> kStates = { "off", "streaming", "workingOnIt", "charging", "badCharger", "muted",
                                                 "offline", "petting", "sleeping", "danceToTheBeat", "meetVictor" };
  if( Lower(value) == "reset" ) {
    remove(kFile);
    LOG_WARNING("BehaviorWallyScreen.Setting", "light_custom reset");
    return;
  }
  Json::Value in;
  Json::Reader reader;
  if( !reader.parse(value, in) || !in.isObject() || in.empty() ) {
    LOG_WARNING("BehaviorWallyScreen.BadSetting", "light_custom: not a JSON object");
    return;
  }
  auto isColor = [](const Json::Value& v) {
    if( !v.isString() ) { return false; }
    std::string c = v.asString();
    if( !c.empty() && c[0] == '#' ) { c = c.substr(1); }
    return c.size() == 6 && c.find_first_not_of("0123456789abcdefABCDEF") == std::string::npos;
  };
  auto bare = [](const Json::Value& v) {
    std::string c = v.asString();
    if( !c.empty() && c[0] == '#' ) { c = c.substr(1); }
    return Lower(c);
  };
  Json::Value stored;
  {
    std::ifstream f(kFile);
    if( !f || !reader.parse(f, stored) || !stored.isObject() ) { stored = Json::Value(Json::objectValue); }
  }
  for( const auto& state : in.getMemberNames() ) {
    const Json::Value& v = in[state];
    const bool patternOk = v.isObject() && v["pattern"].isString() && v["pattern"].asString().size() == 4 &&
                           v["pattern"].asString()[0] == 'p' &&
                           v["pattern"].asString().find_first_not_of("0123456789", 1) == std::string::npos &&
                           FileExists(std::string(kLightPacksDir) + "patterns/" + v["pattern"].asString() + ".json");
    bool keysOk = v.isObject();
    if( keysOk ) {
      for( const auto& k : v.getMemberNames() ) { keysOk = keysOk && (k == "color" || k == "pattern" || k == "color2"); }
    }
    if( kStates.count(state) == 0 || !keysOk || !patternOk || !isColor(v["color"]) ||
        (v.isMember("color2") && !isColor(v["color2"])) ) {
      LOG_WARNING("BehaviorWallyScreen.BadSetting", "light_custom: bad state '%s'", state.c_str());
      return;
    }
    Json::Value s(Json::objectValue);
    s["color"] = bare(v["color"]);
    s["pattern"] = v["pattern"].asString();
    if( v.isMember("color2") ) { s["color2"] = bare(v["color2"]); }
    stored[state] = s;
  }
  Json::FastWriter writer;
  const std::string out = writer.write(stored);
  const std::string tmp = std::string(kFile) + ".tmp";
  if( FILE* f = fopen(tmp.c_str(), "w") ) {
    fputs(out.c_str(), f);
    fclose(f);
    rename(tmp.c_str(), kFile);
    LOG_WARNING("BehaviorWallyScreen.Setting", "light_custom: %zu states set (%zu in all)", in.size(), stored.size());
  }
}

void BehaviorWallyScreen::ApplySetting(const std::string& keyValue)
{
  const auto eq = keyValue.find('=');
  const std::string key = Lower(keyValue.substr(0, eq));
  std::string value = (eq == std::string::npos) ? "" : keyValue.substr(eq + 1);
  value.erase(0, value.find_first_not_of(" \t"));
  value.erase(value.find_last_not_of(" \t\r\n") + 1);
  const auto allOf = [&value](const char* allowed) {
    return !value.empty() && value.size() <= 64 && value.find_first_not_of(allowed) == std::string::npos;
  };
  bool ok = false;
  if( key == "count" || key == "speech_glow" || key == "habitat" ) {
    value = Lower(value);
    ok = (value == "on" || value == "off");
  } else if( key == "alarm" ) {
    // the backup alarm: "none" or "<unix time>;<volume 1-5>;<max seconds>"
    WallyAlarm::Set(Lower(value));
    return;
  } else if( key == "deep_sleep" ) {
    // off, sleep (he sleeps as always, but nothing around him wakes him) or on (asleep until switched off)
    WallySleepMode::Set(Lower(value));
    return;
  } else if( key == "remote_log" ) {
    // "off", or host:port (a name or an address, and a port)
    value = Lower(value);
    const auto colon = value.rfind(':');
    ok = (value == "off") ||
         (allOf("abcdefghijklmnopqrstuvwxyz0123456789.-:") && colon != std::string::npos && colon > 0 &&
          colon + 1 < value.size() && value.find_first_not_of("0123456789", colon + 1) == std::string::npos &&
          std::atoi(value.c_str() + colon + 1) > 0 && std::atoi(value.c_str() + colon + 1) < 65536);
  } else if( key == "net_name" ) {
    // the extra .local name: letters, digits and dashes
    ok = allOf("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-") && value.size() <= 32 &&
         value.front() != '-' && value.back() != '-';
  } else if( key == "question_len" ) {
    const int s = std::atoi(value.c_str());
    ok = allOf("0123456789") && s >= 3 && s <= 15;
  } else if( key == "button_press" ) {
    // what a single press on his back does (double press and long hold stay stock)
    value = Lower(value);
    ok = (value == "listen" || value == "home_assistant" || value == "mute" || value == "time_weather");
  } else if( key == "light_pack" ) {
    // back lights: one of the packs shipped in lightPacks/, or custom; vic-anim switches within ~2 s
    value = Lower(value);
    ok = (value == "wallyos" || value == "custom") ||
         (allOf("abcdefghijklmnopqrstuvwxyz0123456789") &&
          FileExists(std::string(kLightPacksDir) + value + "/pack.json"));
  } else if( key == "light_custom" ) {
    ApplyLightCustom(value);
    return;
  } else if( key == "update" ) {
    // "Update" on wire-pod's robot page: look for a WallyOS update, install it at once (no random wait) and
    // restart to finish. The script reports what happens through the settings report.
    if( Lower(value) == "now" ) {
      const int res = system("/bin/sh /anki/bin/wally-update.sh > /dev/null 2>&1 &");
      LOG_WARNING("BehaviorWallyScreen.UpdateNow", "update requested (%d)", res);
    } else {
      LOG_WARNING("BehaviorWallyScreen.BadSetting", "ignoring '%s'", keyValue.c_str());
    }
    return;
  } else if( key == "scanlines" || key == "face_overlay" ) {
    // scan lines on his eyes (off / faint / light / normal) and the picture shown inside his eyes (none, one of
    // the shipped overlays, or custom = /data/data/customFaceOverlay.jpg); vic-anim picks them up within a second.
    // normal / none = no file = his usual look.
    value = Lower(value);
    if( (key == "scanlines" && value == "normal") || (key == "face_overlay" && value == "none") ) {
      remove(("/data/data/com.anki.victor/persistent/wally/" + key).c_str());
      LOG_WARNING("BehaviorWallyScreen.Setting", "%s = %s", key.c_str(), value.c_str());
      return;
    }
    static const std::set<std::string> kScan = { "off", "faint", "light" };
    static const std::set<std::string> kOverlay = { "lesbian", "gay", "bi", "trans", "pan", "frog", "all", "galaxy",
                                                    "custom" };
    ok = (key == "scanlines") ? (kScan.count(value) > 0) : (kOverlay.count(value) > 0);
  } else if( key == "startle_wait" ) {
    // seconds he waits after an ordinary sudden sound before startling, in case it is the wake word: 0 to 3 in
    // tenths ("1.2"); read by ReactToSound within 5 s
    const float w = static_cast<float>(std::atof(value.c_str()));
    ok = allOf("0123456789.") && value.size() <= 4 && std::count(value.begin(), value.end(), '.') <= 1 &&
         value.front() != '.' && w >= 0.0f && w <= 3.0f;
  } else if( key == "face_overlay_opacity" ) {
    // percent, 10-100
    const int o = std::atoi(value.c_str());
    ok = allOf("0123456789") && value.size() <= 3 && o >= 10 && o <= 100;
  } else if( key == "styles" ) {
    // style switches: the groups that are on, any of the three (only viccyware can be off, there is no switch
    // for it); read by vic-engine and vic-anim within a second (coretech/common/engine/utils/wallyStyles.h)
    value = Lower(value);
    bool on[3] = {false, false, false};
    const char* names[3] = {"wireos", "viccyware", "wallyos"};
    ok = allOf("abcdefghijklmnopqrstuvwxyz,");
    size_t start = 0;
    while( ok && start <= value.size() ) {
      size_t end = value.find(',', start);
      if( end == std::string::npos ) { end = value.size(); }
      const std::string w = value.substr(start, end - start);
      bool known = false;
      for( int i = 0; i < 3; ++i ) {
        if( w == names[i] ) { on[i] = true; known = true; }
      }
      ok = known;
      start = end + 1;
    }
    if( ok ) {
      on[0] = on[2] = true;  // WireOS (Vector's own) and Wally's own are always on
      value.clear();
      for( int i = 0; i < 3; ++i ) {
        if( on[i] ) { value += (value.empty() ? "" : ",") + std::string(names[i]); }
      }
    }
  } else if( key == "sleep_times" ) {
    // bedtime and wake-up time, "HH:MM-HH:MM" in his own time zone, or "off" (SleepTracker reads it)
    value = Lower(value);
    if( value == "off" ) {
      remove("/data/data/com.anki.victor/persistent/wally/sleep_times");
      LOG_WARNING("BehaviorWallyScreen.Setting", "sleep_times = off");
      return;
    }
    int bh = -1, bm = -1, wh = -1, wm = -1;
    char extra = 0;
    ok = value.size() == 11 && allOf("0123456789:-") &&
         sscanf(value.c_str(), "%2d:%2d-%2d:%2d%c", &bh, &bm, &wh, &wm, &extra) == 4 &&
         bh >= 0 && bh <= 23 && bm >= 0 && bm <= 59 && wh >= 0 && wh <= 23 && wm >= 0 && wm <= 59 &&
         (bh * 60 + bm) != (wh * 60 + wm);
  }
  if( !ok ) {
    LOG_WARNING("BehaviorWallyScreen.BadSetting", "ignoring '%s'", keyValue.c_str());
    return;
  }
  const std::string path = "/data/data/com.anki.victor/persistent/wally/" + key;
  if( FILE* f = fopen(path.c_str(), "w") ) {
    fputs((value + "\n").c_str(), f);
    fclose(f);
    LOG_WARNING("BehaviorWallyScreen.Setting", "%s = %s", key.c_str(), value.c_str());
  } else {
    LOG_WARNING("BehaviorWallyScreen.SettingFailed", "could not write %s", path.c_str());
  }
}

} // namespace Vector
} // namespace Anki
