/**
 * File: behaviorWallySayToFace.h
 *
 * Description: WallyOS. Turn to the best face, optionally play an animation, say a line (one of "texts", picked
 *              at random, or "text"), then play an animation while the head and treads keep following that face.
 *              Optional:
 *                "choices"        list of {text|texts, preAnimName, speakAnimName, animName, animLoops}; one is
 *                                 picked at random each time (dice, coin, magic 8-ball ...)
 *                "speakAnimName"  animation played while he speaks (lift bounces while counting, the result on
 *                                 his face while he says it)
 *                "requireFace"    false: also runs with nobody in view (voice commands); default true
 *                "seekFace"       after the pre-animation, look for the face again; say the line only when
 *                                 he sees it, otherwise play "missAnimName" (hide and seek)
 **/

#ifndef __Engine_Behaviors_BehaviorWallySayToFace_H__
#define __Engine_Behaviors_BehaviorWallySayToFace_H__

#include "engine/aiComponent/behaviorComponent/behaviors/iCozmoBehavior.h"
#include "engine/aiComponent/faceSelectionComponent.h"
#include "engine/smartFaceId.h"

#include <string>
#include <vector>

namespace Anki {
namespace Vector {

class BehaviorWallySayToFace : public ICozmoBehavior
{
protected:
  friend class BehaviorFactory;
  explicit BehaviorWallySayToFace(const Json::Value& config);

public:
  virtual ~BehaviorWallySayToFace() override {}
  virtual bool WantsToBeActivatedBehavior() const override;

protected:
  virtual void GetBehaviorOperationModifiers(BehaviorOperationModifiers& modifiers) const override;
  virtual void GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const override;
  virtual void OnBehaviorActivated() override;

private:
  struct Choice {
    std::vector<std::string> texts;
    std::string preAnimName;
    std::string speakAnimName;
    std::string animName;
    uint32_t    animLoops = 1;
    std::string thenText;           // said after animName (e.g. the "just kidding" after self-destruct)
    std::string thenSpeakAnimName;  // plays while he says thenText
  };

  static Choice ParseChoice(const Json::Value& config, const Choice& defaults);

  SmartFaceID GetBestFace() const;
  void PlayPreAnim();
  void SeekFace();
  void SayLine();
  void PlayWhileTracking();
  void SayThen();

  struct InstanceConfig {
    std::vector<Choice> choices;
    bool requireFace = true;
    bool seekFace    = false;
    std::string missAnimName;
    FaceSelectionComponent::FaceSelectionFactorMap faceSelectionCriteria = FaceSelectionComponent::kDefaultSelectionCriteria;
  };
  struct DynamicVariables {
    SmartFaceID face;
    size_t choice = 0;
  };

  InstanceConfig   _iConfig;
  DynamicVariables _dVars;
};

} // namespace Vector
} // namespace Anki

#endif
