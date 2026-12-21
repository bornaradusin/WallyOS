/**
 * File: behaviorWallySayToFace.cpp
 *
 * Description: WallyOS. Turn to the best face, say a line, then play an animation while following the face.
 **/

#include "engine/aiComponent/behaviorComponent/behaviors/wally/behaviorWallySayToFace.h"

#include "engine/actions/animActions.h"
#include "engine/actions/basicActions.h"
#include "engine/actions/compoundActions.h"
#include "engine/actions/sayTextAction.h"
#include "engine/actions/trackFaceAction.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/behaviorExternalInterface.h"
#include "coretech/common/engine/jsonTools.h"

namespace Anki {
namespace Vector {

namespace {
  const char* kTextKey      = "text";
  const char* kAnimNameKey  = "animName";
  const char* kAnimLoopsKey = "animLoops";
}

BehaviorWallySayToFace::BehaviorWallySayToFace(const Json::Value& config)
: ICozmoBehavior(config)
{
  const std::string debugName = "BehaviorWallySayToFace.Constructor";
  _iConfig.text      = JsonTools::ParseString(config, kTextKey, debugName);
  _iConfig.animName  = JsonTools::ParseString(config, kAnimNameKey, debugName);
  _iConfig.animLoops = config.get(kAnimLoopsKey, 1).asUInt();
}

void BehaviorWallySayToFace::GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const
{
  const char* list[] = { kTextKey, kAnimNameKey, kAnimLoopsKey };
  expectedKeys.insert(std::begin(list), std::end(list));
}

void BehaviorWallySayToFace::GetBehaviorOperationModifiers(BehaviorOperationModifiers& modifiers) const
{
  modifiers.visionModesForActivatableScope->insert({ VisionMode::Faces, EVisionUpdateFrequency::Low });
  modifiers.visionModesForActiveScope->insert({ VisionMode::Faces, EVisionUpdateFrequency::Standard });
}

SmartFaceID BehaviorWallySayToFace::GetBestFace() const
{
  return GetAIComp<FaceSelectionComponent>().GetBestFaceToUse(_iConfig.faceSelectionCriteria);
}

bool BehaviorWallySayToFace::WantsToBeActivatedBehavior() const
{
  // only with someone to say it to
  return GetBestFace().IsValid();
}

void BehaviorWallySayToFace::OnBehaviorActivated()
{
  _dVars = DynamicVariables();
  _dVars.face = GetBestFace();
  if( !_dVars.face.IsValid() ) {
    return;
  }
  // look at them first; say the line even if the turn fails
  DelegateIfInControl(new TurnTowardsFaceAction(_dVars.face), [this]() { SayLine(); });
}

void BehaviorWallySayToFace::SayLine()
{
  DelegateIfInControl(new SayTextAction(_iConfig.text), [this]() { PlayWhileTracking(); });
}

void BehaviorWallySayToFace::PlayWhileTracking()
{
  // the animation drives face, lift and sound; head and treads stay on the face until it finishes
  const u8 tracksToLock = (u8)AnimTrackFlag::HEAD_TRACK | (u8)AnimTrackFlag::BODY_TRACK;
  auto* anim  = new PlayAnimationAction(_iConfig.animName, _iConfig.animLoops, true, tracksToLock);
  auto* track = new TrackFaceAction(_dVars.face);
  auto* both  = new CompoundActionParallel({ anim, track });
  both->SetShouldEndWhenFirstActionCompletes(true);
  DelegateIfInControl(both);
}

} // namespace Vector
} // namespace Anki
