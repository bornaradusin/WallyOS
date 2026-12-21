/**
 * File: behaviorWallySpeechVolume.cpp
 *
 * Description: WallyOS. Change the volume of his speech only (1-10), then say something at the new volume;
 *              or set it straight from the app intent intent_wally_speech_volume.
 **/

#include "engine/aiComponent/behaviorComponent/behaviors/wally/behaviorWallySpeechVolume.h"

#include "engine/actions/sayTextAction.h"
#include "engine/aiComponent/behaviorComponent/userIntentComponent.h"
#include "engine/aiComponent/behaviorComponent/userIntentData.h"
#include "coretech/common/engine/jsonTools.h"
#include "util/fileUtils/fileUtils.h"
#include "util/logging/logging.h"
#include "util/math/math.h"

#include <cstdlib>

#define LOG_CHANNEL "Behaviors"

namespace Anki {
namespace Vector {

namespace {
  const char* kStepKey      = "step";
  const char* kTextKey      = "text";
  const char* kLimitTextKey = "limitText";
  const char* kSetLevelKey  = "setLevelFromIntent";

  // shared with the anim process (textToSpeechComponent.cpp)
  const char* kSpeechVolumeDir     = "/data/data/com.anki.victor/persistent/wally";
  const char* kSpeechLevelPath     = "/data/data/com.anki.victor/persistent/wally/speech_level";
  const char* kOldSpeechVolumePath = "/data/data/com.anki.victor/persistent/wally/speech_volume"; // 1-5, test builds
  constexpr int kMinLevel = 1;
  constexpr int kMaxLevel = 10;
  constexpr int kDefaultLevel = 8;   // a bit louder than his other sounds

  int ReadLevel()
  {
    std::string saved = Util::FileUtils::ReadFile(kSpeechLevelPath);
    if( !saved.empty() ) {
      return Util::Clamp( std::atoi(saved.c_str()), kMinLevel, kMaxLevel );
    }
    saved = Util::FileUtils::ReadFile(kOldSpeechVolumePath);
    if( !saved.empty() ) {
      return Util::Clamp( std::atoi(saved.c_str()) * 2, kMinLevel, kMaxLevel );
    }
    return kDefaultLevel;
  }

  void SaveLevel(int level)
  {
    Util::FileUtils::CreateDirectory(kSpeechVolumeDir, false, true);
    if( !Util::FileUtils::WriteFile(kSpeechLevelPath, std::to_string(level)) ) {
      LOG_ERROR("BehaviorWallySpeechVolume.WriteFailed", "could not save speech volume to %s", kSpeechLevelPath);
    }
  }
}

BehaviorWallySpeechVolume::BehaviorWallySpeechVolume(const Json::Value& config)
: ICozmoBehavior(config)
{
  const std::string debugName = "BehaviorWallySpeechVolume.Constructor";
  _iConfig.setLevelFromIntent = config.get(kSetLevelKey, false).asBool();
  _iConfig.step      = config.get(kStepKey, 0).asInt();
  _iConfig.text      = config.get(kTextKey, "").asString();
  _iConfig.limitText = config.get(kLimitTextKey, "").asString();
}

void BehaviorWallySpeechVolume::GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const
{
  const char* list[] = { kStepKey, kTextKey, kLimitTextKey, kSetLevelKey };
  expectedKeys.insert(std::begin(list), std::end(list));
}

void BehaviorWallySpeechVolume::OnBehaviorActivated()
{
  const int level = ReadLevel();

  if( _iConfig.setLevelFromIntent ) {
    // app intent intent_wally_speech_volume, param "1".."10" (e.g. from wire-pod's web page): set it, say nothing
    // the base class already activated the intent (respondToUserIntents)
    UserIntentPtr intentData = GetBehaviorComp<UserIntentComponent>().GetUserIntentIfActive(USER_INTENT(wally_speech_volume));
    int newLevel = level;
    if( intentData != nullptr ) {
      const std::string& req = intentData->intent.Get_wally_speech_volume().volume_level;
      const int asked = std::atoi(req.c_str());
      const bool digits = !req.empty() && req.find_first_not_of("0123456789") == std::string::npos;
      if( digits && asked >= 0 && asked <= kMaxLevel ) {   // 0 = muted (wire-pod Mute)
        newLevel = asked;
        SaveLevel(newLevel);
      } else {
        LOG_WARNING("BehaviorWallySpeechVolume.BadLevel", "ignoring speech volume '%s' (0-10)", req.c_str());
      }
    }
    LOG_INFO("BehaviorWallySpeechVolume.Level", "speech volume %d -> %d (set)", level, newLevel);
    return;
  }

  const int newLevel = Util::Clamp( level + _iConfig.step, kMinLevel, kMaxLevel );
  if( newLevel != level ) {
    SaveLevel(newLevel);
  }
  LOG_INFO("BehaviorWallySpeechVolume.Level", "speech volume %d -> %d", level, newLevel);

  DelegateIfInControl(new SayTextAction( newLevel != level ? _iConfig.text : _iConfig.limitText ));
}

} // namespace Vector
} // namespace Anki
