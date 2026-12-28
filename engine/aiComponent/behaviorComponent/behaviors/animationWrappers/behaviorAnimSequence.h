/**
 * File: BehaviorAnimSequence
 *
 * Author: Mark Wesley
 * Created: 11/03/15
 *
 * Description: Simple Behavior to play an animation or animation sequence
 *
 * Copyright: Anki, Inc. 2015
 *
 **/

#ifndef __Cozmo_Basestation_Behaviors_BehaviorAnimSequence_H__
#define __Cozmo_Basestation_Behaviors_BehaviorAnimSequence_H__

#include "engine/aiComponent/behaviorComponent/behaviors/iCozmoBehavior.h"
#include "engine/aiComponent/behaviorComponent/behaviorListenerInterfaces/iSubtaskListener.h"

namespace Anki {
namespace Vector {
  
enum class AnimationTrigger : int32_t;
  
class BehaviorAnimSequence : public ICozmoBehavior
{
protected:
  
  // Enforce creation through BehaviorFactory
  friend class BehaviorFactory;
  BehaviorAnimSequence(const Json::Value& config);
  
public:
  
  virtual ~BehaviorAnimSequence();
  
  virtual bool WantsToBeActivatedBehavior() const override;
  virtual void AddListener(ISubtaskListener* listener) override;

  // Begin playing the animations
  void StartPlayingAnimations();

protected:
  virtual void GetBehaviorOperationModifiers(BehaviorOperationModifiers& modifiers) const override{
    modifiers.wantsToBeActivatedWhenCarryingObject = true;
    modifiers.wantsToBeActivatedWhenOffTreads = true;

    // always runs on the charger, but the animation itself might lock the body tracks if it's not in the
    // whitelist
    modifiers.wantsToBeActivatedWhenOnCharger = true;
  }
  
  virtual void GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const override;
  virtual void GetAllDelegates(std::set<IBehavior*>& delegates) const override;
  virtual void InitBehavior() override;

  virtual bool WantsToBeActivatedAnimSeqInternal() const { return true;}
  
  virtual void OnBehaviorActivated() override;
  virtual void BehaviorUpdate() override;
  
  virtual void OnAnimationsComplete() {}

  // Returns an action that will play all animations in the class the appropriate number of times for one loop
  IActionRunner* GetAnimationAction();
  
  // Returns true if multiple animations will be played as a loop _numLoops times
  // Returns false if a single animation will play _numLoops times
  bool IsSequenceLoop();

private:
  struct InstanceConfig {
    InstanceConfig();
    int  numLoops;
    u8 tracksToLock;
    bool renderInEyeHue;
    float ownCooldown_s = 0.0f;       // WallyOS
    bool  lockOnChargerOnly = false;  // WallyOS
    float frontStop_mm = 0.0f;        // WallyOS 1.4.4: 0 = off
    // WallyOS 1.4.1 "oncePerDay": once a day, from a random time of the day on (new every day)
    bool  oncePerDay = false;
    int   dayFromHour = 9, dayToHour = 19;
    // WallyOS 1.3.5 "listenAfter": after the animations, a short listen without the wake word (prompt behaviour);
    // if the given user intent was heard, the response behaviour runs ("bless you" after a sneeze)
    std::string listenPromptID, listenIntent, listenResponseID;
    ICozmoBehaviorPtr listenPrompt, listenResponse;
    // Class supports playing a series of animation triggers OR a series of animations by name
    // BUT NOT BOTH AT THE SAME TIME!!!!
    std::vector<AnimationTrigger> animTriggers;
    std::vector<std::string>      animationNames;
  };

  struct DynamicVariables {
    DynamicVariables();
    // for sequences it's not per animation, but per sequence, so we have to wait till the last one
    int sequenceLoopsDone; 
    std::set<ISubtaskListener*> listeners;
  };

  InstanceConfig   _iConfig;
  DynamicVariables _dVars;
  mutable float _ownUntil_s = -1.0f;   // WallyOS: ownCooldown_s ends (survives restarts, see wallyRecall.h)
  mutable bool _ownRecalled = false;

  // queues actions to play all the animations specified in animTriggers
  void StartSequenceLoop();

  // WallyOS: the listen window after the animations (see listenAfter)
  void ListenAfter();
  void OnListenDone();
  
  // We call our listeners whenever an animation completes
  void CallToListeners();

  // WallyOS: oncePerDay
  bool OncePerDayReady() const;
  void OncePerDayDone();

  // internal helper to properly handle locking extra tracks if needed
  u8 GetTracksToLock() const;  
};
  

} // namespace Vector
} // namespace Anki

#endif // __Cozmo_Basestation_Behaviors_BehaviorAnimSequence_H__
