/**
 * File: behaviorSnakeGame.h
 *
 * Author: ross
 * Created: 2018-02-27
 *
 * Description: victor plays the game snake. his solver is greedy, so it eventually fails
 *
 * Copyright: Anki, Inc. 2018
 *
 * WallyOS: a rare idle moment ("playing a game on his own"): getin, score blips, endings by score, no wheels,
 *          a time limit, and only when nobody has talked to him for a while. Idea for the score sound and the
 *          score-based endings from Victor-Rebuild / 1.6-rebuild (Switch-modder).
 **/

#ifndef __Engine_AiComponent_BehaviorComponent_Behaviors_BehaviorSnakeGame__
#define __Engine_AiComponent_BehaviorComponent_Behaviors_BehaviorSnakeGame__
#pragma once

#include "engine/aiComponent/behaviorComponent/behaviors/iCozmoBehavior.h"

namespace Anki {

namespace Vision {
class Image;
}

namespace Vector {

class SnakeGame;
class SnakeGameSolver;

class BehaviorSnakeGame : public ICozmoBehavior
{
public:
  virtual ~BehaviorSnakeGame();

protected:

  // Enforce creation through BehaviorFactory
  friend class BehaviorFactory;
  explicit BehaviorSnakeGame(const Json::Value& config);

  virtual void GetBehaviorOperationModifiers(BehaviorOperationModifiers& modifiers) const override;
  virtual void GetAllDelegates(std::set<IBehavior*>& delegates) const override ;
  virtual void GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const override;

  virtual bool WantsToBeActivatedBehavior() const override;
  virtual void OnBehaviorActivated() override;
  virtual void OnBehaviorDeactivated() override;
  virtual void BehaviorUpdate() override;

private:

  void StartGame();
  void DrawGame( Vision::Image& image ) const;
  void AnimateDirection( uint8_t direction );
  void EndGame( const char* why );

  struct InstanceConfig {
    bool  wallyIdle = false;        // WallyOS idle version (the plain dev behavior keeps Anki's behavior)
    float maxGame_s = 75.0f;        // he gets bored after this long
    float quietBefore_s = 180.0f;   // nobody said "hey Wally" for this long
    float minGap_s = 3600.0f;       // at most this often, whichever dispatcher asks
  };

  struct DynamicVariables {
    std::unique_ptr<Vision::Image> image;
    std::unique_ptr<SnakeGame> game;
    std::unique_ptr<SnakeGameSolver> solver;
    unsigned int gameTicks = 0;
    bool lost = false;
    int  points = 0;
    float start_s = 0.0f;
    float nextLiftMove_s = 0.0f;
    bool  liftUp = false;
  };

  InstanceConfig _iConfig;
  DynamicVariables _dVars;

};

}
}

#endif
