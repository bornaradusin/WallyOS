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
#include "util/random/randomGenerator.h"

namespace Anki {
namespace Vector {

namespace {
  const char* kTextKey      = "text";
  const char* kTextsKey     = "texts";
  const char* kPreAnimKey   = "preAnimName";
  const char* kAnimNameKey  = "animName";
  const char* kAnimLoopsKey = "animLoops";
}

BehaviorWallySayToFace::BehaviorWallySayToFace(const Json::Value& config)
: ICozmoBehavior(config)
{
  const std::string debugName = "BehaviorWallySayToFace.Constructor";
  if( config.isMember(kTextsKey) ) {
    for( const auto& t : config[kTextsKey] ) { _iConfig.texts.push_back(t.asString()); }
  } else {
    _iConfig.texts.push_back(JsonTools::ParseString(config, kTextKey, debugName));
  }
  ANKI_VERIFY(!_iConfig.texts.empty(), "BehaviorWallySayToFace.Constructor.NoText", "needs text or texts");
  _iConfig.preAnimName = config.get(kPreAnimKey, "").asString();
  _iConfig.animName  = JsonTools::ParseString(config, kAnimNameKey, debugName);
  _iConfig.animLoops = config.get(kAnimLoopsKey, 1).asUInt();
}

void BehaviorWallySayToFace::GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const
{
  const char* list[] = { kTextKey, kTextsKey, kPreAnimKey, kAnimNameKey, kAnimLoopsKey };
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
  DelegateIfInControl(new TurnTowardsFaceAction(_dVars.face), [this]() { PlayPreAnim(); });
}

void BehaviorWallySayToFace::PlayPreAnim()
{
  if( _iConfig.preAnimName.empty() ) {
    SayLine();
    return;
  }
  DelegateIfInControl(new PlayAnimationAction(_iConfig.preAnimName), [this]() { SayLine(); });
}

void BehaviorWallySayToFace::SayLine()
{
  const auto& line = _iConfig.texts[ GetRNG().RandInt( (int)_iConfig.texts.size() ) ];
  DelegateIfInControl(new SayTextAction(line), [this]() { PlayWhileTracking(); });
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
