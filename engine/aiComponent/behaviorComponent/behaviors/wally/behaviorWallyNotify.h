/**
 * File: behaviorWallyNotify.h
 *
 * Description: WallyOS. Plays messages and announcements from wire-pod (see wallyNotify.h), one at a time:
 *              - message: a "hm-hm" and a glance up, his eyes become a letter that opens and fills the screen, the
 *                text types out (vic-anim draws it, WallyFaceFx Letter*), then the letter turns back into his eyes
 *              - announce: chime and a little hop, then "Announcement from Home Assistant: <text>" with his voice
 *              - say: just says the text
 *              Sits in GlobalInterruptions right below the voice commands, so it never cuts one off. Plays as soon
 *              as it arrives, day or night: an arriving notification wakes him (SleepCycle), and he wakes up
 *              gently first. Waits only while he can't (voice command, physical reactions, low battery).
 *              Eyes, screen, sound and speech only: no motors.
 **/

#ifndef __Engine_Behaviors_BehaviorWallyNotify_H__
#define __Engine_Behaviors_BehaviorWallyNotify_H__

#include "engine/aiComponent/behaviorComponent/behaviors/iCozmoBehavior.h"
#include "engine/aiComponent/behaviorComponent/behaviors/wally/wallyNotify.h"

namespace Anki {
namespace Vector {

class BehaviorPromptUserForVoiceCommand;

class BehaviorWallyNotify : public ICozmoBehavior
{
protected:
  friend class BehaviorFactory;
  explicit BehaviorWallyNotify(const Json::Value& config);

public:
  virtual ~BehaviorWallyNotify() override {}
  virtual bool WantsToBeActivatedBehavior() const override;

protected:
  virtual void GetBehaviorOperationModifiers(BehaviorOperationModifiers& modifiers) const override {
    modifiers.wantsToBeActivatedWhenOnCharger = true;
    modifiers.wantsToBeActivatedWhenOffTreads = true;   // eyes and voice only, fine in a hand too
    modifiers.wantsToBeActivatedWhenCarryingObject = true;
  }
  virtual void GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const override {}
  virtual void InitBehavior() override;
  virtual void GetAllDelegates(std::set<IBehavior*>& delegates) const override;
  virtual void OnBehaviorActivated() override;
  virtual void OnBehaviorDeactivated() override;

private:
  void Start();
  void PlayMessage();
  void PlayAnnouncement();
  void AskToRead();
  void OnReadAnswer();
  void Done(const char* result = "done");
  IActionRunner* LookUpAction();

  std::shared_ptr<BehaviorPromptUserForVoiceCommand> _readPrompt;

  struct DynamicVariables {
    WallyNotify::Item item;
    bool done = false;
    bool lookedUp = false;
  };
  DynamicVariables _dVars;
};

} // namespace Vector
} // namespace Anki

#endif
