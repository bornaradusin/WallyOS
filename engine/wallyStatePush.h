/**
 * File: wallyStatePush.h
 *
 * Description: WallyOS. Tells wire-pod (POST /api-sdk/wally_event, see wallyEvent.h) when touched / picked up /
 *              charging / on charger change, so wire-pod's Home Assistant link no longer needs the SDK's robot_state
 *              event stream (~48 messages a second through vic-cloud). Same values and hold times wire-pod used on
 *              that stream: touched stays on 1.5 s after the last touch, picked up 1 s after the last pick-up/held
 *              flag. Everything is resent every 60 s so nothing goes stale (e.g. after a wire-pod restart).
 *              wally-services.sh lists "state_push" in the features of the settings report. See
 *              docs/wirepod-interface.md.
 **/

#ifndef __Engine_WallyStatePush_H__
#define __Engine_WallyStatePush_H__

#include "coretech/common/engine/utils/timer.h"
#include "coretech/common/engine/utils/wallyEvent.h"
#include "engine/components/battery/batteryComponent.h"
#include "engine/components/sensors/touchSensorComponent.h"
#include "engine/robot.h"

#include <string>

namespace Anki {
namespace Vector {

class WallyStatePush
{
public:
  void Update(const Robot& robot)
  {
    const float now_s = BaseStationTimer::getInstance()->GetCurrentTimeInSeconds();
    if (robot.GetTouchSensorComponent().GetIsPressed()) {
      _touchedUntil_s = now_s + 1.5f;
    }
    if (robot.IsPickedUp() || robot.IsBeingHeld()) {
      _pickedUntil_s = now_s + 1.0f;
    }
    const auto& battery = robot.GetBatteryComponent();
    const int flags = ((now_s < _touchedUntil_s)          ? 1 : 0) |
                      ((now_s < _pickedUntil_s)           ? 2 : 0) |
                      (battery.IsCharging()               ? 4 : 0) |
                      (battery.IsOnChargerContacts()      ? 8 : 0);
    if (flags == _lastFlags && (now_s - _lastSent_s) < 60.0f) {
      return;
    }
    _lastFlags = flags;
    _lastSent_s = now_s;
    auto onOff = [flags](int bit) { return (flags & bit) ? "on" : "off"; };
    WallyEvent::Post(std::string("touched=") + onOff(1) + "\npicked_up=" + onOff(2) +
                     "\ncharging=" + onOff(4) + "\non_charger=" + onOff(8));
  }

private:
  float _touchedUntil_s = -1.0f;
  float _pickedUntil_s = -1.0f;
  float _lastSent_s = -1000.0f;
  int _lastFlags = -1;
};

} // namespace Vector
} // namespace Anki

#endif
