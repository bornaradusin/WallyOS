/**
 * File: wallySleepMode.h
 *
 * Description: WallyOS. The setting "deep_sleep" from wire-pod, kept in persistent/wally/deep_sleep:
 *              - off:   he sleeps as always
 *              - sleep: he sleeps when, where and as long as always, but sounds, light and touch don't wake him and he
 *                       doesn't stir (BehaviorSleepCycle, BehaviorSleeping)
 *              - on:    asleep until it is switched off (BehaviorWallyDeepSleep)
 *              See docs/wirepod-interface.md. Engine main thread only.
 **/

#ifndef __Engine_Behaviors_WallySleepMode_H__
#define __Engine_Behaviors_WallySleepMode_H__

#include <string>

namespace Anki {
namespace Vector {
namespace WallySleepMode {

enum class Mode { Off, Sleep, On };

Mode Get();

// "off", "sleep" or "on": false if it is anything else (nothing changes)
bool Set(const std::string& value);

// true once after it was switched to "on" (not after a restart)
bool TakeSwitchedOn();

// mode "sleep": he gets up at one of his own look-arounds by day once he has slept this long. Without it only a
// sound, light, touch or a face would end a long sleep (4 h awake make him sleepy for 20 h).
bool SleptEnough(float asleep_s, bool isNight);

} // namespace WallySleepMode
} // namespace Vector
} // namespace Anki

#endif
