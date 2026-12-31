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
#include "engine/faceWorld.h"
#include "coretech/common/engine/jsonTools.h"
#include "util/random/randomGenerator.h"
#include "util/logging/logging.h"
#include <algorithm>
#include <cctype>
#include <cstdio>
#include <cstdlib>
#include <ctime>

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
  const char* kPreTextKey     = "preText";
  const char* kPreSpeakKey    = "preSpeakAnimName";
  const char* kSearchAnimKey  = "searchAnimName";
  const char* kMissTextKey    = "missText";
  const char* kNoTrackingKey  = "noTracking";
  const char* kLockBodyKey    = "lockBodyOnCharger";
  const char* kOnceAfterUpdateKey = "onceAfterUpdate";
  const char* kFriendEventKey = "friendEvent";
  const char* kSelfChoicesKey = "selfChoices";

  // WallyOS version now running, and the last one he noted (onceAfterUpdate): that version on the first line,
  // when he last celebrated (seconds since 1970) on the second
  const char* kVersionFile     = "/etc/wallyos-version";
  const char* kCelebratedFile  = "/data/data/com.anki.victor/persistent/wally/celebrated_version";
  const long  kCelebrateEvery_s = 7L * 24 * 3600; // owners who update often don't get it every morning
  const long  kClockSet_s       = 1735689600L;    // 2025-01-01: before that his clock isn't set yet

  long LastCelebrated()
  {
    long when = 0;
    if( FILE* fp = fopen(kCelebratedFile, "r") ) {
      char buf[64] = {0};
      if( fgets(buf, sizeof(buf), fp) != nullptr && fgets(buf, sizeof(buf), fp) != nullptr ) { when = atol(buf); }
      fclose(fp);
    }
    return when;
  }

  void SaveCelebrated(const std::string& version, long when)
  {
    if( FILE* fp = fopen(kCelebratedFile, "w") ) {
      fprintf(fp, "%s\n%ld\n", version.c_str(), when);
      fclose(fp);
    }
  }

  std::string FirstLine(const char* path)
  {
    std::string line;
    if( FILE* fp = fopen(path, "r") ) {
      char buf[64] = {0};
      if( fgets(buf, sizeof(buf), fp) != nullptr ) { line = buf; }
      fclose(fp);
    }
    while( !line.empty() && (line.back() == '\n' || line.back() == '\r' || line.back() == ' ') ) { line.pop_back(); }
    return line;
  }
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
  c.preText           = config.get(kPreTextKey,   c.preText).asString();
  c.preSpeakAnimName  = config.get(kPreSpeakKey,  c.preSpeakAnimName).asString();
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
  if( config[kSelfChoicesKey].isArray() ) {
    for( const auto& c : config[kSelfChoicesKey] ) { _iConfig.selfChoices.push_back(ParseChoice(c, defaults)); }
  }
  for( const auto& c : _iConfig.selfChoices ) {
    ANKI_VERIFY(!c.texts.empty(), "BehaviorWallySayToFace.Constructor.NoText", "%s: every self choice needs text or texts",
                GetDebugLabel().c_str());
  }
  for( const auto& c : _iConfig.choices ) {
    ANKI_VERIFY(!c.texts.empty(), "BehaviorWallySayToFace.Constructor.NoText", "%s: every choice needs text or texts",
                GetDebugLabel().c_str());
  }
  _iConfig.requireFace  = config.get(kRequireFaceKey, true).asBool();
  _iConfig.seekFace     = config.get(kSeekFaceKey, false).asBool();
  _iConfig.missAnimName = config.get(kMissAnimKey, "").asString();
  _iConfig.searchAnimName    = config.get(kSearchAnimKey, "").asString();
  _iConfig.missText          = config.get(kMissTextKey, "").asString();
  _iConfig.noTracking        = config.get(kNoTrackingKey, false).asBool();
  _iConfig.lockBodyOnCharger = config.get(kLockBodyKey, false).asBool();
  _iConfig.onceAfterUpdate   = config.get(kOnceAfterUpdateKey, false).asBool();
  _iConfig.friendEvent       = config.get(kFriendEventKey, "").asString();
  if( _iConfig.onceAfterUpdate ) {
    // read once: the version only changes with a reboot
    _version = FirstLine(kVersionFile);
    _versionPending = !_version.empty() && (_version != FirstLine(kCelebratedFile));
  }
}

void BehaviorWallySayToFace::GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const
{
  const char* list[] = { kTextKey, kTextsKey, kPreAnimKey, kSpeakAnimKey, kAnimNameKey, kAnimLoopsKey,
                         kChoicesKey, kRequireFaceKey, kSeekFaceKey, kMissAnimKey, kThenTextKey, kThenSpeakKey,
                         kPreTextKey, kPreSpeakKey, kSearchAnimKey, kMissTextKey, kNoTrackingKey, kLockBodyKey,
                         kOnceAfterUpdateKey, kFriendEventKey, kSelfChoicesKey };
  expectedKeys.insert(std::begin(list), std::end(list));
}

