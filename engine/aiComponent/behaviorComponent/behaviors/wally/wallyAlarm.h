/**
 * File: wallyAlarm.h
 *
 * Description: WallyOS. The one backup alarm kept on the robot (setting "alarm" from wire-pod, "none" or
 *              "<unix time>;<volume 1-5>;<max seconds>"). wire-pod rings the alarm itself and then sends the next one;
 *              if this one is still stored 20 s after its time, wire-pod did not ring it and he rings by himself
 *              (BehaviorWallyAlarm). Kept in persistent/wally/alarm, so it survives a restart. An alarm whose time
 *              is more than its max seconds ago is dropped. See docs/wirepod-interface.md.
 *              Engine main thread only.
 **/

#ifndef __Engine_Behaviors_WallyAlarm_H__
#define __Engine_Behaviors_WallyAlarm_H__

#include <string>

namespace Anki {
namespace Vector {
namespace WallyAlarm {

// a new value from wire-pod: false if it is not valid (nothing changes). "none" or another time stops the ringing.
bool Set(const std::string& value);

// true if he should ring now (called every tick; also drops an alarm that is too old)
bool ShouldRing();

// he starts / stops ringing without the alarm being over (the report says "ringing" in between)
void SetRinging(bool ringing);

// false once the alarm was stopped by a new value from wire-pod, or has rung for its max seconds
bool KeepRinging();

// stopped by touch or by his wake word: the alarm is over
void Finish(const char* reason);

// 1 (low) to 5 (high)
int Volume();

} // namespace WallyAlarm
} // namespace Vector
} // namespace Anki

#endif
