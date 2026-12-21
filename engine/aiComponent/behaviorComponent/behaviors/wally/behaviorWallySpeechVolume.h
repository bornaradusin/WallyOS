/**
 * File: behaviorWallySpeechVolume.h
 *
 * Description: WallyOS. "Talk louder" / "talk quieter": changes only the volume of his speech (level 1-5, saved on
 *              the robot in persistent/wally/speech_volume, read by the anim process for every line he says), then
 *              says a line at the new volume. The master volume ("volume up/down") is not touched.
 **/

#ifndef __Engine_Behaviors_BehaviorWallySpeechVolume_H__
#define __Engine_Behaviors_BehaviorWallySpeechVolume_H__

#include "engine/aiComponent/behaviorComponent/behaviors/iCozmoBehavior.h"

#include <string>

namespace Anki {
namespace Vector {

class BehaviorWallySpeechVolume : public ICozmoBehavior
{
protected:
  friend class BehaviorFactory;
  explicit BehaviorWallySpeechVolume(const Json::Value& config);

public:
  virtual ~BehaviorWallySpeechVolume() override {}
  virtual bool WantsToBeActivatedBehavior() const override { return true; }

protected:
  virtual void GetBehaviorOperationModifiers(BehaviorOperationModifiers& modifiers) const override {}
  virtual void GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const override;
  virtual void OnBehaviorActivated() override;

private:
  struct InstanceConfig {
    bool setLevelFromIntent = false; // set the level from the wally_speech_volume intent, say nothing
    int step = 1;               // +1 louder, -1 quieter
    std::string text;           // said at the new volume
    std::string limitText;      // said when it can't go any further
  };
  InstanceConfig _iConfig;
};

} // namespace Vector
} // namespace Anki

#endif
