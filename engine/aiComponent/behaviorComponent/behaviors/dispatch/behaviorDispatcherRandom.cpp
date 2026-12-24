/**
 * File: behaviorDispatcherRandom.cpp
 *
 * Author: Brad Neuman
 * Created: 2017-10-31
 *
 * Description: Dispatcher which runs behaviors randomly based on weights and cooldowns. Once the delegated-to behavior
 *              ends, this behavior will cancel itself (this should probably be configurable - see VIC-4836)
 *
 * Copyright: Anki, Inc. 2017
 *
 **/

#include "engine/aiComponent/behaviorComponent/behaviors/dispatch/behaviorDispatcherRandom.h"

#include "coretech/common/engine/jsonTools.h"
#include "engine/aiComponent/behaviorComponent/behaviorTypesWrapper.h"
#include "util/random/randomVectorSampler.h"
#include "engine/aiComponent/behaviorComponent/behaviors/dispatch/helpers/wallyRecall.h"
#include "json/json.h"

#include <algorithm>

namespace Anki {
namespace Vector {
  
namespace {
const char* kBehaviorsKey = "behaviors";
// WallyOS: when every entry is cooling down, pick nothing (instead of the one closest to being ready)
const char* kStrictCooldownsKey = "strictCooldowns";
// WallyOS: the last N picks are skipped while anything else can run
const char* kAvoidRecentKey = "avoidRecent";
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
BehaviorDispatcherRandom::InstanceConfig::InstanceConfig()
{

}


// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
BehaviorDispatcherRandom::DynamicVariables::DynamicVariables()
{
  shouldEndAfterBehavior = false;
  lastDesiredBehaviorIdx = 0;
}


// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
BehaviorDispatcherRandom::BehaviorDispatcherRandom(const Json::Value& config)
  : BaseClass(config, false)
{
  const Json::Value& behaviorArray = config[kBehaviorsKey];
  DEV_ASSERT_MSG(!behaviorArray.isNull(),
                 "BehaviorDispatcherStrictPriorityWithCooldown.BehaviorsNotSpecified",
                 "No Behaviors key found");
  if(!behaviorArray.isNull()) {
    for(const auto& behaviorDefinitionGroup: behaviorArray) {      
      const std::string& behaviorIDStr = JsonTools::ParseString(behaviorDefinitionGroup,
                                                                "behavior",
                                                                "BehaviorDispatcherRandom.BehaviorGroup.NoBehaviorID");
      
      IBehaviorDispatcher::AddPossibleDispatch(behaviorIDStr);

      _iConfig.cooldownInfo.emplace_back( BehaviorCooldownInfo{behaviorDefinitionGroup} );
      // WallyOS: the cooldown survives restarts
      _iConfig.cooldownInfo.back().SetPersistKey( "cd/" + GetDebugLabel() + "/" + behaviorIDStr );

      const float weight = JsonTools::ParseFloat(behaviorDefinitionGroup,
                                                 "weight",
                                                 "BehaviorDispatcherRandom.BehaviorGroup.NoWeight");
      _iConfig.weights.push_back(weight);
                                                 
    }
  }
  
  _iConfig.strictCooldowns = config.get(kStrictCooldownsKey, false).asBool();
  _iConfig.avoidRecent = std::max(0, config.get(kAvoidRecentKey, 0).asInt());

  // initialize last idx to invalid value
  _dVars.lastDesiredBehaviorIdx = _iConfig.cooldownInfo.size();
}
  
// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void BehaviorDispatcherRandom::GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const
{
  expectedKeys.insert( kBehaviorsKey );
  expectedKeys.insert( kStrictCooldownsKey );
  expectedKeys.insert( kAvoidRecentKey );
  IBehaviorDispatcher::GetBehaviorJsonKeys(expectedKeys);
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
bool BehaviorDispatcherRandom::WantsToBeActivatedBehavior() const
{
  if( !_iConfig.strictCooldowns ) {
    return BaseClass::WantsToBeActivatedBehavior();
  }
  // WallyOS: only when at least one entry is off cooldown (the entries' own conditions are checked once
  // activated: they aren't in scope before that)
  for( const auto& cooldownInfo : _iConfig.cooldownInfo ) {
    if( !cooldownInfo.OnCooldown() ) {
      return true;
    }
  }
  return false;
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void BehaviorDispatcherRandom::NoteRecentPick(size_t idx)
{
  if( _iConfig.avoidRecent <= 0 ) {
    return;
  }
  RecallRecentPicks();
  _recentPicks.push_back(idx);
  while( _recentPicks.size() > static_cast<size_t>(_iConfig.avoidRecent) ) {
    _recentPicks.pop_front();
  }
  // WallyOS: the history survives restarts (by name, so a changed list can't point at the wrong one)
  std::vector<std::string> names;
  const auto& dispatches = IBehaviorDispatcher::GetAllPossibleDispatches();
  for( const size_t i : _recentPicks ) {
    if( i < dispatches.size() ) { names.push_back( dispatches[i]->GetDebugLabel() ); }
  }
  WallyRecall::SetRecent( "recent/" + GetDebugLabel(), names );
}

void BehaviorDispatcherRandom::RecallRecentPicks()
{
  // WallyOS: once the clock is set, put back the picks from before a restart (older than this run's own)
  if( _recentRecalled || _iConfig.avoidRecent <= 0 ) {
    return;
  }
  std::vector<std::string> names;
  if( !WallyRecall::GetRecent( "recent/" + GetDebugLabel(), names ) ) {
    return;
  }
  _recentRecalled = true;
  const auto& dispatches = IBehaviorDispatcher::GetAllPossibleDispatches();
  for( auto n = names.rbegin(); n != names.rend(); ++n ) {
    for( size_t i = 0; i < dispatches.size(); ++i ) {
      if( dispatches[i]->GetDebugLabel() == *n ) { _recentPicks.push_front(i); break; }
    }
  }
  while( _recentPicks.size() > static_cast<size_t>(_iConfig.avoidRecent) ) {
    _recentPicks.pop_front();
  }
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void BehaviorDispatcherRandom::BehaviorDispatcher_OnActivated()
{
  _dVars.shouldEndAfterBehavior = false;
  _dVars.lastDesiredBehaviorIdx = _iConfig.cooldownInfo.size();
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void BehaviorDispatcherRandom::BehaviorDispatcher_OnDeactivated()
{
  // if we are stopped while a behavior was active, put it on cooldown
  if( _dVars.lastDesiredBehaviorIdx < _iConfig.cooldownInfo.size() ) {
    _iConfig.cooldownInfo[ _dVars.lastDesiredBehaviorIdx ].StartCooldown(GetRNG());
    _dVars.lastDesiredBehaviorIdx = _iConfig.cooldownInfo.size();
  }
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
ICozmoBehaviorPtr BehaviorDispatcherRandom::GetDesiredBehavior()
{
  RecallRecentPicks();
  DEV_ASSERT_MSG( _iConfig.cooldownInfo.size() == IBehaviorDispatcher::GetAllPossibleDispatches().size(),
                  "BehaviorDispatcherRandom.CooldownSizeMismatch",
                  "have %zu cooldown infos, buts %zu possible dispatches",
                  _iConfig.cooldownInfo.size(),
                  IBehaviorDispatcher::GetAllPossibleDispatches().size());
  DEV_ASSERT_MSG( _iConfig.weights.size() == IBehaviorDispatcher::GetAllPossibleDispatches().size(),
                  "BehaviorDispatcherRandom.WeightSizeMismatch",
                  "have %zu weights, buts %zu possible dispatches",
                  _iConfig.cooldownInfo.size(),
                  IBehaviorDispatcher::GetAllPossibleDispatches().size());

  // after the behavior we delegate to here finishes, we should cancel ourselves
  _dVars.shouldEndAfterBehavior = true;
  
  Util::RandomVectorSampler<size_t> availableBehaviorIdxs;
  Util::RandomVectorSampler<size_t> recentBehaviorIdxs;   // WallyOS: available, but picked lately

  const size_t numBehaviors = _iConfig.cooldownInfo.size();
  for( size_t idx = 0; idx < numBehaviors; ++idx ) {
    auto& cooldownInfo = _iConfig.cooldownInfo.at(idx);
    const auto& behavior = IBehaviorDispatcher::GetAllPossibleDispatches().at(idx);    

    if( !cooldownInfo.OnCooldown() &&
        ( behavior->IsActivated() ||
          behavior->WantsToBeActivated() ) ) {
      const bool recent = std::find(_recentPicks.begin(), _recentPicks.end(), idx) != _recentPicks.end();
      if( recent ) {
        recentBehaviorIdxs.PushBack(idx, _iConfig.weights[idx]);
      } else {
        availableBehaviorIdxs.PushBack(idx, _iConfig.weights[idx]);
      }

      PRINT_CH_DEBUG("Behaviors", "BehaviorDispatcherRandom.ConsiderBehavior",
                     "%s: considering '%s' with weight %f",
                     GetDebugLabel().c_str(),
                     behavior->GetDebugLabel().c_str(),
                     _iConfig.weights[idx]);
    }
    else {
      PRINT_CH_DEBUG("Behaviors", "BehaviorDispatcherRandom.IgnoreBehavior",
                     "%s: skipping '%s'",
                     GetDebugLabel().c_str(),
                     behavior->GetDebugLabel().c_str());
    }
  }

  if( !availableBehaviorIdxs.Empty() || !recentBehaviorIdxs.Empty() ) {
    // a recent pick only when nothing else can run
    auto& sampler = availableBehaviorIdxs.Empty() ? recentBehaviorIdxs : availableBehaviorIdxs;
    size_t idx = sampler.Sample(GetRNG());
    _dVars.lastDesiredBehaviorIdx = idx;
    NoteRecentPick(idx);
    return IBehaviorDispatcher::GetAllPossibleDispatches().at(idx);
  }
  else if( _iConfig.strictCooldowns ) {
    // WallyOS: everything is cooling down (or doesn't want to run): nothing this time
    return nullptr;
  }
  else {
    
    // no behaviors were available, maybe it was because of cooldown? Go through again and find the one
    // closest to being off cooldown and return that
    float minCooldownRemaining = std::numeric_limits<float>::max();
    ICozmoBehaviorPtr bestBehavior;

    for( size_t idx = 0; idx < numBehaviors; ++idx ) {
      const auto& behavior = IBehaviorDispatcher::GetAllPossibleDispatches().at(idx);    

      if( ( behavior->IsActivated() ||
            behavior->WantsToBeActivated() ) ) {
        auto& cooldownInfo = _iConfig.cooldownInfo.at(idx);
        const float remCooldown = cooldownInfo.GetRemainingCooldownTime_s();
        if( remCooldown < minCooldownRemaining ) {
          minCooldownRemaining = remCooldown;
          bestBehavior = behavior;
          _dVars.lastDesiredBehaviorIdx = idx;
        }
      }
    }

    if( bestBehavior != nullptr ) {
      PRINT_CH_INFO("Behaviors",
                    "BehaviorDispatcherRandom.AllOnCooldown",
                    "%s: all behaviors on cooldown, so selecting '%s' which is closest to being off cooldown (%f secs)",
                    GetDebugLabel().c_str(),
                    bestBehavior->GetDebugLabel().c_str(),
                    minCooldownRemaining);
    }

    return bestBehavior;
  }
}

// - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
void BehaviorDispatcherRandom::DispatcherUpdate()
{
  if( _dVars.shouldEndAfterBehavior &&
      ! IsControlDelegated() &&
      IsActivated() )
  {
    CancelSelf();
  }
  
  if( IsActivated()
      && (_dVars.lastDesiredBehaviorIdx < _iConfig.cooldownInfo.size())
      && !IsControlDelegated() )
  {
    // the last behavior must have stopped, so start its cooldown now
    PRINT_CH_INFO("Behaviors",
                  "BehaviorDispatcherRandom.LastBehaviorStopped.StartCooldown",
                  "Behavior idx %zu '%s' seems to have stopped, start cooldown",
                  _dVars.lastDesiredBehaviorIdx,
                  IBehaviorDispatcher::GetAllPossibleDispatches()[_dVars.lastDesiredBehaviorIdx]->GetDebugLabel().c_str());
    _iConfig.cooldownInfo[ _dVars.lastDesiredBehaviorIdx ].StartCooldown(GetRNG());
    _dVars.lastDesiredBehaviorIdx = _iConfig.cooldownInfo.size();
  }
}


} // namespace Vector
} // namespace Anki
