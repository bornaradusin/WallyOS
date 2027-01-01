/**
 * File: BehaviorConnectToCube.cpp
 *
 * Author: Sam Russell
 * Created: 2018-06-29
 *
 * Description: "Gate" behavior that should preceed any behavior that requiresCubeConnection in the BehaviorStack. This is enforced in ICozmoBehavior::WantsToBeActivated at runtime, and in Behavior System Unit Tests.
 *
 * Copyright: Anki, Inc. 2018
 *
 **/


#include "engine/aiComponent/behaviorComponent/behaviors/gateBehaviors/behaviorConnectToCube.h"

#include "engine/actions/animActions.h"
#include "engine/actions/sayTextAction.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/behaviorExternalInterface.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/beiRobotInfo.h"
#include "engine/blockWorld/blockWorld.h"
#include "engine/blockWorld/blockWorldFilter.h"
#include "engine/components/cubes/cubeCommsComponent.h"
#include "engine/components/cubes/cubeConnectionCoordinator.h"

#define SET_STATE(s) do{ \
                          _dVars.state = EState::s; \
                          PRINT_CH_INFO("Behaviors", "BehaviorConnectToCube.State", "State = %s", #s); \
                        } while(0);

namespace{
const char* kDelegateBehaviorIDKey = "delegateBehaviorID";

// Note: this should only be used when delegating to Queue's or the like which have at least one
// delegation option which is does not have RequiredLazy or RequiredManaged cubeConnectionRequirements
const char* kDelegateOnFailedConnectionKey = "delegateOnFailedConnection";

// WallyOS: Camera games (no cube connection needed) that a powered cube game plays instead when
// it can't connect. One that wants to run is picked at random.
const char* kCameraGameFallbacksKey = "cameraGameFallbacks";

// WallyOS: A cube seen on camera within this long counts as "seen recently"
const Anki::TimeStamp_t kCubeSeenRecently_ms = 10 * 60 * 1000;
}

