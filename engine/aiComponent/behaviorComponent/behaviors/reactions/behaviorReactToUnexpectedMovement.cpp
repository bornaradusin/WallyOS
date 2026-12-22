/**
 * File: behaviorReactToUnexpectedMovement.cpp
 *
 * Author: Al Chaussee
 * Created: 7/11/2016
 *
 * Description: Behavior for reacting to unexpected movement like being spun while moving
 *
 * Copyright: Anki, Inc. 2016
 *
 * WallyOS: gentler escapes and keeping out of the stuck spot, from gdh / 1.6-claude (MR 2), used with thanks.
 *
 **/

#include "engine/aiComponent/behaviorComponent/behaviorContainer.h"
#include "engine/aiComponent/behaviorComponent/behaviors/reactions/behaviorReactToUnexpectedMovement.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/beiRobotInfo.h"
#include "engine/actions/animActions.h"
#include "engine/actions/basicActions.h"
#include "engine/aiComponent/aiComponent.h"
#include "engine/components/movementComponent.h"
#include "engine/robot.h"
#include "engine/navMap/mapComponent.h"
#include "anki/cozmo/shared/cozmoEngineConfig.h"
#include "coretech/common/engine/math/polygon.h"
#include "engine/robotManager.h"
#include "engine/moodSystem/moodManager.h"
#include "util/helpers/templateHelpers.h"

#include "coretech/common/engine/utils/timer.h"
#include "util/logging/logging.h"

#define LOG_CHANNEL    "BehaviorReactToUnexpectedMovement"

namespace Anki {
namespace Vector {

namespace {
  // Enables the escape manoeuvres (otherwise: just play the reaction animation)
  const char* kEnableEscapeAttemptsKey = "enableEscapeAttempts";
  // Getting stuck again within this time / yaw of the last episode resumes the escalation
  const char* kResumeWindowKey = "resumeWindow_sec";
  const char* kResumeAngleWindowKey = "resumeAngleWindow_deg";
  const char* kEscapeRoundsKey = "escapeRounds";
  // Always lock treads during the reaction animation (its body track jolts the treads)
  const char* kLockTreadsDuringAnimKey = "lockTreadsDuringAnim";
  // Mark the stuck spot as an obstacle for this long so the robot plans around it
  const char* kKeepOutDurationKey = "keepOutDuration_sec";

  // Keep-out zone, in the robot's frame, on the side it got stuck: a bit wider than the
  // robot and a few cm deep, starting just past its bounding box.
  const float kKeepOutGap_mm = 5.f;
  const float kKeepOutDepth_mm = 60.f;
  const float kKeepOutHalfWidth_mm = 50.f;

  // ID of behavior to delegate to once every escape manoeuvre has failed.
  const BehaviorID kAskForHelpBehaviorID = BEHAVIOR_ID(AskForHelp);

  // Probe: a short point turn. Being unable to turn is what triggers this behavior, so if
  // the gyro sees the robot turn now, it's free.
  const float kProbeWheelSpeed_mmps = 60.f;
  const float kProbeDuration_sec = 0.5f;
  const float kProbeMinTurn_rad = DEG_TO_RAD(8.f);

  const float kWheelAccel_mmps2 = 400.f;
  const size_t kNumEscapeMoves = 6;
  const float kMaxEscapeSpeed_mmps = 220.f;
  const float kStopAccel_mmps2 = 1000.f;

  // Drive each tread at a fixed speed for a fixed time, then stop. Stops the wheels
  // however it ends (finished, cancelled, behavior interrupted).
  class DriveWheelsForTimeAction : public IAction
  {
  public:
    DriveWheelsForTimeAction(f32 left_mmps, f32 right_mmps, f32 duration_sec)
    : IAction("DriveWheelsForTime", RobotActionType::DRIVE_STRAIGHT, (u8)AnimTrackFlag::BODY_TRACK)
    , _left_mmps(left_mmps), _right_mmps(right_mmps), _duration_sec(duration_sec) {}

    virtual ~DriveWheelsForTimeAction() { Stop(); }

    virtual f32 GetTimeoutInSeconds() const override { return _duration_sec + 2.f; }

  protected:
    virtual ActionResult Init() override
    {
      _end_sec = BaseStationTimer::getInstance()->GetCurrentTimeInSeconds() + _duration_sec;
      _driving = true;
      const Result res = GetRobot().GetMoveComponent().DriveWheels(_left_mmps, _right_mmps,
                                                                   kWheelAccel_mmps2, kWheelAccel_mmps2);
      return (res == RESULT_OK) ? ActionResult::SUCCESS : ActionResult::ABORT;
    }

