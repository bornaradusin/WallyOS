/**
 * File: behaviorWallyCard.h
 *
 * Description: WallyOS. Shows something on his screen, moves and says it. "card" picks what:
 *              - "date"       ("what's the date?"): a calendar comes up, yesterday's page tears off with a flick of his
 *                             arm, he says the date
 *              - "snakeBest"  ("what's your best snake score?"): the number counts up while his snake crawls round
 *                             it, a win tune, arm pumps and a wiggle; with no score yet he sinks his head
 *              Drawn for the size of his screen (1.0 and 2.0). His arm stays low so it never covers the screen, and
 *              the wheels never move on the charger or in a hand.
 **/

#ifndef __Engine_Behaviors_BehaviorWallyCard_H__
#define __Engine_Behaviors_BehaviorWallyCard_H__

#include "engine/aiComponent/behaviorComponent/behaviors/iCozmoBehavior.h"

#include <ctime>
#include <memory>
#include <string>

namespace Anki {
namespace Vision { class Image; }
namespace Vector {

class CompoundActionSequential;

class BehaviorWallyCard : public ICozmoBehavior
{
protected:
  friend class BehaviorFactory;
  explicit BehaviorWallyCard(const Json::Value& config);

public:
  virtual ~BehaviorWallyCard() override;
  virtual bool WantsToBeActivatedBehavior() const override { return true; }

protected:
  virtual void GetBehaviorOperationModifiers(BehaviorOperationModifiers& modifiers) const override {
    modifiers.wantsToBeActivatedWhenOnCharger = true;
    modifiers.wantsToBeActivatedWhenOffTreads = true;
    modifiers.wantsToBeActivatedWhenCarryingObject = true;
  }
  virtual void GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const override;
  virtual void OnBehaviorActivated() override;
  virtual void OnBehaviorDeactivated() override;
  virtual void BehaviorUpdate() override;

private:
  enum class Card { Date, SnakeBest };

  void Speak();
  void Leave();
  void AddLift(CompoundActionSequential& seq, float height_mm) const;
  void PlaySounds(float t);
  void DrawDate(Vision::Image& img, float t, float slide) const;
  void DrawSnake(Vision::Image& img, float t) const;

  struct InstanceConfig {
    Card card = Card::Date;
  };
  struct DynamicVariables {
    std::unique_ptr<Vision::Image> image;   // set while the card is on his screen
    std::string line;
    struct tm today = {};
    struct tm yesterday = {};
    int   best = 0;
    bool  canLift = true;
    bool  canTurn = false;
    float start_s = 0.f;
    float leave_s = -1.f;                   // when the card starts to go away
    int   sounds = 0;                       // how many of the timed sounds have played
  };

  InstanceConfig   _iConfig;
  DynamicVariables _dVars;
};

} // namespace Vector
} // namespace Anki

#endif