void BehaviorWallySayToFace::GetBehaviorOperationModifiers(BehaviorOperationModifiers& modifiers) const
{
  modifiers.visionModesForActivatableScope->insert({ VisionMode::Faces, EVisionUpdateFrequency::Low });
  modifiers.visionModesForActiveScope->insert({ VisionMode::Faces, EVisionUpdateFrequency::Standard });
}

const BehaviorWallySayToFace::Choice& BehaviorWallySayToFace::Cur() const
{
  const auto& list = _dVars.useSelf ? _iConfig.selfChoices : _iConfig.choices;
  return list[ std::min(_dVars.choice, list.size() - 1) ];
}

std::string BehaviorWallySayToFace::FaceName(const SmartFaceID& face) const
{
  if( face.IsValid() ) {
    const auto* f = GetBEI().GetFaceWorld().GetFace(face);
    if( f != nullptr && f->HasName() ) {
      return f->GetName();
    }
  }
  return "friend";
}

SmartFaceID BehaviorWallySayToFace::GetBestFace() const
{
  return GetAIComp<FaceSelectionComponent>().GetBestFaceToUse(_iConfig.faceSelectionCriteria);
}

bool BehaviorWallySayToFace::WantsToBeActivatedBehavior() const
{
  // WallyOS 1.4.8: once after each update, the first time he sees someone
  if( _iConfig.onceAfterUpdate ) {
    if( !_versionPending ) {
      return false;
    }
    const long now = (long)time(nullptr);
    if( now < kClockSet_s ) {
      return false; // wait for the clock, to know how long ago the last one was
    }
    const long last = LastCelebrated();
    if( last > 0 && now >= last && now - last < kCelebrateEvery_s ) {
      // celebrated this week already: note the new version quietly
      _versionPending = false;
      SaveCelebrated(_version, last);
      PRINT_NAMED_WARNING("BehaviorWallySayToFace.AfterUpdate", "%s: %s noted, celebrated less than a week ago",
                          GetDebugLabel().c_str(), _version.c_str());
      return false;
    }
  }
  // WallyOS 1.4.9 robot friends: only with news of this kind waiting (and the feature on)
  if( !_iConfig.friendEvent.empty() && !(WallyFriends::Enabled() && WallyFriends::Has(_iConfig.friendEvent)) ) {
    return false;
  }
  // normally only with someone to say it to; voice commands run anyway
  return !_iConfig.requireFace || GetBestFace().IsValid();
}

