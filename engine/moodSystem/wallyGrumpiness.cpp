/**
 * File: wallyGrumpiness.cpp
 *
 * Description: WallyOS. See the header.
 *
 **/

#include "engine/moodSystem/wallyGrumpiness.h"

#include "clad/types/emotionTypes.h"
#include "clad/types/imageTypes.h"
#include "coretech/common/engine/utils/timer.h"
#include "engine/components/battery/batteryComponent.h"
#include "engine/components/mics/micComponent.h"
#include "engine/components/sensors/touchSensorComponent.h"
#include "engine/components/visionComponent.h"
#include "engine/faceWorld.h"
#include "engine/moodSystem/moodManager.h"
#include "engine/robot.h"
#include "util/logging/logging.h"

#include <cmath>

namespace Anki {
namespace Vector {
namespace WallyGrumpiness {

namespace {
  const float kIgnoredAfter_s      = 2700.0f;  // 45 min without a face, a touch or a word
  const float kTouchGap_s          = 10.0f;    // a quick touch counts once per 10 s
  const float kFaceGap_s           = 300.0f;   // seeing someone cheers him up at most every 5 min
  const float kGrumpyAt            = 0.3f;
  const float kMaxGrumpyStretch_s  = 1200.0f;  // never grumpy for more than 20 min in a row
  const float kLogStep             = 0.1f;

  std::string sReason = "start";
  bool  sReasonFresh     = false;
  float sLastAttention_s = -1.0f;
  float sLastIgnored_s   = -1.0f;
  float sLastTouchEvent_s = -100.0f;
  float sLastFaceEvent_s  = -1000.0f;
  float sGrumpySince_s   = -1.0f;
  float sLastVoice_s     = -1.0f;
  float sLoggedLevel     = 0.0f;
  bool  sWasPressed      = false;

  void Trigger(Robot& robot, const char* eventName, float now)
  {
    robot.GetMoodManager().TriggerEmotionEvent(eventName, now);
  }
}

void NoteEvent(const std::string& eventName)
{
  sReason = eventName;
  sReasonFresh = true;
}

void Tick(Robot& robot, bool asleep, bool night)
{
  const float now = BaseStationTimer::getInstance()->GetCurrentTimeInSeconds();
  auto& mood = robot.GetMoodManager();
  if( sLastAttention_s < 0.0f ) {
    sLastAttention_s = now;
  }

  // attention: a touch, a word, a face
  const bool pressed = robot.GetTouchSensorComponent().GetIsPressed();
  if( pressed ) {
    sLastAttention_s = now;
    if( !sWasPressed && (now - sLastTouchEvent_s >= kTouchGap_s) ) {
      sLastTouchEvent_s = now;
      Trigger(robot, "WallyTouched", now);
    }
  }
  sWasPressed = pressed;

  const float lastVoice = robot.GetMicComponent().GetLastVoiceCommandTime();
  if( (lastVoice >= 0.0f) && (lastVoice != sLastVoice_s) ) {
    sLastVoice_s = lastVoice;
    sLastAttention_s = now;
  }

  const RobotTimeStamp_t lastImage = robot.GetLastImageTimeStamp();
  const RobotTimeStamp_t since = (lastImage > 2000) ? (lastImage - 2000) : 0;
  if( (lastImage > 0) && robot.GetFaceWorld().HasAnyFaces(since) ) {
    sLastAttention_s = now;
    if( (mood.GetEmotionValue(EmotionType::Grumpy) > 0.05f) && (now - sLastFaceEvent_s >= kFaceGap_s) ) {
      sLastFaceEvent_s = now;
      Trigger(robot, "WallySawFace", now);
    }
  }

  // ignored for a long stretch while awake in the daytime (with the lights on, battery fine)
  const bool dark = robot.GetVisionComponent().GetLastIlluminationState() == IlluminationState::Darkened;
  const bool canSulk = !asleep && !night && !dark && !robot.GetBatteryComponent().IsBatteryLow();
  if( !canSulk ) {
    // the clock only runs while he could notice being ignored
    sLastAttention_s = std::max(sLastAttention_s, now - kIgnoredAfter_s / 2.0f);
  }
  else if( (now - sLastAttention_s >= kIgnoredAfter_s) &&
           ((sLastIgnored_s < 0.0f) || (now - sLastIgnored_s >= kIgnoredAfter_s)) ) {
    sLastIgnored_s = now;
    Trigger(robot, "WallyIgnored", now);
  }

  // a grumpy stretch lasts 20 min at most
  float level = mood.GetEmotionValue(EmotionType::Grumpy);
  if( level >= kGrumpyAt ) {
    if( sGrumpySince_s < 0.0f ) {
      sGrumpySince_s = now;
    }
    else if( now - sGrumpySince_s >= kMaxGrumpyStretch_s ) {
      mood.SetEmotion(EmotionType::Grumpy, 0.0f, "WallyGrumpyCap");
      sReason = "20 min cap";
      sReasonFresh = true;
      sGrumpySince_s = -1.0f;
      level = 0.0f;
    }
  }
  else {
    sGrumpySince_s = -1.0f;
  }

  if( std::fabs(level - sLoggedLevel) >= kLogStep || ((level == 0.0f) && (sLoggedLevel != 0.0f)) ) {
    sLoggedLevel = level;
    // a warning so it reaches /var/log/messages on the robot (info lines don't)
    PRINT_NAMED_WARNING("WallyMood.Grumpy", "level=%.2f reason=%s", level, sReasonFresh ? sReason.c_str() : "decay");
    sReasonFresh = false;
  }
}

} // namespace WallyGrumpiness
} // namespace Vector
} // namespace Anki
