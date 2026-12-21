/**
 * File: behaviorWallySayToFace.h
 *
 * Description: WallyOS. Turn to the best face, optionally play an animation, say a line (one of "texts", picked
 *              at random, or "text"), then play an animation while the head and treads keep following that face.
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
  SmartFaceID GetBestFace() const;
  void PlayPreAnim();
  void SayLine();
  void PlayWhileTracking();

  struct InstanceConfig {
    std::vector<std::string> texts;
    std::string preAnimName;
    std::string animName;
    uint32_t    animLoops = 1;
    FaceSelectionComponent::FaceSelectionFactorMap faceSelectionCriteria = FaceSelectionComponent::kDefaultSelectionCriteria;
  };
  struct DynamicVariables {
    SmartFaceID face;
  };

  InstanceConfig   _iConfig;
  DynamicVariables _dVars;
};

} // namespace Vector
} // namespace Anki

#endif
