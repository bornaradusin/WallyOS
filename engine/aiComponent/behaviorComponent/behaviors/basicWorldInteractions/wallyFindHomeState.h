/**
 * File: wallyFindHomeState.h
 *
 * Description: WallyOS. What the charger search has done since he was last on the charger, picked up or
 *              touched: how often FindHome gave up, when the search started and whether he already asked for
 *              help. Written by BehaviorFindHome / BehaviorRequestToGoHome, read by ConditionFindHomeGaveUp,
 *              so a low battery off the charger ends in a request for help and sleep instead of an endless
 *              search.
 *
 **/

#ifndef __Engine_Behaviors_WallyFindHomeState_H__
#define __Engine_Behaviors_WallyFindHomeState_H__

#include "util/logging/logging.h"

namespace Anki {
namespace Vector {

struct WallyFindHomeState
{
  int   numGiveUps     = 0;
  float firstSearch_s  = -1.0f;   // < 0: no search since the last reset
  float lastActivity_s = -1.0f;
  float gaveUpAt_s     = -1.0f;   // when the condition first saw that he gave up
  bool  helpAsked      = false;

  static WallyFindHomeState& Get() {
    static WallyFindHomeState s;
    return s;
  }

  bool Active() const { return firstSearch_s >= 0.0f; }

  void Reset(const char* why) {
    if( Active() ) {
      PRINT_NAMED_WARNING("WallyFindHome.Reset", "%s (give-ups %d, asked %d)", why, numGiveUps, helpAsked);
    }
    *this = WallyFindHomeState();
  }

  void NoteSearchStarted(float now_s) {
    if( !Active() ) {
      firstSearch_s = now_s;
    }
    lastActivity_s = now_s;
  }

  void NoteGaveUp(float now_s) {
    NoteSearchStarted(now_s);
    ++numGiveUps;
    PRINT_NAMED_WARNING("WallyFindHome.GaveUp", "charger search gave up %d time(s), searching for %.0f s",
                        numGiveUps, now_s - firstSearch_s);
  }

  void NoteHelpAsked() {
    if( Active() && !helpAsked ) {
      helpAsked = true;
      PRINT_NAMED_WARNING("WallyFindHome.HelpAsked", "asked for help after %d give-up(s)", numGiveUps);
    }
  }
};

} // namespace Vector
} // namespace Anki

#endif