    virtual ActionResult CheckIfDone() override
    {
      if (BaseStationTimer::getInstance()->GetCurrentTimeInSeconds() < _end_sec) {
        return ActionResult::RUNNING;
      }
      Stop();
      return ActionResult::SUCCESS;
    }

  private:
    void Stop()
    {
      if (_driving && HasRobot()) {
        GetRobot().GetMoveComponent().DriveWheels(0.f, 0.f, kStopAccel_mmps2, kStopAccel_mmps2);
      }
      _driving = false;
    }

    const f32 _left_mmps, _right_mmps, _duration_sec;
    f32 _end_sec = 0.f;
    bool _driving = false;
  };

  // Shorthands for building manoeuvres. Positive turn = left (CCW).
  IActionRunner* Wheels(f32 left_mmps, f32 right_mmps, f32 sec) { return new DriveWheelsForTimeAction(left_mmps, right_mmps, sec); }
  IActionRunner* Straight(f32 speed_mmps, f32 sec) { return Wheels(speed_mmps, speed_mmps, sec); }
  IActionRunner* Spin(f32 speed_mmps, f32 sec) { return Wheels(-speed_mmps, speed_mmps, sec); }
  IActionRunner* Pause(f32 sec) { return new WaitAction(sec); }
  IActionRunner* Lift(MoveLiftToHeightAction::Preset preset) { return new MoveLiftToHeightAction(preset); }
}

void BehaviorReactToUnexpectedMovement::GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const
{
  const char* list[] = {
    kEnableEscapeAttemptsKey,
    kResumeWindowKey,
    kResumeAngleWindowKey,
    kEscapeRoundsKey,
    kLockTreadsDuringAnimKey,
    kKeepOutDurationKey
  };
  expectedKeys.insert( std::begin(list), std::end(list) );
}

BehaviorReactToUnexpectedMovement::InstanceConfig::InstanceConfig(const Json::Value& config, const std::string& debugName)
{
  JsonTools::GetValueOptional(config, kEnableEscapeAttemptsKey, enableEscapeAttempts);
  if (enableEscapeAttempts) {
    resumeWindow_sec = JsonTools::ParseFloat(config, kResumeWindowKey, debugName);
    resumeAngleWindow_rad = std::fabs(DEG_TO_RAD(JsonTools::ParseFloat(config, kResumeAngleWindowKey, debugName)));
    JsonTools::GetValueOptional(config, kEscapeRoundsKey, escapeRounds);
    escapeRounds = std::max(1, escapeRounds);
  }
  JsonTools::GetValueOptional(config, kLockTreadsDuringAnimKey, lockTreadsDuringAnim);
  JsonTools::GetValueOptional(config, kKeepOutDurationKey, keepOutDuration_sec);
}

BehaviorReactToUnexpectedMovement::BehaviorReactToUnexpectedMovement(const Json::Value& config)
: ICozmoBehavior(config)
{
  const std::string& debugName = "Behavior" + GetDebugLabel() + ".LoadConfig";
  _iConfig = InstanceConfig(config, debugName);
}

void BehaviorReactToUnexpectedMovement::GetAllDelegates(std::set<IBehavior*>& delegates) const
{
  if (_iConfig.askForHelpBehavior != nullptr) {
    delegates.insert(_iConfig.askForHelpBehavior.get());
  }
}

void BehaviorReactToUnexpectedMovement::InitBehavior()
{
  const auto& BC = GetBEI().GetBehaviorContainer();
  _iConfig.askForHelpBehavior = BC.FindBehaviorByID(kAskForHelpBehaviorID);
  ANKI_VERIFY(_iConfig.askForHelpBehavior != nullptr,
              "BehaviorReactToUnexpectedMovement.InitBehavior.AskForHelpBehaviorNotFound",
              "Behavior %s not found",
              BehaviorIDToString(kAskForHelpBehaviorID));
}

void BehaviorReactToUnexpectedMovement::OnBehaviorActivated()
{
  const auto persistent = _dVars.persistent;
  _dVars = DynamicVariables();
  _dVars.persistent = persistent;

  if(GetBEI().HasMoodManager()){
    auto& moodManager = GetBEI().GetMoodManager();
    // Make robot more frustrated if he keeps running into things/being turned
    moodManager.TriggerEmotionEvent("ReactToUnexpectedMovement",
                                    MoodManager::GetCurrentTimeInSeconds());
  }

  const auto& movement = GetBEI().GetMovementComponent();
  const auto side = movement.GetUnexpectedMovementSide();

  // Lock the treads if the unexpected movement is behind us so we don't drive backward
  // and delete the created obstacle, or if we've been asked to always lock them (the
  // reaction animation jolts the treads at full speed, which doesn't help).
  const bool lockTreads = _iConfig.lockTreadsDuringAnim || (side == UnexpectedMovementSide::BACK);
  const u8 tracksToLock = Util::EnumToUnderlying(lockTreads ? AnimTrackFlag::BODY_TRACK : AnimTrackFlag::NO_TRACKS);
  auto* reaction = new TriggerLiftSafeAnimationAction(AnimationTrigger::ReactToUnexpectedMovement,
                                                      1, true, tracksToLock);
  if (!_iConfig.enableEscapeAttempts) {
    DelegateIfInControl(reaction);
    return;
  }

  // Work out which way is "away". Obstacle on the right: turn left, and vice versa.
  // Front/back/unknown: pick a side at random so repeated episodes try both ways.
  auto& rng = GetBEI().GetRNG();
  switch (side) {
    case UnexpectedMovementSide::RIGHT: _dVars.awaySign =  1.f; break;
    case UnexpectedMovementSide::LEFT:  _dVars.awaySign = -1.f; break;
    default: _dVars.awaySign = (rng.RandDbl() < 0.5) ? 1.f : -1.f; break;
  }
  _dVars.backOffSign = (side == UnexpectedMovementSide::BACK) ? 1.f : -1.f;

  // Mark the spot so the robot doesn't drive straight back into it once free.
  if (_iConfig.keepOutDuration_sec > 0.f) {
    AddKeepOutZone(side);
  }

  // Resume the escalation if this is the same place we were recently stuck in.
  const float now_sec = BaseStationTimer::getInstance()->GetCurrentTimeInSeconds();
  const Radians yaw = GetBEI().GetRobotInfo().GetPose().GetRotation().GetAngleAroundZaxis();
  auto& p = _dVars.persistent;
  const bool sameEpisode = (p.lastEpisodeTime_sec > 0.f) &&
                           (now_sec - p.lastEpisodeTime_sec < _iConfig.resumeWindow_sec) &&
                           yaw.IsNear(p.lastEpisodeYaw_rad, _iConfig.resumeAngleWindow_rad);
  if (!sameEpisode) {
    p.nextAttempt = 0;
  }
  p.lastEpisodeTime_sec = now_sec;
  p.lastEpisodeYaw_rad = yaw;

  LOG_WARNING("BehaviorReactToUnexpectedMovement.OnBehaviorActivated",
           "Stuck (side %s). %s escape attempt %zu of %zu, steering %s",
           EnumToString(side), sameEpisode ? "Resuming at" : "Starting with",
           p.nextAttempt + 1, NumEscapeAttempts(), _dVars.awaySign > 0.f ? "left" : "right");

  // React only at the start of an episode; when resuming, get straight on with it.
  if (p.nextAttempt == 0) {
    const bool delegated = DelegateIfInControl(reaction, [this](ActionResult res) {
      LOG_WARNING("BehaviorReactToUnexpectedMovement.ReactionDone", "Reaction animation result %s",
                  EnumToString(res));
      TransitionToEscapeAttempt();
    });
    if (!delegated) {
      LOG_WARNING("BehaviorReactToUnexpectedMovement.ReactionNotDelegated", "Not in control; skipping reaction");
      TransitionToEscapeAttempt();
    }
  } else {
    delete reaction;
    TransitionToEscapeAttempt();
  }
}

void BehaviorReactToUnexpectedMovement::OnBehaviorDeactivated()
{
  LOG_WARNING("BehaviorReactToUnexpectedMovement.OnBehaviorDeactivated",
              "Stopped with next escape %zu", _dVars.persistent.nextAttempt + 1);
  // Remember when this episode ended so a quick re-stuck resumes the escalation.
  _dVars.persistent.lastEpisodeTime_sec = BaseStationTimer::getInstance()->GetCurrentTimeInSeconds();
}

void BehaviorReactToUnexpectedMovement::AddKeepOutZone(UnexpectedMovementSide side)
{
  // Corners in the robot's frame (x forward, y left), then into the world origin.
  const float front = ROBOT_BOUNDING_X_FRONT + kKeepOutGap_mm;
  const float back  = ROBOT_BOUNDING_X_FRONT - ROBOT_BOUNDING_X - kKeepOutGap_mm;
  const float halfY = 0.5f * ROBOT_BOUNDING_Y + kKeepOutGap_mm;
  const float w = kKeepOutHalfWidth_mm, d = kKeepOutDepth_mm;
  std::vector<Point2f> corners;
  switch (side) {
    case UnexpectedMovementSide::BACK:  corners = {{back, -w}, {back, w}, {back - d, w}, {back - d, -w}}; break;
    case UnexpectedMovementSide::LEFT:  corners = {{-w, halfY}, {w, halfY}, {w, halfY + d}, {-w, halfY + d}}; break;
    case UnexpectedMovementSide::RIGHT: corners = {{-w, -halfY}, {w, -halfY}, {w, -halfY - d}, {-w, -halfY - d}}; break;
    default:                            corners = {{front, -w}, {front, w}, {front + d, w}, {front + d, -w}}; break;
  }
  const Pose3d robotWrtOrigin = GetBEI().GetRobotInfo().GetPose().GetWithRespectToRoot();
  Poly2f poly;
  for (const auto& c : corners) {
    const Point3f p = robotWrtOrigin * Point3f(c.x(), c.y(), 0.f);
    poly.push_back(Point2f(p.x(), p.y()));
  }
  GetBEI().GetMapComponent().AddKeepOutZone(poly, _iConfig.keepOutDuration_sec);
}

size_t BehaviorReactToUnexpectedMovement::NumEscapeAttempts() const
{
  return kNumEscapeMoves * (size_t)_iConfig.escapeRounds;
}

IActionRunner* BehaviorReactToUnexpectedMovement::CreateEscapeAction(size_t index) const
{
  if (index >= NumEscapeAttempts()) {
    return nullptr;
  }
  using Preset = MoveLiftToHeightAction::Preset;
  const size_t move = index % kNumEscapeMoves;
  const size_t round = index / kNumEscapeMoves;
  // Each round through the moves is faster and wiggles more.
  const float k = 1.f + 0.35f * (float)round;
  const int extraWiggles = (int)round;
  const float a = _dVars.awaySign;     // +1 turn left, -1 turn right
  const float b = _dVars.backOffSign;  // -1 reverse, +1 forward
  auto v = [k](float speed_mmps) {     // scaled speed, keeping the sign, capped at max
    return std::copysign(std::min(std::fabs(speed_mmps) * k, kMaxEscapeSpeed_mmps), speed_mmps);
  };

  auto* seq = new CompoundActionSequential();
  // Quick on-the-spot wiggle: twists the treads against whatever they're caught on.
  auto wiggle = [&](int n, float speed_mmps, float sec) {
    for (int i = 0; i < n; ++i) {
      seq->AddAction(Spin( v(speed_mmps), sec));
      seq->AddAction(Spin(-v(speed_mmps), sec));
    }
  };
  // Shuffle: alternate single treads a little at a time (walks the robot sideways-ish).
  auto shuffle = [&](int n, float speed_mmps, float sec) {
    for (int i = 0; i < n; ++i) {
      seq->AddAction(Wheels(v(b * speed_mmps), 0.f, sec));
      seq->AddAction(Wheels(0.f, v(b * speed_mmps), sec));
    }
  };

  switch (move) {
    case 0:
      // Wiggle loose, ease back off it, turn away.
      wiggle(3 + extraWiggles, 90.f, 0.15f);
      seq->AddAction(Straight(v(b * 50.f), 0.6f));
      seq->AddAction(Pause(0.2f));
      seq->AddAction(Spin(v(a * 60.f), 0.6f));
      break;

    case 1:
      // Lift caught on something (typically the lip of a wall)? Raise it clear, back off,
      // wiggle, back off again, then lower it.
      seq->AddAction(Lift(Preset::CARRY));
      seq->AddAction(Straight(v(b * 60.f), 0.4f));
      wiggle(4 + extraWiggles, 120.f, 0.15f);
      seq->AddAction(Straight(v(b * 100.f), 0.5f));
      seq->AddAction(Lift(Preset::LOW_DOCK));
      break;

    case 2:
      // Wedged alongside something (typically down the side of a charger base, or reversed
      // onto it)? Shuffle out one tread at a time, wiggle, shuffle again.
      shuffle(3 + extraWiggles, 90.f, 0.35f);
      wiggle(2, 100.f, 0.15f);
      shuffle(2, 90.f, 0.35f);
      seq->AddAction(Spin(v(a * 60.f), 0.5f));
      break;

    case 3:
      // Rock back and forth with wiggles in between, then back off and turn the other way
      // (in a corner, "away" may be the wrong way).
      for (int i = 0; i < 3 + extraWiggles; ++i) {
        seq->AddAction(Straight(v(b * 80.f), 0.25f));
        seq->AddAction(Straight(v(-b * 50.f), 0.15f));
        wiggle(1, 110.f, 0.12f);
      }
      seq->AddAction(Straight(v(b * 60.f), 0.4f));
      seq->AddAction(Spin(v(-a * 60.f), 0.6f));
      break;

    case 4:
      // Riding up on something (a charger base, the cube)? Lift down, wiggle-shuffle off it,
      // firmer back-off, big turn.
      seq->AddAction(Lift(Preset::LOW_DOCK));
      wiggle(2 + extraWiggles, 120.f, 0.15f);
      shuffle(2, 120.f, 0.3f);
      seq->AddAction(Straight(v(b * 150.f), 0.5f));
      seq->AddAction(Spin(v(a * 90.f), 0.8f));
      seq->AddAction(Straight(v(b * 80.f), 0.4f));
      break;

    default:
      // Hard pushes away, alternating which tread leads, with wiggles between.
      seq->AddAction(Straight(v(b * 180.f), 0.3f));
      seq->AddAction(Pause(0.3f));
      wiggle(2 + extraWiggles, 150.f, 0.12f);
      seq->AddAction(Wheels(v(b * 200.f), v(b * 110.f), 0.35f));
      wiggle(2, 150.f, 0.12f);
      seq->AddAction(Wheels(v(b * 110.f), v(b * 200.f), 0.35f));
      break;
  }
  return seq;
}

void BehaviorReactToUnexpectedMovement::TransitionToEscapeAttempt()
{
  auto& p = _dVars.persistent;
  IActionRunner* action = CreateEscapeAction(p.nextAttempt);
  if (action == nullptr) {
    TransitionToAskForHelp();
    return;
  }
  LOG_WARNING("BehaviorReactToUnexpectedMovement.EscapeAttempt", "Trying escape %zu of %zu (move %zu, round %zu)",
           p.nextAttempt + 1, NumEscapeAttempts(), p.nextAttempt % kNumEscapeMoves + 1,
           p.nextAttempt / kNumEscapeMoves + 1);
  ++p.nextAttempt;
  DelegateIfInControl(action, &BehaviorReactToUnexpectedMovement::TransitionToProbe);
}

void BehaviorReactToUnexpectedMovement::TransitionToProbe()
{
  _dVars.yawAtProbeStart_rad = GetBEI().GetRobotInfo().GetPose().GetRotation().GetAngleAroundZaxis();
  // Turn away (the direction most likely to be clear).
  const float s = _dVars.awaySign * kProbeWheelSpeed_mmps;
  DelegateIfInControl(Spin(s, kProbeDuration_sec), &BehaviorReactToUnexpectedMovement::OnProbeFinished);
}

void BehaviorReactToUnexpectedMovement::OnProbeFinished()
{
  const Radians yaw = GetBEI().GetRobotInfo().GetPose().GetRotation().GetAngleAroundZaxis();
  const float turned_rad = std::fabs((yaw - _dVars.yawAtProbeStart_rad).ToFloat());
  const bool free = turned_rad > kProbeMinTurn_rad;
  LOG_WARNING("BehaviorReactToUnexpectedMovement.Probe", "After escape %zu: turned %.1f deg -> %s",
           _dVars.persistent.nextAttempt, RAD_TO_DEG(turned_rad), free ? "free" : "still stuck");
  if (free) {
    // Done. If we get stuck again right here soon, the next episode resumes from here.
    return;
  }
  TransitionToEscapeAttempt();
}

void BehaviorReactToUnexpectedMovement::TransitionToAskForHelp()
{
  LOG_WARNING("BehaviorReactToUnexpectedMovement.TransitionToAskForHelp",
           "All %zu escape attempts failed, delegating to %s", NumEscapeAttempts(),
           _iConfig.askForHelpBehavior ? _iConfig.askForHelpBehavior->GetDebugLabel().c_str() : "(none)");
  _dVars.persistent.nextAttempt = 0;
  if (_iConfig.askForHelpBehavior && _iConfig.askForHelpBehavior->WantsToBeActivated()) {
    DelegateIfInControl(_iConfig.askForHelpBehavior.get());
  }
}

}
}
