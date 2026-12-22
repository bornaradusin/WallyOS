/**
 * File: powerStateManager.cpp
 *
 * Author: Brad Neuman
 * Created: 2018-06-27
 *
 * Description: Central engine component to manage power states (i.e. "power save mode")
 *
 * Copyright: Anki, Inc. 2018
 *
 **/

#include "engine/components/powerStateManager.h"

#include "engine/aiComponent/aiComponent.h"
#include "engine/aiComponent/alexaComponent.h"
#include "engine/components/mics/micComponent.h"
#include "engine/components/visionComponent.h"
#include "engine/cozmoContext.h"
#include "engine/robotInterface/messageHandler.h"
#include "engine/robotManager.h"
#include "osState/osState.h"
#include "util/fileUtils/fileUtils.h"
#include "util/math/math.h"

#include <algorithm>
#include <cstring>
#include "platform/camera/cameraService.h"
#include "util/console/consoleInterface.h"
#include "util/entityComponent/dependencyManagedEntity.h"
#include "util/helpers/boundedWhile.h"
#include "util/logging/DAS.h"
#include "util/logging/logging.h"

#include "coretech/common/engine/utils/timer.h"
#include "webServerProcess/src/webService.h"

namespace Anki {
namespace Vector {

namespace {

#define CONSOLE_GROUP "PowerSave"

CONSOLE_VAR( bool, kPowerSave_CalmMode, CONSOLE_GROUP, true);
CONSOLE_VAR( bool, kPowerSave_Camera, CONSOLE_GROUP, true);
CONSOLE_VAR( bool, kPowerSave_CameraStopCameraStream, CONSOLE_GROUP, false);
CONSOLE_VAR( bool, kPowerSave_LCDBacklight, CONSOLE_GROUP, true);
CONSOLE_VAR( bool, kPowerSave_ThrottleCPU, CONSOLE_GROUP, true);
CONSOLE_VAR( bool, kPowerSave_ProxSensorMap, CONSOLE_GROUP, true);

CONSOLE_VAR( bool, kForceCalmMode, CONSOLE_GROUP, false);

static constexpr const LCDBrightness kLCDBrightnessLow = LCDBrightness::LCDLevel_5mA;
// (normal awake brightness: WallyOS kWallyLcdLevels below)

// WallyOS: awake screen levels (hardware range 0..20; Anki used 5 for power save, 10 normal, up to 20 briefly)
static constexpr const int kWallyLcdLevels[4] = { 5, 10, 15, 10 }; // low, medium (Anki normal), high, auto
static constexpr const int kWallyAutoBrightness = 3;
static constexpr const int kWallyLcdDimLevel = 5;                   // auto in a dark room (= low)
static constexpr const float kWallyDarkBeforeDim_s = 30.0f;
static constexpr const float kWallyFadeStep_s = 0.1f;          // one level per step
const char* kWallyDir            = "/data/data/com.anki.victor/persistent/wally";
const char* kWallyBrightnessPath = "/data/data/com.anki.victor/persistent/wally/brightness";
const char* kWallyBrightnessNames[4] = { "low", "medium", "high", "auto" };

static constexpr const DesiredCPUFrequency kCPUFreqSaveLow = DesiredCPUFrequency::Manual200MHz;
static constexpr const DesiredCPUFrequency kCPUFreqSaveHigh = DesiredCPUFrequency::Manual400Mhz;
static constexpr const DesiredCPUFrequency kCPUFreqNormal = DesiredCPUFrequency::Automatic;

static constexpr const float kMicBufferLowMark = 0.1f;
static constexpr const float kMicBufferHighMark = 0.6f;

// The minimum amount of time that we must be in active mode before we can
// go to power save mode, in order to limit fast/expensive mode toggling.
static constexpr const float kMinActiveModeDuration_s = 10.f;
  
const std::string kWebVizPowerModule = "power";
const f32 kSendWebVizDataPeriod_sec = 0.5f;

}

PowerStateManager::PowerStateManager()
  : IDependencyManagedComponent<RobotComponentID>(this, RobotComponentID::PowerStateManager)
  , UnreliableComponent<BCComponentID>(this, BCComponentID::PowerStateManager)
{
}

void PowerStateManager::InitDependent(Vector::Robot* robot, const RobotCompMap& dependentComps)
{
  _context = dependentComps.GetComponent<ContextWrapper>().context;

  LoadWallyScreenSettings();

  // webviz controls for externally setting power save
  if (ANKI_DEV_CHEATS) {
    if (_context != nullptr) {
      auto* webService = _context->GetWebService();
      if (webService != nullptr) {
        auto onData = [this](const Json::Value& data, const std::function<void(const Json::Value&)>& sendToClient) {
          if( data["enablePowerSave"].asString().compare("true")==0 ) {
            RequestPowerSaveMode("WebViz");
          } else {
            RemovePowerSaveModeRequest("WebViz");
          }
        };
        _signalHandles.emplace_back(webService->OnWebVizData(kWebVizPowerModule).ScopedSubscribe(onData));
      }
    }
  }
}

void PowerStateManager::UpdateDependent(const RobotCompMap& dependentComps)
{
  if( !ANKI_VERIFY( _context != nullptr, "PowerStateManager.Update.NoContext", "" ) ) {
    return;
  }

  static bool wasForceCalmMode = false;
  if (kForceCalmMode != wasForceCalmMode) {
    _context->GetRobotManager()->GetMsgHandler()->SendMessage(
        RobotInterface::EngineToRobot(RobotInterface::CalmPowerMode(kForceCalmMode)));
    wasForceCalmMode = kForceCalmMode;
  }

  // Check if power save mode needs to be toggled
  const bool shouldBeInPowerSave = !_powerSaveRequests.empty();
  if( shouldBeInPowerSave != _inPowerSaveMode ) {
    if( shouldBeInPowerSave ) {
      const float currTime_s = BaseStationTimer::getInstance()->GetCurrentTimeInSeconds();
      if (currTime_s - _timePowerSaveToggled_s > kMinActiveModeDuration_s) {
        EnterPowerSave(dependentComps);
      }
    }
    else {
      ExitPowerSave(dependentComps);
    }
  }

  if( _cameraState == CameraState::ShouldDelete )
  {
    auto& visionComponent = dependentComps.GetComponent<VisionComponent>();
    Result res = RESULT_OK;
    // It is only safe to delete the camera once we are done
    // processing images
    if( !visionComponent.IsProcessingImages() )
    {
      if(kPowerSave_CameraStopCameraStream)
      {
        res = CameraService::getInstance()->DeleteCamera();
      }
      else
      {
        visionComponent.EnableImageCapture(false);
      }
        
      if(res == RESULT_OK)
      {
        _cameraState = CameraState::Deleted;
      }
    }
    
  }
  else if(_cameraState == CameraState::ShouldInit)
  {
    auto& visionComponent = dependentComps.GetComponent<VisionComponent>();
    Result res = RESULT_OK;
    if(kPowerSave_CameraStopCameraStream)
    {
      // Should InitCamera fail, it will get called again next tick which may end up working
      // This is just a hunch that camera init sometimes can fail but will work if called again
      // I've seen CameraService get into a mismatched state after InitCamera (should be fixed)
      // and restarting engine (calls InitCamera) fixes things
      // Worst case InitCamera will never work and VisionComponent will show a fault code
      // due to not receiving any images for some amount of time
      res = CameraService::getInstance()->InitCamera();
    }
    else
    {
      visionComponent.EnableImageCapture(true);
    }
    
    if(res == RESULT_OK)
    {
      visionComponent.Pause(false);
      _cameraState = CameraState::Running;
    }
  }

  if( _inPowerSaveMode && kPowerSave_ThrottleCPU ) {

    auto& aiComp = dependentComps.GetComponent<AIComponent>();
    auto& alexaComp = aiComp.GetComponent<AlexaComponent>();

    if( !alexaComp.IsIdle() ) {
      // bring up CPU to full so alexa will work
      PRINT_CH_DEBUG("PowerStates", "PowerStateManager.Update.CPU.Full.Alexa",
                     "Alexa active, going back to full CPU");

      OSState::getInstance()->SetDesiredCPUFrequency(kCPUFreqNormal);
      _cpuThrottleLow = false;
    }
    else {

      // if we are getting backed up with mic data, flip into the higher (but still low) CPU frequency
      const float micBufferLevel = dependentComps.GetComponent<MicComponent>().GetBufferFullness();

      if( _cpuThrottleLow && micBufferLevel >= kMicBufferHighMark ) {
        PRINT_CH_DEBUG("PowerStates", "PowerStateManager.Update.CPU.High",
                       "Mic buffer fullness %f, kicking into higher CPU mode",
                       micBufferLevel);
        OSState::getInstance()->SetDesiredCPUFrequency(kCPUFreqSaveHigh);
        _cpuThrottleLow = false;
      }
      else if( !_cpuThrottleLow && micBufferLevel <= kMicBufferLowMark ) {
        PRINT_CH_DEBUG("PowerStates", "PowerStateManager.Update.CPU.Low",
                       "Mic buffer fullness %f, kicking into lower CPU mode",
                       micBufferLevel);
        OSState::getInstance()->SetDesiredCPUFrequency(kCPUFreqSaveLow);
        _cpuThrottleLow = true;
      }
    }
  }
  
  UpdateWallyScreen(dependentComps);

  // Send info to web viz occasionally
  if (ANKI_DEV_CHEATS) {
    const float now_sec = BaseStationTimer::getInstance()->GetCurrentTimeInSeconds();
    if (now_sec > _nextSendWebVizDataTime_sec) {
      if (_context != nullptr) {
        auto* webService = _context->GetWebService();
        if (webService!= nullptr && webService->IsWebVizClientSubscribed(kWebVizPowerModule)) {
          Json::Value toSend;
          toSend["powerSaveEnabled"] = InPowerSaveMode() ? "true" : "false";
          
          std::stringstream ss;
          ss << "[";
          for(auto& requester : _powerSaveRequests) {
            ss << requester << ", ";
          }
          ss << "]";
          toSend["powerSaveRequesters"] = ss.str();
          webService->SendToWebViz(kWebVizPowerModule, toSend);
        }
      }
      _nextSendWebVizDataTime_sec = now_sec + kSendWebVizDataPeriod_sec;
    }
  }
}

void PowerStateManager::RequestPowerSaveMode(const std::string& requester)
{
  PRINT_CH_DEBUG("PowerStates", "PowerStateManager.Update.AddRequest",
                 "Adding power save request from '%s'",
                 requester.c_str());
  _powerSaveRequests.insert(requester);
}

bool PowerStateManager::RemovePowerSaveModeRequest(const std::string& requester)
{
  const size_t numRemoved = _powerSaveRequests.erase(requester);

  PRINT_CH_DEBUG("PowerStates", "PowerStateManager.Update.RemoveRequest",
                 "Removed %zu requests for '%s'",
                 numRemoved,
                 requester.c_str());

  return (numRemoved > 0);
}


void PowerStateManager::TogglePowerSaveSetting( const RobotCompMap& components,
                                                PowerSaveSetting setting,
                                                bool savePower )
{
  const bool currentlyEnabled = _enabledSettings.find(setting) != _enabledSettings.end();

  if( savePower && currentlyEnabled ) {
    PRINT_NAMED_WARNING("PowerStateManager.Toggle.DoubleEnable",
                        "Attempting to enable power save mode twice");
    // TODO:(bn) enum to string
    return;
  }
  if( !savePower && !currentlyEnabled ) {
    PRINT_NAMED_WARNING("PowerStateManager.Toggle.DoubleDisable",
                        "Attempting to disable power save mode twice");
    return;
  }

  bool result = true;

  switch( setting ) {
    case PowerSaveSetting::CalmMode: {
      if (!kForceCalmMode) {
        Result sendResult = _context->GetRobotManager()->GetMsgHandler()->SendMessage(
          RobotInterface::EngineToRobot(RobotInterface::CalmPowerMode(savePower)));
        result = (sendResult == RESULT_OK);
      }
      break;
    }

    case PowerSaveSetting::Camera: {
      if( !CameraService::hasInstance() ) {
        PRINT_NAMED_WARNING("PowerStateManager.Toggle.CameraService.NoInstance",
                            "Trying to interact with camera service, but it doesn't exist");
        result = false;
      }
      else {
        auto& visionComponent = components.GetComponent<VisionComponent>();
        if( savePower ) {
          visionComponent.Pause(true);

          if( _cameraState != CameraState::Deleted ) {
            _cameraState = CameraState::ShouldDelete;
          }
        }
        else
        {
          if(_cameraState != CameraState::Running)
          {
            _cameraState = CameraState::ShouldInit;
          }
          else
          {
            PRINT_NAMED_WARNING("PowerStateManager.ToggleOn.CameraServiceAlreadyRunning",
                                "CameraState:%d not initing",
                                static_cast<int>(_cameraState));
          }
        }
      }

      break;
    }

    case PowerSaveSetting::LCDBacklight: {
      // WallyOS: back to his chosen brightness (auto-dim fades from there if the room is dark)
      const auto power = savePower ? kLCDBrightnessLow : static_cast<LCDBrightness>(GetWallyAwakeLevel());
      Result sendResult = _context->GetRobotManager()->GetMsgHandler()->SendMessage(
        RobotInterface::EngineToRobot( RobotInterface::SetLCDBrightnessLevel( power ) ) );

      PRINT_CH_INFO("PowerStates", "PowerStateManager.Toggle.LCD.Set",
                    "%s (%d) result=%d",
                    EnumToString(power),
                    Util::EnumToUnderlying(power),
                    Util::EnumToUnderlying(sendResult));

      result = (sendResult == RESULT_OK);
      if( result ) {
        _wallyLcdLevel = Util::EnumToUnderlying(power);
        _wallyDimmed = false;
        _wallyDarkSince_s = -1.0f;
      }
      break;
    }

    case PowerSaveSetting::ThrottleCPU: {

      // there are two frequencies used in power save mode, one higher and one lower. The idea is to spend
      // most of the time in the lower frequency state, but we may need to jump up to the higher state,
      // e.g. to drain the mic data buffer if it gets backed up. Start out in the higher state, and the code
      // in UpdateDependent will toggle back and forth as needed
      const auto freq = savePower ? kCPUFreqSaveHigh : kCPUFreqNormal;
      OSState::getInstance()->SetDesiredCPUFrequency(freq);
      _cpuThrottleLow = false;

      PRINT_CH_INFO("PowerStates", "PowerStateManager.Toggle.CPUFreq.Set", "set cpu frequency");
      break;
    }

    case PowerSaveSetting::ProxSensorNavMap: {
      const bool proxEnabled = !savePower;
      components.GetComponent<ProxSensorComponent>().SetNavMapUpdateEnabled(proxEnabled);
      PRINT_CH_DEBUG("PowerStates", "PowerStateManager.Toggle.ProxSensor",
                     "prox sensor nav map updates %s",
                     proxEnabled ? "ENABLED" : "DISABLED");
      break;
    }
  }

  if( result && savePower ) {
    _enabledSettings.insert(setting);
  }
  else if( result && !savePower ) {
    _enabledSettings.erase(setting);
  }
  else {
    PRINT_NAMED_WARNING("PowerStateManager.Toggle.Fail",
                        "Failed to %s setting %d",
                        savePower ? "enable" : "disable",
                        Util::EnumToUnderlying(setting));
  }
}

void PowerStateManager::RequestLCDBrightnessChange(const LCDBrightness& level) const
{
  // For now, we will honor all LCD brightness changes, but in the future
  //  if powersaving concerns are relevant here, we may put logic that
  //  decides the ultimate effected change in this method.
  _context->GetRobotManager()->GetMsgHandler()->SendMessage(
        RobotInterface::EngineToRobot( RobotInterface::SetLCDBrightnessLevel( level ) ) );

  // WallyOS: a full-brightness request (lighting up the charger marker) holds until the next request, which
  // hands the screen back to his brightness setting
  _wallyLcdOverride = (Util::EnumToUnderlying(level) > kWallyLcdLevels[2]);
  _wallyLcdLevel = Util::EnumToUnderlying(level);
}


void PowerStateManager::EnterPowerSave(const RobotCompMap& components)
{
  PRINT_CH_INFO("PowerStates", "PowerStateManager.Enter",
                "Entering power save mode");

  if( kPowerSave_CalmMode ) {
    TogglePowerSaveSetting( components, PowerSaveSetting::CalmMode, true );
  }

  if( kPowerSave_Camera ) {
    TogglePowerSaveSetting( components, PowerSaveSetting::Camera, true );
  }

  if( kPowerSave_LCDBacklight ) {
    TogglePowerSaveSetting( components, PowerSaveSetting::LCDBacklight, true );
  }

  if( kPowerSave_ThrottleCPU ) {
    TogglePowerSaveSetting( components, PowerSaveSetting::ThrottleCPU, true );
  }
  
  if( kPowerSave_ProxSensorMap ) {
    TogglePowerSaveSetting( components, PowerSaveSetting::ProxSensorNavMap, true );
  }

  if( !_inPowerSaveMode ) {
    DASMSG(power_save_start, "engine.power_save.start", "Sent when engine beigns trying to save power");
    DASMSG_SEND();
  }

  const float currTime_s = BaseStationTimer::getInstance()->GetCurrentTimeInSeconds();

  _inPowerSaveMode = true;
  _timePowerSaveToggled_s = currTime_s;
}

void PowerStateManager::ExitPowerSave(const RobotCompMap& components)
{
  PRINT_CH_INFO("PowerStates", "PowerStateManager.Exit",
                "Exiting power save mode");

  const size_t limit = _enabledSettings.size() + 1;

  BOUNDED_WHILE( limit, !_enabledSettings.empty() ) {
    const auto setting = *_enabledSettings.begin();
    TogglePowerSaveSetting( components, setting, false );
  }

  const float currTime_s = BaseStationTimer::getInstance()->GetCurrentTimeInSeconds();

  if( _inPowerSaveMode && _timePowerSaveToggled_s >= 0.0f ) {
    const int delta_s = (int) std::round( currTime_s - _timePowerSaveToggled_s );
    DASMSG(power_save_end, "engine.power_save.end", "Engine stopped trying to save power");
    DASMSG_SET(i1, delta_s, "Number of seconds spent in power save");
    DASMSG_SEND();
  }

  _inPowerSaveMode = false;
  _timePowerSaveToggled_s = currTime_s;
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
// WallyOS: screen brightness and auto-dim

void PowerStateManager::LoadWallyScreenSettings()
{
  _wallyBrightness = 1;
  if( Util::FileUtils::FileExists(kWallyBrightnessPath) ) {
    const std::string s = Util::FileUtils::ReadFile(kWallyBrightnessPath);
    for( int i = 0; i < 4; ++i ) {
      if( s.compare(0, strlen(kWallyBrightnessNames[i]), kWallyBrightnessNames[i]) == 0 ) {
        _wallyBrightness = i;
      }
    }
  }
  PRINT_NAMED_WARNING("PowerStateManager.WallyScreen.Load", "brightness %s",
                kWallyBrightnessNames[_wallyBrightness]);
}

int PowerStateManager::GetWallyAwakeLevel() const
{
  return kWallyLcdLevels[Util::Clamp(_wallyBrightness, 0, 3)];
}

void PowerStateManager::SetWallyBrightness(int setting)
{
  _wallyBrightness = Util::Clamp(setting, 0, 3);
  Util::FileUtils::CreateDirectory(kWallyDir, false, true);
  if( _wallyBrightness == 1 ) {
    Util::FileUtils::DeleteFile(kWallyBrightnessPath); // medium is the default
  } else if( !Util::FileUtils::WriteFile(kWallyBrightnessPath, kWallyBrightnessNames[_wallyBrightness]) ) {
    PRINT_NAMED_WARNING("PowerStateManager.WallyScreen.WriteFailed", "could not write %s", kWallyBrightnessPath);
  }
  PRINT_NAMED_WARNING("PowerStateManager.WallyScreen.Brightness", "%s", kWallyBrightnessNames[_wallyBrightness]);
}

void PowerStateManager::UpdateWallyScreen(const RobotCompMap& components)
{
  // power save (sleep) sets its own low level and wins, and so does a behavior lighting up the charger
  if( _wallyLcdOverride ||
      (_enabledSettings.find(PowerSaveSetting::LCDBacklight) != _enabledSettings.end()) ) {
    _wallyDarkSince_s = -1.0f;
    return;
  }

  const float now_s = BaseStationTimer::getInstance()->GetCurrentTimeInSeconds();

  // send the level once more a little after start-up, in case the first one went out before the face was ready
  if( !_wallyResent && now_s > 20.0f ) {
    _wallyResent = true;
    _wallyLcdLevel = -1;
  }

  // the camera's light check (the same one he uses to react to darkness)
  const auto illumination = components.GetComponent<VisionComponent>().GetLastIlluminationState();
  if( illumination == IlluminationState::Darkened ) {
    if( _wallyDarkSince_s < 0.0f ) {
      _wallyDarkSince_s = now_s;
    }
  } else if( illumination == IlluminationState::Illuminated ) {
    _wallyDarkSince_s = -1.0f;
  }

  const bool dim = (_wallyBrightness == kWallyAutoBrightness) && (_wallyDarkSince_s >= 0.0f) && (now_s - _wallyDarkSince_s >= kWallyDarkBeforeDim_s);
  if( dim != _wallyDimmed ) {
    _wallyDimmed = dim;
    PRINT_NAMED_WARNING("PowerStateManager.WallyScreen.Dim", "%s", dim ? "dark room, dimming" : "light, back up");
  }

  const int awake = GetWallyAwakeLevel();
  const int target = dim ? std::min(kWallyLcdDimLevel, awake) : awake;
  if( target == _wallyLcdLevel ) {
    return;
  }

  int next = target;
  if( _wallyLcdLevel >= 0 ) {
    // fade one level at a time
    if( now_s < _wallyNextFadeStep_s ) {
      return;
    }
    _wallyNextFadeStep_s = now_s + kWallyFadeStep_s;
    next = _wallyLcdLevel + ((target > _wallyLcdLevel) ? 1 : -1);
  }

  if( _context == nullptr || _context->GetRobotManager() == nullptr || _context->GetRobotManager()->GetMsgHandler() == nullptr ) {
    return;
  }
  const Result res = _context->GetRobotManager()->GetMsgHandler()->SendMessage(
    RobotInterface::EngineToRobot( RobotInterface::SetLCDBrightnessLevel( static_cast<LCDBrightness>(next) ) ) );
  if( res == RESULT_OK ) {
    _wallyLcdLevel = next;
  }
}

}
}
