/**
 * File: behaviorWallyNotify.cpp
 *
 * Description: WallyOS. Messages and announcements from wire-pod (see behaviorWallyNotify.h).
 **/

#include "engine/aiComponent/behaviorComponent/behaviors/wally/behaviorWallyNotify.h"

#include "engine/actions/animActions.h"
#include "engine/actions/basicActions.h"
#include "engine/actions/compoundActions.h"
#include "engine/actions/sayTextAction.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/behaviorExternalInterface.h"
#include "engine/aiComponent/behaviorComponent/behaviorContainer.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/beiRobotInfo.h"
#include "engine/aiComponent/behaviorComponent/behaviors/robotDrivenDialog/behaviorPromptUserForVoiceCommand.h"
#include "engine/aiComponent/behaviorComponent/userIntentComponent.h"
#include "engine/aiComponent/behaviorComponent/userIntentData.h"
#include "engine/aiComponent/behaviorComponent/sleepTracker.h"
#include "engine/faceWorld.h"
#include "engine/robot.h"
#include "clad/robotInterface/messageEngineToRobot.h"
#include "clad/types/animationTrigger.h"
#include "osState/wallTime.h"
#include "util/logging/logging.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>

namespace Anki {
namespace Vector {

namespace {
  // eye-only clips (gen_notify.py); the motors never move: head, lift and treads are locked out
  const char* kHmHm       = "anim_wally_notify_hmhm_01";     // hm-hm, glance up and blink
  const char* kLetterIn   = "anim_wally_fx_letter_in_01";    // eyes become the letter, it opens
  const char* kLetterRead = "anim_wally_fx_letter_read_01";  // 1 s, looped while the text types and is read
  const char* kLetterOut  = "anim_wally_fx_letter_out_01";   // letter back to eyes, blink, smile
  const char* kHop        = "anim_wally_announce_hop_01";    // chime, hop, glance left and right, smile
  const char* kTalk       = "anim_wally_announce_talk_01";   // gentle eye bob, looped while he talks
  const u8 kNoMotors = (u8)AnimTrackFlag::HEAD_TRACK | (u8)AnimTrackFlag::LIFT_TRACK | (u8)AnimTrackFlag::BODY_TRACK;
  const float kAnimTimeout_s = 120.f;

  // what he says before showing a message (could become a setting)
  const char* kMessageLine = "You've got a message. I'll show it on my screen.";
  // after it: he offers to read it out, listening without the wake word (yes: reads it, no: "Okay.", else nothing)
  const char* kReadQuestion = "Want me to read it for you?";
  const char* kReadNo = "Okay.";
  const float kHeadUp_deg = 35.f;     // screen towards a person while he shows or says it

  bool MicMuted()
  {
    // written by vic-anim when the mics are muted or unmuted (none yet: not muted since boot)
    char c = '0';
    if( FILE* fp = fopen("/tmp/wally_mic_muted", "r") ) {
      c = (char)fgetc(fp);
      fclose(fp);
    }
    return c == '1';
  }

