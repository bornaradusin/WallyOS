/**
 * File: behaviorWallySimonSays.cpp
 *
 * Description: WallyOS 1.4.8. Simon says, with you as Simon (see the .h).
 **/

#include "engine/aiComponent/behaviorComponent/behaviors/wally/behaviorWallySimonSays.h"

#include "coretech/common/engine/utils/timer.h"
#include "engine/actions/animActions.h"
#include "engine/actions/basicActions.h"
#include "engine/actions/compoundActions.h"
#include "engine/actions/sayTextAction.h"
#include "engine/aiComponent/behaviorComponent/behaviorContainer.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/behaviorExternalInterface.h"
#include "engine/aiComponent/behaviorComponent/behaviors/robotDrivenDialog/behaviorPromptUserForVoiceCommand.h"
#include "engine/aiComponent/behaviorComponent/userIntentComponent.h"
#include "engine/aiComponent/behaviorComponent/userIntentData.h"
#include "util/logging/logging.h"
#include "util/random/randomGenerator.h"

#include <cstdio>
#include <map>
#include <vector>

namespace Anki {
namespace Vector {

namespace {
  const int   kMovesToWin = 10;
  const int   kQuietToEnd = 2;
  const float kMaxGame_s  = 180.f;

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

  float Now_s()
  {
    return BaseStationTimer::getInstance()->GetCurrentTimeInSeconds();
  }
}

BehaviorWallySimonSays::BehaviorWallySimonSays(const Json::Value& config)
: ICozmoBehavior(config)
{
}

void BehaviorWallySimonSays::InitBehavior()
{
  GetBEI().GetBehaviorContainer().FindBehaviorByIDAndDowncast(BEHAVIOR_ID(WallySimonPrompt),
                                                              BEHAVIOR_CLASS(PromptUserForVoiceCommand),
                                                              _prompt);
}

void BehaviorWallySimonSays::GetAllDelegates(std::set<IBehavior*>& delegates) const
{
  if( _prompt != nullptr ) {
    delegates.insert(_prompt.get());
  }
}

void BehaviorWallySimonSays::GetBehaviorOperationModifiers(BehaviorOperationModifiers& modifiers) const
{
  modifiers.wantsToBeActivatedWhenOffTreads = false;
  modifiers.behaviorAlwaysDelegates = false;
}

void BehaviorWallySimonSays::OnBehaviorActivated()
{
  _dVars = DynamicVariables();
  _dVars.start_s = Now_s();
  LOG_WARNING("BehaviorWallySimonSays.Start", "simon says");
  if( _prompt == nullptr || MicMuted() ) {
    End("I can't hear you right now. Let's play later!", "anim_wally_okay_nod_01");
    return;
  }
  // pom-poms out: he loves this game
  DelegateIfInControl(new PlayAnimationAction("anim_wally_simon_ready_01"), [this]() {
    Listen("Yay! You're Simon! Tell me what to do!");
  });
}

IActionRunner* BehaviorWallySimonSays::SayWith(const std::string& line, const std::string& anim)
{
  // he talks and moves at the same time, like Cozmo
  auto* both = new CompoundActionParallel({ new SayTextAction(line), new PlayAnimationAction(anim) });
  return both;
}

const std::string& BehaviorWallySimonSays::Pick(const std::vector<std::string>& names)
{
  return names[(size_t)GetRNG().RandInt((int)names.size())];
}

void BehaviorWallySimonSays::Listen(const std::string& line)
{
  if( Now_s() - _dVars.start_s > kMaxGame_s ) {
    End("That was so much fun! Let's play again soon!", "anim_wally_cheer_nod_01");
    return;
  }
  _prompt->SetPromptString(line);
  if( !_prompt->WantsToBeActivated() ) {
    End("");
    return;
  }
  DelegateIfInControl(_prompt.get(), &BehaviorWallySimonSays::OnHeard);
}

void BehaviorWallySimonSays::OnHeard()
{
  UserIntentComponent& uic = GetBehaviorComp<UserIntentComponent>();
  UserIntent heard;
  if( uic.IsUserIntentPending(USER_INTENT(wally_simon_move), heard) ) {
    uic.DropUserIntent(USER_INTENT(wally_simon_move));
    _dVars.quiet = 0;
    const std::string& level = heard.Get_wally_simon_move().level;
    const size_t colon = level.find(':');
    const bool simonSaid = (level.compare(0, colon, "yes") == 0);
    const std::string move = (colon == std::string::npos) ? level : level.substr(colon + 1);
    LOG_WARNING("BehaviorWallySimonSays.Heard", "%s %s", simonSaid ? "simon says" : "no simon", move.c_str());
    if( simonSaid ) {
      DoMove(move);
    } else {
      Caught(move);
    }
    return;
  }
  if( uic.IsUserIntentPending(USER_INTENT(global_stop)) ) {
    uic.DropUserIntent(USER_INTENT(global_stop));
    End("Okay, game over! Good game!", "anim_wally_okay_nod_01");
    return;
  }
  if( uic.IsAnyUserIntentPending() ) {
    // something else was asked: leave it for the voice commands and stop playing
    LOG_WARNING("BehaviorWallySimonSays.OtherCommand", "ending the game");
    CancelSelf();
    return;
  }
  // nothing he understood (the prompt clears silence and unmatched)
  if( ++_dVars.quiet >= kQuietToEnd ) {
    End("Okay, let's play another time!", "anim_wally_happy_wiggle_02");
    return;
  }
  Listen("Hmm? Tell me what to do!");
}

IActionRunner* BehaviorWallySimonSays::MoveAction(const std::string& move)
{
  // every move is its own little scene (wallyos/tools/gen_simon.py); a few use his other clips
  static const std::map<std::string, std::vector<std::string>> kMoves = {
    { "turn",      { "anim_wally_simon_turn_01" } },
    { "spin",      { "anim_wally_cheer_spin_01" } },
    { "look_up",   { "anim_wally_simon_lookup_01" } },
    { "look_down", { "anim_wally_simon_lookdown_01" } },
    { "arms_up",   { "anim_wally_simon_armsup_01" } },
    { "arms_down", { "anim_wally_simon_armsdown_01" } },
    { "dance",     { "anim_wally_simon_dance_01" } },
    { "sneeze",    { "anim_wally_sneeze_01", "anim_wally_sneeze_02" } },
    { "laugh",     { "anim_wally_simon_gotme_01" } },
    { "yawn",      { "anim_wally_yawn_01", "anim_wally_yawn_02" } },
    { "hello",     { "anim_greeting_hello_01", "anim_greeting_hello_02" } },
    { "nod",       { "anim_wally_okay_nod_01" } },
  };
  const auto it = kMoves.find(move);
  // a move a newer wire-pod knows and he doesn't: a happy nod
  return new PlayAnimationAction(it != kMoves.end() ? Pick(it->second) : std::string("anim_wally_okay_nod_01"));
}

void BehaviorWallySimonSays::DoMove(const std::string& move)
{
  DelegateIfInControl(MoveAction(move), [this]() {
    ++_dVars.good;
    if( _dVars.good >= kMovesToWin ) {
      DelegateIfInControl(new PlayAnimationAction("anim_wally_simon_champion_01"), [this]() {
        End("Ten in a row! I'm the Simon says champion!", "anim_wally_tuneup_proud_01");
      });
      return;
    }
    // proud of every move: a wiggle, a giggle or a little victory dance, then the next one
    static const std::vector<std::string> kProud = {
      "anim_wally_simon_tada_01", "anim_wally_simon_tada_02", "anim_wally_simon_tada_01", "anim_wally_simon_tada_02",
      "anim_wally_happy_wiggle_01", "anim_wally_happy_wiggle_02", "anim_wally_proud_01" };
    DelegateIfInControl(new PlayAnimationAction(Pick(kProud)), [this]() {
      static const std::vector<std::string> kNext = { "Ta-da! What's next?", "Easy peasy! Next!", "I did it! Again!",
                                                      "Woohoo! What now?", "Yay! Give me another!" };
      Listen(Pick(kNext));
    });
  });
}

void BehaviorWallySimonSays::Caught(const std::string& move)
{
  // he starts, freezes, glances around, sneaks back and blushes (gen_simon.py), then owns up with a giggle
  static const std::vector<std::string> kOops = { "anim_wally_simon_oops_01", "anim_wally_simon_oops_02" };
  DelegateIfInControl(new PlayAnimationAction(Pick(kOops)), [this]() {
    DelegateIfInControl(SayWith("Oops! You didn't say Simon says!", "anim_wally_okay_nod_01"), [this]() {
      std::string line = "Hee hee, you got me!";
      if( _dVars.good == 1 ) {
        line += " I did one move right.";
      } else if( _dVars.good > 1 ) {
        line += " I did " + std::to_string(_dVars.good) + " moves right!";
      }
      End(line, "anim_wally_simon_gotme_01");
    });
  });
}

void BehaviorWallySimonSays::End(const std::string& line, const std::string& anim)
{
  LOG_WARNING("BehaviorWallySimonSays.End", "%d good", _dVars.good);
  if( line.empty() ) {
    CancelSelf();
    return;
  }
  DelegateIfInControl(SayWith(line, anim.empty() ? "anim_wally_happy_wiggle_01" : anim), [this]() { CancelSelf(); });
}

void BehaviorWallySimonSays::OnBehaviorDeactivated()
{
  _dVars = DynamicVariables();
}

} // namespace Vector
} // namespace Anki