void BehaviorWallySayToFace::OnBehaviorActivated()
{
  _dVars = DynamicVariables();
  if( _iConfig.onceAfterUpdate ) {
    // saved at the start, so an interrupted one doesn't come back again and again
    _versionPending = false;
    SaveCelebrated(_version, (long)time(nullptr));
    PRINT_NAMED_WARNING("BehaviorWallySayToFace.AfterUpdate", "%s: celebrating %s", GetDebugLabel().c_str(), _version.c_str());
  }
  _dVars.choice = (size_t) GetRNG().RandInt( (int)_iConfig.choices.size() );
  _dVars.face = GetBestFace();
  _dVars.faceName = FaceName(_dVars.face);
  _dVars.onCharger = GetBEI().GetRobotInfo().IsOnChargerPlatform();
  if( !_iConfig.friendEvent.empty() ) {
    // take the news now, so it is told once even if something interrupts him
    if( !WallyFriends::Take(_iConfig.friendEvent, _dVars.friendItem) ) {
      return;
    }
    const auto lower = [](std::string t) {
      std::transform(t.begin(), t.end(), t.begin(), [](unsigned char c) { return (char)std::tolower(c); });
      return t;
    };
    if( !_iConfig.selfChoices.empty() && _dVars.face.IsValid() && _dVars.faceName != "friend" &&
        lower(_dVars.faceName) == lower(_dVars.friendItem.detail) ) {
      _dVars.useSelf = true;
      _dVars.choice = (size_t) GetRNG().RandInt( (int)_iConfig.selfChoices.size() );
    }
    PRINT_NAMED_WARNING("BehaviorWallySayToFace.Friend", "%s: telling %s news%s", GetDebugLabel().c_str(),
                        _iConfig.friendEvent.c_str(), _dVars.useSelf ? " to the person in it" : "");
    if( _dVars.onCharger ) {
      // on the charger: head, face and voice only, no turning
      _dVars.face.Reset();
      PlayPreAnim();
      return;
    }
  }
  // voice commands on the charger: no turning or following with the treads, he stays where he is
  if( !_iConfig.requireFace && GetBEI().GetRobotInfo().IsOnChargerPlatform() ) {
    _dVars.face.Reset();
  }
  // the after-update one on the charger: no turn either, just his head, face and voice
  if( _iConfig.onceAfterUpdate && _dVars.onCharger ) {
    _dVars.face.Reset();
    PlayPreAnim();
    return;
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
  const auto& c = Cur();
  if( c.preAnimName.empty() ) {
    SayPreText();
    return;
  }
  DelegateIfInControl(new PlayAnimationAction(c.preAnimName, 1, true, BodyLock()), [this]() { SayPreText(); });
}

void BehaviorWallySayToFace::SayPreText()
{
  const auto& c = Cur();
  auto next = [this]() {
    if( _iConfig.seekFace && !_iConfig.searchAnimName.empty() ) {
      SearchThenSeek();
    } else if( _iConfig.seekFace && _dVars.face.IsValid() ) {
      SeekFace();
    } else {
      SayLine();
    }
  };
  if( c.preText.empty() ) {
    next();
    return;
  }
  auto* say = new SayTextAction(Fill(c.preText));
  if( c.preSpeakAnimName.empty() ) {
    DelegateIfInControl(say, next);
    return;
  }
  DelegateIfInControl(new CompoundActionParallel({ say, new PlayAnimationAction(c.preSpeakAnimName, 1, true, BodyLock()) }),
                      next);
}

void BehaviorWallySayToFace::SearchThenSeek()
{
  // look around (the clip turns and drives a little); a face seen from now on counts
  _dVars.searchStart_ms = GetBEI().GetRobotInfo().GetLastMsgTimestamp();
  DelegateIfInControl(new PlayAnimationAction(_iConfig.searchAnimName, 1, true, BodyLock()), [this]() {
    Pose3d pose;
    const RobotTimeStamp_t seen = GetBEI().GetFaceWorld().GetLastObservedFace(pose);
    const SmartFaceID best = GetBestFace();
    if( seen >= _dVars.searchStart_ms && seen > 0 && best.IsValid() ) {
      _dVars.face = best;
      _dVars.faceName = FaceName(best);
      SeekFace();
    } else {
      Missed();
    }
  });
}

void BehaviorWallySayToFace::Missed()
{
  if( _iConfig.missAnimName.empty() ) {
    return;
  }
  auto* anim = new PlayAnimationAction(_iConfig.missAnimName, 1, true, BodyLock());
  if( _iConfig.missText.empty() ) {
    DelegateIfInControl(anim);
    return;
  }
  DelegateIfInControl(new CompoundActionParallel({ new SayTextAction(Fill(_iConfig.missText)), anim }));
}

std::string BehaviorWallySayToFace::Fill(const std::string& line) const
{
  // {name}: the face he turned to; {friend} and {detail}: robot friends news
  const std::pair<const char*, const std::string*> fields[] = {
    { "{name}", &_dVars.faceName }, { "{friend}", &_dVars.friendItem.friendName }, { "{detail}", &_dVars.friendItem.detail } };
  std::string out = line;
  for( const auto& f : fields ) {
    const std::string key = f.first;
    size_t at = 0;
    while( (at = out.find(key, at)) != std::string::npos ) {
      out.replace(at, key.size(), *f.second);
      at += f.second->size();
    }
  }
  return out;
}

u8 BehaviorWallySayToFace::BodyLock() const
{
  return ( _iConfig.lockBodyOnCharger && _dVars.onCharger ) ? (u8)AnimTrackFlag::BODY_TRACK : (u8)AnimTrackFlag::NO_TRACKS;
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
    } else {
      Missed();
    }
  });
}

void BehaviorWallySayToFace::SayLine()
{
  const auto& c = Cur();
  const auto& line = c.texts[ GetRNG().RandInt( (int)c.texts.size() ) ];
  auto* say = new SayTextAction(Fill(line));
  if( c.speakAnimName.empty() ) {
    DelegateIfInControl(say, [this]() { PlayWhileTracking(); });
    return;
  }
  // the animation plays while he talks (face, lift, head); both finish before he moves on
  auto* anim = new PlayAnimationAction(c.speakAnimName, 1, true, BodyLock());
  auto* both = new CompoundActionParallel({ say, anim });
  DelegateIfInControl(both, [this]() { PlayWhileTracking(); });
}

void BehaviorWallySayToFace::PlayWhileTracking()
{
  const auto& c = Cur();
  if( c.animName.empty() ) {
    SayThen();
    return;
  }
  if( !_dVars.face.IsValid() || _iConfig.noTracking ) {
    DelegateIfInControl(new PlayAnimationAction(c.animName, c.animLoops, true, BodyLock()), [this]() { SayThen(); });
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
  const auto& c = Cur();
  if( c.thenText.empty() ) {
    return;
  }
  auto* say = new SayTextAction(Fill(c.thenText));
  if( c.thenSpeakAnimName.empty() ) {
    DelegateIfInControl(say);
    return;
  }
  DelegateIfInControl(new CompoundActionParallel({ say, new PlayAnimationAction(c.thenSpeakAnimName, 1, true, BodyLock()) }));
}

} // namespace Vector
} // namespace Anki