namespace Anki {
namespace Vector {
  

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
BehaviorConnectToCube::InstanceConfig::InstanceConfig()
  : delegateBehavior(nullptr)
  , delegateOnFailedConnection(false)
{
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
BehaviorConnectToCube::DynamicVariables::DynamicVariables()
  : state(EState::Connecting)
  , connectedInBackground(false)
  , subscribedInteractable(false)
  , connectedOnLastUpdate(false)
  , connectionFailedOnLastUpdate(false)
{
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
BehaviorConnectToCube::BehaviorConnectToCube(const Json::Value& config)
  : ICozmoBehavior(config)
{
  JsonTools::GetValueOptional(config, kDelegateBehaviorIDKey, _iConfig.delegateBehaviorIDString);
  JsonTools::GetValueOptional(config, kDelegateOnFailedConnectionKey, _iConfig.delegateOnFailedConnection);
  JsonTools::GetVectorOptional(config, kCameraGameFallbacksKey, _iConfig.cameraGameFallbackIDStrings);
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
BehaviorConnectToCube::~BehaviorConnectToCube()
{
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void BehaviorConnectToCube::InitBehavior()
{
  if(!_iConfig.delegateBehaviorIDString.empty()){
    _iConfig.delegateBehavior = FindBehavior(_iConfig.delegateBehaviorIDString);
  }
  for(const auto& fallbackIDString : _iConfig.cameraGameFallbackIDStrings){
    const auto fallback = FindBehavior(fallbackIDString);
    if(nullptr != fallback){
      _iConfig.cameraGameFallbacks.push_back(fallback);
    }
  }
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
bool BehaviorConnectToCube::WantsToBeActivatedBehavior() const
{
  return true;
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void BehaviorConnectToCube::GetAllDelegates(std::set<IBehavior*>& delegates) const
{
  if(nullptr != _iConfig.delegateBehavior){
    delegates.insert(_iConfig.delegateBehavior.get());
  }
  for(const auto& fallback : _iConfig.cameraGameFallbacks){
    delegates.insert(fallback.get());
  }
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void BehaviorConnectToCube::GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const
{
  const char* list[] = {
    kDelegateBehaviorIDKey,
    kDelegateOnFailedConnectionKey,
    kCameraGameFallbacksKey
  };
  expectedKeys.insert( std::begin(list), std::end(list) );
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void BehaviorConnectToCube::OnBehaviorActivated() 
{
  // reset dynamic variables
  _dVars = DynamicVariables();

  // If we're already connected interactable, 
  if(GetBEI().GetCubeConnectionCoordinator().IsConnectedInteractable()){
    // Go ahead and delegate to our child without making any noise about connecting
    TransitionToConnected();
  } else if(GetBEI().GetCubeCommsComponent().IsCubeSilent()){
    // WallyOS: The last scan heard nothing from the cube, so skip the connection attempt and its animations
    TransitionToCubeSilent();
  } else {
    DelegateIfInControl(new TriggerLiftSafeAnimationAction(AnimationTrigger::ConnectToCubeGetIn),
                        &BehaviorConnectToCube::TransitionToConnecting);
  }
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void BehaviorConnectToCube::BehaviorUpdate() 
{
  if(!IsActivated() ) {
    return;
  }

  if(EState::Connecting == _dVars.state){
    // Only once we've started the connection process, check if we've achieved a background connection
    if(_dVars.connectedInBackground && !_dVars.subscribedInteractable){
      // Once we've got a connection, switch the subscription to foreground to enable lights
      GetBEI().GetCubeConnectionCoordinator().SubscribeToCubeConnection(this);
    }

    // Check in between each loop of the connecting animation so that we play at least one connection loop
    if(!IsControlDelegated()){
      if(_dVars.connectedOnLastUpdate){
        TransitionToConnectionSucceeded();
      } else if (_dVars.connectionFailedOnLastUpdate){
        TransitionToConnectionFailed();
      } else {
        DelegateIfInControl(new TriggerLiftSafeAnimationAction(AnimationTrigger::ConnectToCubeLoop));
      }
    }
  }
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void BehaviorConnectToCube::TransitionToConnecting()
{
  SET_STATE(Connecting);

  // TODO get appropriate animations
  // Loop the Connecting animation until we succeed or fail
  DelegateIfInControl(new TriggerLiftSafeAnimationAction(AnimationTrigger::ConnectToCubeLoop));
  // Convert our extant background connection to foreground
  GetBEI().GetCubeConnectionCoordinator().SubscribeToCubeConnection(this);
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void BehaviorConnectToCube::TransitionToConnectionSucceeded()
{
  SET_STATE(ConnectionSucceeded);
  DelegateIfInControl(new TriggerLiftSafeAnimationAction(AnimationTrigger::ConnectToCubeSuccess),
                      &BehaviorConnectToCube::TransitionToConnected);
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void BehaviorConnectToCube::TransitionToConnectionFailed()
{
  SET_STATE(ConnectionFailed);
  // After playing the Failure anim, don't delegate, we're done
  DelegateIfInControl(new TriggerLiftSafeAnimationAction(AnimationTrigger::ConnectToCubeFailure),
    [this](){
      if(!_iConfig.cameraGameFallbacks.empty()){
        TransitionToCameraGameFallback();
      } else if(_iConfig.delegateOnFailedConnection){
        TransitionToDelegatedWithoutConnection();
      }
    });
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void BehaviorConnectToCube::TransitionToConnected()
{
  SET_STATE(Connected);
  if(nullptr != _iConfig.delegateBehavior){
    if(_iConfig.delegateBehavior->WantsToBeActivated()){
      // When our delegate behavior finishes, don't delegate, just move on silently
      DelegateIfInControl(_iConfig.delegateBehavior.get());
    } else {
      PRINT_NAMED_ERROR("BehaviorConnectToCube.DelegateDidNotWantToBeActivated",
                        "The child behavior %s of ConnectToCube did not want to be activated",
                        _iConfig.delegateBehavior->GetDebugLabel().c_str());
      // Since we don't delegate here, that will be the end of the behavior
    }
  }
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void BehaviorConnectToCube::TransitionToDelegatedWithoutConnection()
{
  SET_STATE(DelegatedWithoutConnection);
  PRINT_NAMED_WARNING("BehaviorConnectToCube.DelegatedWithoutConnection",
                      "Connection attempt failed, but config indicated child behaviors with optional connections");

  if(nullptr != _iConfig.delegateBehavior){
    if(_iConfig.delegateBehavior->WantsToBeActivated()){
      // When our delegate behavior finishes, don't delegate, just move on silently
      DelegateIfInControl(_iConfig.delegateBehavior.get());
    } else {
      PRINT_NAMED_ERROR("BehaviorConnectToCube.DelegateDidNotWantToBeActivated",
                        "The child behavior %s of ConnectToCube did not want to be activated",
                        _iConfig.delegateBehavior->GetDebugLabel().c_str());
      // Since we don't delegate here, that will be the end of the behavior
    }
  }
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void BehaviorConnectToCube::TransitionToConnectionLost()
{
  SET_STATE(ConnectionLost);

  CancelDelegates(false);
  // Don't delegate in the callback so that we end behavior after animation
  DelegateIfInControl(new TriggerLiftSafeAnimationAction(AnimationTrigger::ConnectToCubeLostConnection));
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void BehaviorConnectToCube::TransitionToCubeSilent()
{
  SET_STATE(CubeSilent);
  PRINT_CH_INFO("Behaviors", "BehaviorConnectToCube.CubeSilent",
                "The last cube scan heard nothing, so not waiting for another connection attempt");

  if(!_iConfig.cameraGameFallbacks.empty()){
    TransitionToCameraGameFallback();
  } else if(nullptr == _iConfig.delegateBehavior){
    // Nothing to delegate to, so this ends the behavior and whoever started it carries on without a connection
  } else if(_iConfig.delegateOnFailedConnection){
    TransitionToDelegatedWithoutConnection();
  } else {
    // The child needs a connection and has no camera games to fall back on, so try to connect as usual
    DelegateIfInControl(new TriggerLiftSafeAnimationAction(AnimationTrigger::ConnectToCubeGetIn),
                        &BehaviorConnectToCube::TransitionToConnecting);
  }
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void BehaviorConnectToCube::TransitionToCameraGameFallback()
{
  SET_STATE(CameraGameFallback);

  const std::string line = GetNoConnectionLine();
  PRINT_NAMED_WARNING("BehaviorConnectToCube.CameraGameFallback",
                      "No cube connection for %s, saying '%s' and playing a camera game instead",
                      GetDebugLabel().c_str(), line.c_str());

  DelegateIfInControl(new SayTextAction(line), [this](){
    std::vector<ICozmoBehaviorPtr> candidates;
    for(const auto& fallback : _iConfig.cameraGameFallbacks){
      if(fallback->WantsToBeActivated()){
        candidates.push_back(fallback);
      }
    }
    if(!candidates.empty()){
      const auto& chosen = candidates[GetRNG().RandInt(static_cast<int>(candidates.size()))];
      DelegateIfInControl(chosen.get());
    }
    // If none of them wants to run, this ends the behavior
  });
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
std::string BehaviorConnectToCube::GetNoConnectionLine()
{
  auto& cubeComms = GetBEI().GetCubeCommsComponent();
  if(!cubeComms.IsCubeSilent()){
    // The cube was heard, but connecting to it still failed
    return "I can't connect to my cube.";
  }

  if(!cubeComms.GetPreferredCube().empty() || WasCubeSeenRecently()){
    static const char* kFlatBatteryLines[] = {
      "My cube's battery seems flat.",
      "I think my cube's battery is flat.",
      "Hmm, my cube's battery seems to be flat.",
    };
    return kFlatBatteryLines[GetRNG().RandInt(3)];
  }

  return "I can't find my cube.";
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
bool BehaviorConnectToCube::WasCubeSeenRecently()
{
  BlockWorldFilter filter;
  filter.SetAllowedTypes({ObjectType::Block_LIGHTCUBE1, ObjectType::Block_LIGHTCUBE2,
                          ObjectType::Block_LIGHTCUBE3, ObjectType::Block_LIGHTCUBE4});
  std::vector<const ObservableObject*> cubes;
  GetBEI().GetBlockWorld().FindLocatedMatchingObjects(filter, cubes);

  const RobotTimeStamp_t now_ms = GetBEI().GetRobotInfo().GetLastMsgTimestamp();
  for(const auto* cube : cubes){
    const RobotTimeStamp_t seen_ms = cube->GetLastObservedTime();
    if((seen_ms > 0) && (seen_ms + kCubeSeenRecently_ms >= now_ms)){
      return true;
    }
  }
  return false;
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void BehaviorConnectToCube::ConnectedCallback(CubeConnectionType connectionType)
{
  if(CubeConnectionType::Background == connectionType){
    _dVars.connectedInBackground = true;
  }
  else if(CubeConnectionType::Interactable == connectionType){
    _dVars.connectedInBackground = false;
    _dVars.connectedOnLastUpdate = true;
  }
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void BehaviorConnectToCube::ConnectionFailedCallback()
{
  _dVars.connectionFailedOnLastUpdate = true;
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void BehaviorConnectToCube::ConnectionLostCallback()
{
  // WallyOS: a background connection that comes and goes while he plays the camera game (or says
  // why he is playing it) must not cancel that game.
  if (_dVars.state == EState::CubeSilent || _dVars.state == EState::CameraGameFallback) {
    return;
  }
  // In the event of a lost connection, always kill delegates and handle it here. There may
  // be use-cases for handling the connection loss lower in the tree eventually, in which case
  // this behavior could be linked to a json config value.
  TransitionToConnectionLost();
}

} // namespace Vector
} // namespace Anki
