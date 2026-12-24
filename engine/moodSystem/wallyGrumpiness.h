/**
 * File: wallyGrumpiness.h
 *
 * Description: WallyOS. A gentle grumpy mood on top of the emotion system: the Grumpy emotion (0..1, see
 *              mood_config.json and the emotion events) rises when he's ignored for a long time or handled
 *              roughly and falls when he's petted, talked to or played with. This ticker adds what has no
 *              emotion event of its own (being ignored, a quick touch, seeing someone), caps a grumpy stretch
 *              at 20 minutes and logs every change ("WallyMood.Grumpy level=.. reason=..").
 *
 **/

#ifndef __Engine_MoodSystem_WallyGrumpiness_H__
#define __Engine_MoodSystem_WallyGrumpiness_H__

#include <string>

namespace Anki {
namespace Vector {

class Robot;

namespace WallyGrumpiness {

  // called by MoodManager for every emotion event that changes Grumpy (used as the "reason" in the log)
  void NoteEvent(const std::string& eventName);

  // called about once a second (SleepTracker)
  void Tick(Robot& robot, bool asleep, bool night);

}

} // namespace Vector
} // namespace Anki

#endif
