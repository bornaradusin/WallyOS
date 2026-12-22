/**
 * File: behaviorReactToUnexpectedMovement.h
 *
 * Author: Al Chaussee
 * Created: 7/11/2016
 *
 * Description: Behavior for reacting to unexpected movement like being spun while moving
 *
 * Copyright: Anki, Inc. 2016
 *
 **/

#ifndef __Cozmo_Basestation_Behaviors_BehaviorReactToUnexpectedMovement_H__
#define __Cozmo_Basestation_Behaviors_BehaviorReactToUnexpectedMovement_H__

#include "engine/aiComponent/behaviorComponent/behaviors/iCozmoBehavior.h"
#include "clad/robotInterface/messageRobotToEngine.h"
#include "clad/types/unexpectedMovementTypes.h"
#include "util/signals/simpleSignal_fwd.h"

namespace Anki {
namespace Vector {
  
class BehaviorReactToUnexpectedMovement : public ICozmoBehavior
{
private:
  friend class BehaviorFactory;
  BehaviorReactToUnexpectedMovement(const Json::Value& config);

  // When escape attempts are enabled, the robot works through a list of increasingly
  // determined escape manoeuvres (back off, rock, one-tread swings, lift-up wiggle, ...),
  // steering away from the side the obstruction was detected on. After each one it
  // checks whether it can turn again (being unable to turn is what triggers this
  // behavior). If it gets stuck again soon in the same place, it resumes from the next
  // manoeuvre instead of starting gently again. When all have failed it asks for help.
  void TransitionToEscapeAttempt();
  void TransitionToProbe();
  void OnProbeFinished();
  void TransitionToAskForHelp();
  void AddKeepOutZone(UnexpectedMovementSide side);

  // Build escape manoeuvre number `index` (0-based). Returns nullptr past the last one.
  IActionRunner* CreateEscapeAction(size_t index) const;
  size_t NumEscapeAttempts() const;

  struct InstanceConfig {
    InstanceConfig() = default;
    InstanceConfig(const Json::Value& config, const std::string& debugName);

    bool enableEscapeAttempts = false;

    // Getting stuck again within this time and yaw of the last episode resumes the
    // escalation where it left off.
    float resumeWindow_sec = 0.f;
    Radians resumeAngleWindow_rad = Radians(0.f);
    // How many times to go through the whole set of escapes (faster each round) before
    // asking for help.
    int escapeRounds = 1;

    ICozmoBehaviorPtr askForHelpBehavior;

    bool lockTreadsDuringAnim = false;
    float keepOutDuration_sec = 0.f;
  };

  struct DynamicVariables {
    DynamicVariables() {};

    // Which way to steer away from the obstruction: +1 = turn left (CCW), -1 = right.
    float awaySign = 1.f;
    // Which way to drive to back off it: -1 = reverse, +1 = forward.
    float backOffSign = -1.f;

    Radians yawAtProbeStart_rad = Radians(0.f);

    struct Persistent {
      size_t nextAttempt = 0;
      float lastEpisodeTime_sec = -1.f;
      Radians lastEpisodeYaw_rad = Radians(0.f);
    };
    Persistent persistent;
  };

  InstanceConfig   _iConfig;
  DynamicVariables _dVars;

protected:
  virtual bool WantsToBeActivatedBehavior() const override { return true; };

  virtual void GetBehaviorOperationModifiers(BehaviorOperationModifiers& modifiers) const override {
    modifiers.wantsToBeActivatedWhenCarryingObject = true;
    modifiers.visionModesForActiveScope->insert({
      {VisionMode::Faces, EVisionUpdateFrequency::Low}
    });
  }
  virtual void GetBehaviorJsonKeys( std::set<const char*>& expectedKeys ) const override;

  virtual void GetAllDelegates(std::set<IBehavior*>& delegates) const override;
  virtual void InitBehavior() override;
  virtual void OnBehaviorActivated() override;
  virtual void OnBehaviorDeactivated() override;
};
  
}
}

#endif // __Cozmo_Basestation_Behaviors_BehaviorReactToUnexpectedMovement_H__
