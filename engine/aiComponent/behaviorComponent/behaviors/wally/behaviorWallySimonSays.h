/**
 * File: behaviorWallySimonSays.h
 *
 * Description: WallyOS 1.4.8. "Let's play Simon says": you are Simon. After each move he listens again without the
 *              wake word. "Simon says turn around" -> he does it. Just "turn around" -> he starts, catches himself
 *              ("Oops!") and the game is over. wire-pod sends what it heard as wally_simon_move "yes:<move>" (with
 *              "Simon says") or "no:<move>" (without). Ten good moves wins; two silences, "stop" or 3 minutes end it.
 **/

#ifndef __Engine_Behaviors_BehaviorWallySimonSays_H__
#define __Engine_Behaviors_BehaviorWallySimonSays_H__

#include "engine/aiComponent/behaviorComponent/behaviors/iCozmoBehavior.h"

#include <string>
#include <vector>

namespace Anki {
namespace Vector {

class BehaviorPromptUserForVoiceCommand;
class IActionRunner;

class BehaviorWallySimonSays : public ICozmoBehavior
{
protected:
  friend class BehaviorFactory;
  explicit BehaviorWallySimonSays(const Json::Value& config);

public:
  virtual ~BehaviorWallySimonSays() override {}
  virtual bool WantsToBeActivatedBehavior() const override { return true; }

protected:
  virtual void GetBehaviorOperationModifiers(BehaviorOperationModifiers& modifiers) const override;
  virtual void GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const override {}
  virtual void GetAllDelegates(std::set<IBehavior*>& delegates) const override;
  virtual void InitBehavior() override;
  virtual void OnBehaviorActivated() override;
  virtual void OnBehaviorDeactivated() override;

private:
  void Listen(const std::string& line);
  void OnHeard();
  void DoMove(const std::string& move);
  void Caught(const std::string& move);
  void End(const std::string& line, const std::string& anim = "");
  IActionRunner* SayWith(const std::string& line, const std::string& anim);
  const std::string& Pick(const std::vector<std::string>& names);
  IActionRunner* MoveAction(const std::string& move);

  std::shared_ptr<BehaviorPromptUserForVoiceCommand> _prompt;

  struct DynamicVariables {
    int good = 0;               // moves done right
    int quiet = 0;              // listens in a row with nothing heard
    float start_s = 0.f;
  };
  DynamicVariables _dVars;
};

} // namespace Vector
} // namespace Anki

#endif
