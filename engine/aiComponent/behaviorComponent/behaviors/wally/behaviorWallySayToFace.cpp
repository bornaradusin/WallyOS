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
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/beiRobotInfo.h"
#include "coretech/common/engine/jsonTools.h"
#include "util/random/randomGenerator.h"

namespace Anki {
namespace Vector {

namespace {
  const char* kTextKey        = "text";
  const char* kTextsKey       = "texts";
  const char* kPreAnimKey     = "preAnimName";
  const char* kSpeakAnimKey   = "speakAnimName";
  const char* kAnimNameKey    = "animName";
  const char* kAnimLoopsKey   = "animLoops";
  const char* kChoicesKey     = "choices";
  const char* kRequireFaceKey = "requireFace";
  const char* kSeekFaceKey    = "seekFace";
  const char* kMissAnimKey    = "missAnimName";
  const char* kThenTextKey    = "thenText";
  const char* kThenSpeakKey   = "thenSpeakAnimName";
}

BehaviorWallySayToFace::Choice BehaviorWallySayToFace::ParseChoice(const Json::Value& config, const Choice& defaults)
{
  Choice c = defaults;
  if( config.isMember(kTextsKey) ) {
    c.texts.clear();
    for( const auto& t : config[kTextsKey] ) { c.texts.push_back(t.asString()); }
  } else if( config.isMember(kTextKey) ) {
    c.texts = { config[kTextKey].asString() };
  }
  c.preAnimName   = config.get(kPreAnimKey,   c.preAnimName).asString();
  c.speakAnimName = config.get(kSpeakAnimKey, c.speakAnimName).asString();
  c.animName      = config.get(kAnimNameKey,  c.animName).asString();
  c.animLoops     = config.get(kAnimLoopsKey, c.animLoops).asUInt();
  c.thenText          = config.get(kThenTextKey,  c.thenText).asString();
  c.thenSpeakAnimName = config.get(kThenSpeakKey, c.thenSpeakAnimName).asString();
  return c;
}

BehaviorWallySayToFace::BehaviorWallySayToFace(const Json::Value& config)
: ICozmoBehavior(config)
{
  // top-level keys are the defaults for every choice
  const Choice defaults = ParseChoice(config, Choice());
  if( config[kChoicesKey].isArray() ) {
    for( const auto& c : config[kChoicesKey] ) { _iConfig.choices.push_back(ParseChoice(c, defaults)); }
  } else {
    _iConfig.choices.push_back(defaults);
  }
  for( const auto& c : _iConfig.choices ) {
    ANKI_VERIFY(!c.texts.empty(), "BehaviorWallySayToFace.Constructor.NoText", "%s: every choice needs text or texts",
                GetDebugLabel().c_str());
  }
  _iConfig.requireFace  = config.get(kRequireFaceKey, true).asBool();
  _iConfig.seekFace     = config.get(kSeekFaceKey, false).asBool();
  _iConfig.missAnimName = config.get(kMissAnimKey, "").asString();
}

void BehaviorWallySayToFace::GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const
{
  const char* list[] = { kTextKey, kTextsKey, kPreAnimKey, kSpeakAnimKey, kAnimNameKey, kAnimLoopsKey,
                         kChoicesKey, kRequireFaceKey, kSeekFaceKey, kMissAnimKey, kThenTextKey, kThenSpeakKey };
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
  // normally only with someone to say it to; voice commands run anyway
  return !_iConfig.requireFace || GetBestFace().IsValid();
}

void BehaviorWallySayToFace::OnBehaviorActivated()
{
  _dVars = DynamicVariables();
  _dVars.choice = (size_t) GetRNG().RandInt( (int)_iConfig.choices.size() );
  _dVars.face = GetBestFace();
  // voice commands on the charger: no turning or following with the treads, he stays where he is
  if( !_iConfig.requireFace && GetBEI().GetRobotInfo().IsOnChargerPlatform() ) {
    _dVars.face.Reset();
  }
  if( !_dVars.face.IsValid() ) {
    if( _iConfig.requireFace ) {
      return;
    }
    PlayPreAnim();
    return;
  }
  // look at them first; say the line even if the turn fails
  DelegateIfInControl(new TurnTowardsFaceAction(_dVars.face), [this]() { PlayPreAnim(); });
}

void BehaviorWallySayToFace::PlayPreAnim()
{
  const auto& c = _iConfig.choices[_dVars.choice];
  auto next = [this]() {
    if( _iConfig.seekFace && _dVars.face.IsValid() ) {
      SeekFace();
    } else {
      SayLine();
    }
  };
  if( c.preAnimName.empty() ) {
    next();
    return;
  }
  DelegateIfInControl(new PlayAnimationAction(c.preAnimName), next);
}

void BehaviorWallySayToFace::SeekFace()
{
  // turn back to where they were; only a face he really sees counts
  auto* turn = new TurnTowardsFaceAction(_dVars.face);
  turn->SetRequireFaceConfirmation(true);
  turn->SetLockOnClosestFaceAfterTurn(true);
  DelegateIfInControl(turn, [this](ActionResult res) {
    if( res == ActionResult::SUCCESS ) {
      SayLine();
    } else if( !_iConfig.missAnimName.empty() ) {
      DelegateIfInControl(new PlayAnimationAction(_iConfig.missAnimName));
    }
  });
}

void BehaviorWallySayToFace::SayLine()
{
  const auto& c = _iConfig.choices[_dVars.choice];
  const auto& line = c.texts[ GetRNG().RandInt( (int)c.texts.size() ) ];
  auto* say = new SayTextAction(line);
  if( c.speakAnimName.empty() ) {
    DelegateIfInControl(say, [this]() { PlayWhileTracking(); });
    return;
  }
  // the animation plays while he talks (face, lift, head); both finish before he moves on
  auto* anim = new PlayAnimationAction(c.speakAnimName);
  auto* both = new CompoundActionParallel({ say, anim });
  DelegateIfInControl(both, [this]() { PlayWhileTracking(); });
}

void BehaviorWallySayToFace::PlayWhileTracking()
{
  const auto& c = _iConfig.choices[_dVars.choice];
  if( c.animName.empty() ) {
    SayThen();
    return;
  }
  if( !_dVars.face.IsValid() ) {
    DelegateIfInControl(new PlayAnimationAction(c.animName, c.animLoops), [this]() { SayThen(); });
    return;
  }
  // the animation drives face, lift and sound; head and treads stay on the face until it finishes
  const u8 tracksToLock = (u8)AnimTrackFlag::HEAD_TRACK | (u8)AnimTrackFlag::BODY_TRACK;
  auto* anim  = new PlayAnimationAction(c.animName, c.animLoops, true, tracksToLock);
  auto* track = new TrackFaceAction(_dVars.face);
  auto* both  = new CompoundActionParallel({ anim, track });
  both->SetShouldEndWhenFirstActionCompletes(true);
  DelegateIfInControl(both, [this]() { SayThen(); });
}

void BehaviorWallySayToFace::SayThen()
{
  const auto& c = _iConfig.choices[_dVars.choice];
  if( c.thenText.empty() ) {
    return;
  }
  auto* say = new SayTextAction(c.thenText);
  if( c.thenSpeakAnimName.empty() ) {
    DelegateIfInControl(say);
    return;
  }
  DelegateIfInControl(new CompoundActionParallel({ say, new PlayAnimationAction(c.thenSpeakAnimName) }));
}

} // namespace Vector
} // namespace Anki
