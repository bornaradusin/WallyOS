/**
 * File: behaviorWallyPower.cpp
 *
 * Description: WallyOS. See the header.
 **/

#include "engine/aiComponent/behaviorComponent/behaviors/wally/behaviorWallyPower.h"

#include "engine/actions/animActions.h"
#include "engine/actions/basicActions.h"
#include "engine/actions/compoundActions.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/behaviorExternalInterface.h"
#include "engine/aiComponent/behaviorComponent/userIntentComponent.h"
#include "engine/aiComponent/behaviorComponent/userIntentData.h"
#include "engine/robot.h"
#include "clad/robotInterface/messageEngineToRobot.h"
#include "util/logging/logging.h"

#include <cstdlib>
#include <unistd.h>

namespace Anki {
namespace Vector {

namespace {
  const char* kAnimPowerOff = "anim_wally_poweroff_01";
  const char* kAnimRestart  = "anim_wally_restart_01";
}

BehaviorWallyPower::BehaviorWallyPower(const Json::Value& config)
: ICozmoBehavior(config)
{
}

void BehaviorWallyPower::OnBehaviorActivated()
{
  // the base class already activated the intent (respondToUserIntents)
  auto& uic = GetBehaviorComp<UserIntentComponent>();
  const bool powerOff = (uic.GetUserIntentIfActive(USER_INTENT(wally_power_off)) != nullptr);
  const bool restart  = (uic.GetUserIntentIfActive(USER_INTENT(wally_restart)) != nullptr);
  if( !powerOff && !restart ) {
    PRINT_NAMED_WARNING("BehaviorWallyPower.NoIntent", "activated without power off / restart, doing nothing");
    return;
  }
  PRINT_NAMED_WARNING("BehaviorWallyPower.Start", "%s", powerOff ? "power off" : "restart");

  // the goodbye, then (whatever happens to the animation) the power step
  DelegateIfInControl(new PlayAnimationAction( powerOff ? kAnimPowerOff : kAnimRestart ),
                      [this, powerOff](ActionResult result) { Execute(powerOff); });
}

void BehaviorWallyPower::Execute(bool powerOff)
{
  // write everything to flash first
  sync();

  if( !powerOff ) {
    PRINT_NAMED_WARNING("BehaviorWallyPower.Restart", "rebooting");
    // the engine user may run exactly this through sudo (the same reboot the cloud process uses)
    const int res = system("sync; /usr/bin/sudo /sbin/reboot");
    PRINT_NAMED_WARNING("BehaviorWallyPower.RestartResult", "%d", res);
    return;
  }

  // power off: give the processes a moment after the sync, then ask vic-robot to power down (the same
  // HAL::Shutdown the backpack button ends with)
  auto* seq = new CompoundActionSequential();
  seq->AddAction( new WaitAction( 1.0f ) );
  seq->AddAction( new WaitForLambdaAction([](Robot& robot) {
    sync();
    PRINT_NAMED_WARNING("BehaviorWallyPower.PowerOff", "powering down");
    robot.SendRobotMessage<RobotInterface::Shutdown>();
    return true;
  }) );
  seq->AddAction( new WaitAction( 5.0f ) );
  DelegateIfInControl(seq);
}

} // namespace Vector
} // namespace Anki
