/**
 * File: behaviorWallySpeechVolume.cpp
 *
 * Description: WallyOS. Change the volume of his speech only, then say something at the new volume.
 **/

#include "engine/aiComponent/behaviorComponent/behaviors/wally/behaviorWallySpeechVolume.h"

#include "engine/actions/sayTextAction.h"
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

  // shared with the anim process (textToSpeechComponent.cpp)
  const char* kSpeechVolumeDir  = "/data/data/com.anki.victor/persistent/wally";
  const char* kSpeechVolumePath = "/data/data/com.anki.victor/persistent/wally/speech_volume";
  constexpr int kMinLevel = 1;
  constexpr int kMaxLevel = 5;
  constexpr int kDefaultLevel = 4;   // a bit louder than his other sounds
}

BehaviorWallySpeechVolume::BehaviorWallySpeechVolume(const Json::Value& config)
: ICozmoBehavior(config)
{
  const std::string debugName = "BehaviorWallySpeechVolume.Constructor";
  _iConfig.step      = JsonTools::ParseInt32(config, kStepKey, debugName);
  _iConfig.text      = JsonTools::ParseString(config, kTextKey, debugName);
  _iConfig.limitText = JsonTools::ParseString(config, kLimitTextKey, debugName);
}

void BehaviorWallySpeechVolume::GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const
{
  const char* list[] = { kStepKey, kTextKey, kLimitTextKey };
  expectedKeys.insert(std::begin(list), std::end(list));
}

void BehaviorWallySpeechVolume::OnBehaviorActivated()
{
  int level = kDefaultLevel;
  const std::string saved = Util::FileUtils::ReadFile(kSpeechVolumePath);
  if( !saved.empty() ) {
    level = Util::Clamp( std::atoi(saved.c_str()), kMinLevel, kMaxLevel );
  }
  const int newLevel = Util::Clamp( level + _iConfig.step, kMinLevel, kMaxLevel );

  if( newLevel != level ) {
    Util::FileUtils::CreateDirectory(kSpeechVolumeDir, false, true);
    if( !Util::FileUtils::WriteFile(kSpeechVolumePath, std::to_string(newLevel)) ) {
      LOG_ERROR("BehaviorWallySpeechVolume.WriteFailed", "could not save speech volume to %s", kSpeechVolumePath);
    }
  }
  LOG_INFO("BehaviorWallySpeechVolume.Level", "speech volume %d -> %d", level, newLevel);

  DelegateIfInControl(new SayTextAction( newLevel != level ? _iConfig.text : _iConfig.limitText ));
}

} // namespace Vector
} // namespace Anki
