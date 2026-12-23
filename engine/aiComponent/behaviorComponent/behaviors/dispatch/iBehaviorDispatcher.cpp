/**
 * File: iBehaviorDispatcher.cpp
 *
 * Author: Brad Neuman
 * Created: 2017-10-24
 *
 * Description: common interface for dispatch-type behaviors. These are behaviors that only dispatch to other
 *              behaviors
 *
 * Copyright: Anki, Inc. 2017
 *
 **/


#include "engine/aiComponent/behaviorComponent/behaviors/dispatch/iBehaviorDispatcher.h"

#include "engine/aiComponent/behaviorComponent/behaviorTypesWrapper.h"
#include "coretech/common/engine/jsonTools.h"
#include "engine/aiComponent/behaviorComponent/behaviorContainer.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/behaviorExternalInterface.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/delegationComponent.h"
#include "engine/aiComponent/aiComponent.h"
#include "engine/aiComponent/behaviorComponent/behaviorComponent.h"
#include "engine/aiComponent/behaviorComponent/heldInPalmTracker.h"
#include "engine/aiComponent/behaviorComponent/userIntentComponent.h"

namespace Anki {
namespace Vector {

namespace {
static const char* kInterruptBehaviorKey = "interruptActiveBehavior";
static const char* kRequireGentleInterruptionKey = "requireGentleInterruption";
static const char* kWallyResumeVoiceKey = "wallyResumeVoiceCommands";
static const char* kWallyNoResumeAfterKey = "wallyNoResumeAfter";
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
IBehaviorDispatcher::InstanceConfig::InstanceConfig()
{

}


// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
IBehaviorDispatcher::DynamicVariables::DynamicVariables()
{
}


// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
IBehaviorDispatcher::IBehaviorDispatcher(const Json::Value& config)
  : ICozmoBehavior(config)
{
  _iConfig.shouldInterruptActiveBehavior = JsonTools::ParseBool(config,
                                                        kInterruptBehaviorKey,
                                                        "IBehaviorDispatcher.ShouldInterrupt.ConfigError");

  _iConfig.requireGentleInterruption = config.get(kRequireGentleInterruptionKey, false).asBool();

  if( !_iConfig.shouldInterruptActiveBehavior && _iConfig.requireGentleInterruption ) {
    PRINT_NAMED_ERROR("IBehaviorDispatcher.ConfigInvalid",
                      "%s: specified not to interrupt active behavior, but that a gentle interruption was required",
                      GetDebugLabel().c_str());
  }

  // WallyOS: which child holds the voice commands, and which reactions above it mean "don't resume"
  _iConfig.wallyVoiceStr = config.get(kWallyResumeVoiceKey, "").asString();
  for( const auto& name : config[kWallyNoResumeAfterKey] ) {
    _iConfig.wallyNoResumeAfter.insert( name.asString() );
  }
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
IBehaviorDispatcher::IBehaviorDispatcher(const Json::Value& config, bool shouldInterruptActiveBehavior)
  : ICozmoBehavior(config)
{
  _iConfig.shouldInterruptActiveBehavior = shouldInterruptActiveBehavior;

  // the config should either _not_ set the value at all, or it should be consistent with what the base class
  // passes in
  ANKI_VERIFY(config.get(kInterruptBehaviorKey, shouldInterruptActiveBehavior).asBool() == shouldInterruptActiveBehavior,
              "IBehaviorDispatcher.ConfigMismatch",
              "Behavior '%s' specified a '%s' value of %s, but behaviors of this type will ignore this flag",
              GetDebugLabel().c_str(),
              kInterruptBehaviorKey,
              config.get(kInterruptBehaviorKey, false).asBool() ? "true" : "false");
}
  
// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void IBehaviorDispatcher::GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const
{
  expectedKeys.insert( kInterruptBehaviorKey );
  expectedKeys.insert( kWallyResumeVoiceKey );
  expectedKeys.insert( kWallyNoResumeAfterKey );
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void IBehaviorDispatcher::InitBehavior()
{
  for( const auto& behaviorStr : _iConfig.behaviorStrs ) {
    ICozmoBehaviorPtr behavior = FindBehavior( behaviorStr );
    if(behavior != nullptr){
      _iConfig.behaviors.push_back(behavior);
    }
  }

  // WallyOS: find the voice command child by name
  if( !_iConfig.wallyVoiceStr.empty() ) {
    for( size_t i = 0; i < _iConfig.behaviors.size(); ++i ) {
      if( _iConfig.behaviors[i]->GetDebugLabel() == _iConfig.wallyVoiceStr ) {
        _iConfig.wallyVoiceIdx = static_cast<int>(i);
      }
    }
    if( _iConfig.wallyVoiceIdx < 0 ) {
      PRINT_NAMED_ERROR("IBehaviorDispatcher.WallyResumeVoice.NotFound",
                        "%s: '%s' is not one of its behaviors",
                        GetDebugLabel().c_str(), _iConfig.wallyVoiceStr.c_str());
    }
  }

  // don't need the strings anymore, so clear them to release memory
  _iConfig.behaviorStrs.clear();
  
  InitDispatcher();
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
bool IBehaviorDispatcher::WantsToBeActivatedBehavior() const {

  // TODO:(bn) only wants to be activated if one of it's sub-behaviors does?
  // problem: they might not be in scope yet
  return true;
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void IBehaviorDispatcher::GetBehaviorOperationModifiers(BehaviorOperationModifiers& modifiers) const 
{
  // set up return variables
  bool subBehaviorCarryingObject = false;
  bool subBehaviorOffTreads = false;
  bool subBehaviorOnCharger = false;
  
  // check all sub behavior values
  for( const auto& behaviorPtr : _iConfig.behaviors ) {
    BehaviorOperationModifiers subModifiers;
    behaviorPtr->GetBehaviorOperationModifiers(subModifiers);
    subBehaviorCarryingObject |= subModifiers.wantsToBeActivatedWhenCarryingObject;
    subBehaviorOffTreads      |= subModifiers.wantsToBeActivatedWhenOffTreads;
    subBehaviorOnCharger      |= subModifiers.wantsToBeActivatedWhenOnCharger;
  }

  // assign return variables
  modifiers.wantsToBeActivatedWhenCarryingObject = subBehaviorCarryingObject;
  modifiers.wantsToBeActivatedWhenOffTreads = subBehaviorOffTreads;
  modifiers.wantsToBeActivatedWhenOnCharger = subBehaviorOnCharger;

  // dispatchers always delegate to a behavior if they are meant to keep running
  modifiers.behaviorAlwaysDelegates = true;
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void IBehaviorDispatcher::GetAllDelegates(std::set<IBehavior*>& delegates) const
{
  for( const auto& behaviorPtr : _iConfig.behaviors ) {
    delegates.insert( static_cast<IBehavior*>(behaviorPtr.get()) );
  }
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void IBehaviorDispatcher::OnBehaviorActivated()
{
  _dVars = DynamicVariables();
  BehaviorDispatcher_OnActivated();
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void IBehaviorDispatcher::OnBehaviorDeactivated()
{
  if( _iConfig.wallyVoiceIdx >= 0 ) {
    // the whole stack under us is going away (sleep, off, ...); forget any command waiting to resume
    GetBehaviorComp<UserIntentComponent>().WallyForgetVoiceResume("GlobalInterruptions stopped");
  }
  BehaviorDispatcher_OnDeactivated();
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
bool IBehaviorDispatcher::CanBeGentlyInterruptedNow() const
{
  // it's a good time to interrupt if we aren't running a behavior, or if the behavior we're running says it's OK
  if( !IsControlDelegated() ) {
    return true;
  }
  else if( GetBEI().HasDelegationComponent() ) {
    auto& delegationComponent = GetBEI().GetDelegationComponent();

    const IBehavior* behaviorDelegatedTo = delegationComponent.GetBehaviorDelegatedTo(this);

    // TODO:(bn) work around this ugly cast by caching a version in ICozmoBehavior during the Delegate calls?
    DEV_ASSERT(dynamic_cast<const ICozmoBehavior*>(behaviorDelegatedTo),
               "IBehaviorDispatcher.DelegatedBehaviorNotACozmoBehavior");
    
    const ICozmoBehavior* delegate = static_cast<const ICozmoBehavior*>(behaviorDelegatedTo);

    return delegate != nullptr && delegate->CanBeGentlyInterruptedNow();
  }
  else {
    // no delegation component, so I guess it's an OK time?
    return true;
  }
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void IBehaviorDispatcher::BehaviorUpdate()
{
  DispatcherUpdate();
  if(!IsActivated()){
    return;
  }

  if( ! ANKI_VERIFY( GetBEI().HasDelegationComponent(),
                     "IBehaviorDispatcher.BehaviorUpdate.NoDelegationComponent",
                     "Behavior should have a delegation component while running") ) {
    CancelSelf();
    return;
  }

  // only choose a new behavior if we should interrupt the active behavior, or if no behavior is active
  if( ! IsControlDelegated() ||
      ShouldInterruptBehavior() ) {
  
    auto& delegationComponent = GetBEI().GetDelegationComponent();
  
    const IBehavior* currBehavior = delegationComponent.GetBehaviorDelegatedTo(this);
    
    ICozmoBehaviorPtr desiredBehavior = GetDesiredBehavior();

    if( desiredBehavior != nullptr &&
        static_cast<IBehavior*>( desiredBehavior.get() ) != currBehavior ) {

      if( _iConfig.wallyVoiceIdx >= 0 ) {
        WallyNoteSwitch(currBehavior, desiredBehavior.get());
      }

      const bool delegated = DelegateNow(desiredBehavior.get());
      DEV_ASSERT_MSG(delegated, "IBehaviorDispatcher.BehaviorUpdate.DelegateFailed",
                     "Failed to delegate to behavior '%s'",
                     desiredBehavior->GetDebugLabel().c_str());
    }
  }

  if( _iConfig.wallyVoiceIdx >= 0 ) {
    WallyResumeTick();
  }
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
int IBehaviorDispatcher::WallyIndexOf(const IBehavior* behavior) const
{
  if( behavior == nullptr ) {
    return -1;
  }
  for( size_t i = 0; i < _iConfig.behaviors.size(); ++i ) {
    if( static_cast<const IBehavior*>( _iConfig.behaviors[i].get() ) == behavior ) {
      return static_cast<int>(i);
    }
  }
  return -1;
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void IBehaviorDispatcher::WallyNoteSwitch(const IBehavior* currBehavior, const ICozmoBehavior* desiredBehavior)
{
  // only care when a running voice command is being cut off by something above it
  const IBehavior* voice = _iConfig.behaviors[_iConfig.wallyVoiceIdx].get();
  if( currBehavior != voice ) {
    return;
  }
  auto& delegationComponent = GetBEI().GetDelegationComponent();
  if( delegationComponent.GetBehaviorDelegatedTo(voice) == nullptr ) {
    // the voice dispatcher has nothing running (command already over)
    return;
  }
  const int desiredIdx = WallyIndexOf(desiredBehavior);
  if( desiredIdx < 0 || desiredIdx >= _iConfig.wallyVoiceIdx ) {
    return;
  }
  const std::string& by = desiredBehavior->GetDebugLabel();
  const bool allowResume = (_iConfig.wallyNoResumeAfter.count(by) == 0);
  GetBehaviorComp<UserIntentComponent>().WallyNoteVoiceCommandInterrupted(by, allowResume);
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void IBehaviorDispatcher::WallyResumeTick()
{
  auto& uic = GetBehaviorComp<UserIntentComponent>();
  if( !uic.WallyIsVoiceResumeWaiting() ) {
    return;
  }

  // still in the reaction if what runs now sits above the voice commands
  const IBehavior* nowRunning = GetBEI().GetDelegationComponent().GetBehaviorDelegatedTo(this);
  const int nowIdx = WallyIndexOf(nowRunning);
  const bool reactionRunning = (nowIdx >= 0) && (nowIdx < _iConfig.wallyVoiceIdx);

  const bool offTreads = (GetBEI().GetOffTreadsState() != OffTreadsState::OnTreads);
  const bool inPalm = GetBEI().HasHeldInPalmTracker() && GetBEI().GetHeldInPalmTracker().IsHeldInPalm();

  uic.WallyUpdateVoiceResume(reactionRunning, offTreads || inPalm,
                             nowRunning != nullptr ? nowRunning->GetDebugLabel() : std::string("nothing"));
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
bool IBehaviorDispatcher::ShouldInterruptBehavior() const
{
  if( ! _iConfig.shouldInterruptActiveBehavior ) {
    return false;
  }

  if( _iConfig.requireGentleInterruption ) {
    return CanBeGentlyInterruptedNow();
  }
  else {
    // gentle or not, doesn't matter
    return true;
  }
}

}
}