  // same reading time as WallyFaceFx: 0.3 s fade, 13 characters a second, then 2.5 s to finish reading
  const float kFade_s = .3f;
  const float kTypeChars_s = 13.f;
  const float kHoldAfter_s = 2.5f;
}

BehaviorWallyNotify::BehaviorWallyNotify(const Json::Value& config)
: ICozmoBehavior(config)
{
}

void BehaviorWallyNotify::InitBehavior()
{
  GetBEI().GetBehaviorContainer().FindBehaviorByIDAndDowncast(BEHAVIOR_ID(WallyNotifyReadPrompt),
                                                              BEHAVIOR_CLASS(PromptUserForVoiceCommand),
                                                              _readPrompt);
}

void BehaviorWallyNotify::GetAllDelegates(std::set<IBehavior*>& delegates) const
{
  if( _readPrompt != nullptr ) {
    delegates.insert(_readPrompt.get());
  }
}

IActionRunner* BehaviorWallyNotify::LookUpAction()
{
  // screen towards the person: turn to a face he saw in the last 30 s (head and turn in place, never on the
  // charger or in a hand), otherwise just raise his head
  const auto& robot = GetBEI().GetRobotInfo();
  Pose3d facePose;
  const RobotTimeStamp_t seen = GetBEI().GetFaceWorld().GetLastObservedFace(facePose);
  const bool recentFace = (seen > 0) && (robot.GetLastImageTimeStamp() < seen + 30000);
  if( recentFace && !robot.IsOnChargerPlatform() && !robot.IsPickedUp() ) {
    return new TurnTowardsLastFacePoseAction(DEG_TO_RAD(120.f));
  }
  return new MoveHeadToAngleAction(DEG_TO_RAD(kHeadUp_deg));
}

bool BehaviorWallyNotify::IsQuietTime() const
{
  // his quiet hours, 23:00-07:00 local time (if the clock is not set yet: not quiet)
  struct tm t;
  if( !WallTime::getInstance()->GetApproximateLocalTime(t) ) {
    return false;
  }
  return (t.tm_hour >= 23) || (t.tm_hour < 7);
}

bool BehaviorWallyNotify::WantsToBeActivatedBehavior() const
{
  const WallyNotify::Item* item = WallyNotify::Front();
  if( item == nullptr ) {
    return false;
  }
  if( item->urgent ) {
    return true;
  }
  const bool asleep = GetBEI().GetSleepTracker().IsAsleep();
  return !asleep && !IsQuietTime();
}

void BehaviorWallyNotify::OnBehaviorActivated()
{
  _dVars = DynamicVariables();
  const WallyNotify::Item* item = WallyNotify::Front();
  if( item == nullptr ) {
    return;
  }
  _dVars.item = *item;
  WallyNotify::Pop();
  LOG_WARNING("BehaviorWallyNotify.Start", "%s%s", WallyNotify::KindName(_dVars.item.kind),
              _dVars.item.urgent ? " (urgent)" : "");

  if( GetBEI().GetSleepTracker().IsAsleep() ) {
    // urgent while asleep: wake up gently first (eyes only)
    DelegateIfInControl(new TriggerAnimationAction(AnimationTrigger::WakeupGetout, 1, true, kNoMotors),
                        [this]() { Start(); });
    return;
  }
  Start();
}

void BehaviorWallyNotify::Start()
{
  switch( _dVars.item.kind ) {
    case WallyNotify::Kind::Message:
      _dVars.lookedUp = true;
      DelegateIfInControl(LookUpAction(), [this]() { PlayMessage(); });
      break;
    case WallyNotify::Kind::Announce:
      _dVars.lookedUp = true;
      DelegateIfInControl(LookUpAction(), [this]() { PlayAnnouncement(); });
      break;
    case WallyNotify::Kind::Say:
      DelegateIfInControl(new SayTextAction(_dVars.item.text), [this]() { Done(); });
      break;
  }
}

void BehaviorWallyNotify::PlayMessage()
{
  // hand the text to vic-anim, which draws it inside the letter (kept in memory there too, never on disk)
  const std::string text = WallyNotify::ToScreenText(_dVars.item.text);
  RobotInterface::WallyFaceText msg;
  const size_t n = std::min(text.size(), msg.text.size() - 1);
  msg.text.fill(0);
  std::copy_n(text.data(), n, msg.text.begin());
  GetBEI().GetRobotInfo()._robot.SendMessage(RobotInterface::EngineToRobot(std::move(msg)));

  const float read_s = kFade_s + (float)(n + 1) / kTypeChars_s + kHoldAfter_s;
  const u32 loops = (u32)std::max(1.f, std::ceil(read_s));
  auto* seq = new CompoundActionSequential({
    new PlayAnimationAction(kHmHm, 1, true, kNoMotors, kAnimTimeout_s),
    new SayTextAction(kMessageLine),
    new PlayAnimationAction(kLetterIn, 1, true, kNoMotors, kAnimTimeout_s),
    new PlayAnimationAction(kLetterRead, loops, true, kNoMotors, kAnimTimeout_s),
    new PlayAnimationAction(kLetterOut, 1, true, kNoMotors, kAnimTimeout_s),
  });
  DelegateIfInControl(seq, [this]() { AskToRead(); });
}

void BehaviorWallyNotify::PlayAnnouncement()
{
  DelegateIfInControl(new PlayAnimationAction(kHop, 1, true, kNoMotors, kAnimTimeout_s), [this]() {
    auto* say = new SayTextAction("Announcement from Home Assistant: " + _dVars.item.text);
    auto* bob = new PlayAnimationAction(kTalk, 0, true, kNoMotors, kAnimTimeout_s);
    auto* both = new CompoundActionParallel({ say, bob });
    both->SetShouldEndWhenFirstActionCompletes(true);   // the bob loops until he has finished talking
    DelegateIfInControl(both, [this]() { Done(); });
  });
}

void BehaviorWallyNotify::AskToRead()
{
  // not when he can't hear the answer (muted) or in quiet hours (an urgent message got through)
  if( _readPrompt == nullptr || MicMuted() || IsQuietTime() ) {
    Done();
    return;
  }
  _readPrompt->SetPromptString(kReadQuestion);
  if( !_readPrompt->WantsToBeActivated() ) {
    Done();
    return;
  }
  WallyNotify::SetReadPromptOpen(true);
  DelegateIfInControl(_readPrompt.get(), &BehaviorWallyNotify::OnReadAnswer);
}

void BehaviorWallyNotify::OnReadAnswer()
{
  // yes or no from wire-pod's intents; silence, anything unmatched or a timeout: carry on (the prompt clears those)
  WallyNotify::SetReadPromptOpen(false);
  UserIntentComponent& uic = GetBehaviorComp<UserIntentComponent>();
  if( uic.IsUserIntentPending(USER_INTENT(wally_read_none)) ) {
    uic.DropUserIntent(USER_INTENT(wally_read_none));
  }
  if( uic.IsUserIntentPending(USER_INTENT(wally_read_yes)) ) {
    uic.DropUserIntent(USER_INTENT(wally_read_yes));
    LOG_WARNING("BehaviorWallyNotify.ReadAnswer", "yes");
    DelegateIfInControl(new SayTextAction(_dVars.item.text), [this]() { Done("read_aloud"); });
  } else if( uic.IsUserIntentPending(USER_INTENT(wally_read_no)) ) {
    uic.DropUserIntent(USER_INTENT(wally_read_no));
    LOG_WARNING("BehaviorWallyNotify.ReadAnswer", "no");
    DelegateIfInControl(new SayTextAction(kReadNo), [this]() { Done(); });
  } else {
    LOG_WARNING("BehaviorWallyNotify.ReadAnswer", "none");
    Done();
  }
}

void BehaviorWallyNotify::Done(const char* result)
{
  _dVars.done = true;
  WallyNotify::Report(_dVars.item, result);
  LOG_WARNING("BehaviorWallyNotify.Done", "%s %s", WallyNotify::KindName(_dVars.item.kind), result);
  if( _dVars.lookedUp ) {
    // head back to level
    DelegateIfInControl(new MoveHeadToAngleAction(0.f));
  }
}

void BehaviorWallyNotify::OnBehaviorDeactivated()
{
  WallyNotify::SetReadPromptOpen(false);
  if( !_dVars.done && !_dVars.item.text.empty() ) {
    WallyNotify::Report(_dVars.item, "interrupted");
    LOG_WARNING("BehaviorWallyNotify.Interrupted", "%s", WallyNotify::KindName(_dVars.item.kind));
  }
  _dVars = DynamicVariables();   // the text goes with it
}

} // namespace Vector
} // namespace Anki
