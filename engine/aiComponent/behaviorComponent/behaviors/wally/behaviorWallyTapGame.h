/**
 * File: behaviorWallyTapGame.h
 *
 * Description: WallyOS. "Let's play the tap game": Wally parks with his cube under his lift and plays against you.
 *              The cube's four lights change colour every second or so. All four the same colour: tap the cube
 *              before his lift comes down on it. Three the same and one different is a fake: tapping on a fake (or
 *              any other round) gives the point to the other player. First to 5. During play only the cube's lights,
 *              its taps and his lift are used (no camera), so a game doesn't heat him up.
 **/

#ifndef __Engine_Behaviors_BehaviorWallyTapGame_H__
#define __Engine_Behaviors_BehaviorWallyTapGame_H__

#include "engine/aiComponent/behaviorComponent/behaviors/iCozmoBehavior.h"
#include "engine/components/cubes/cubeLights/cubeLightComponent.h"
#include "coretech/common/engine/objectIDs.h"

namespace Anki {
namespace Vector {

class ObservableObject;

class BehaviorWallyTapGame : public ICozmoBehavior
{
protected:
  friend class BehaviorFactory;
  explicit BehaviorWallyTapGame(const Json::Value& config);

public:
  virtual ~BehaviorWallyTapGame() override {}
  virtual bool WantsToBeActivatedBehavior() const override { return true; }

  // what kind of round the cube shows (also used by the scoring)
  enum class Round : uint8_t { Plain, Snap, Fake };

protected:
  virtual void GetBehaviorOperationModifiers(BehaviorOperationModifiers& modifiers) const override;
  virtual void GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const override {}
  virtual void GetAllDelegates(std::set<IBehavior*>& delegates) const override;
  virtual void InitBehavior() override;
  virtual void OnBehaviorActivated() override;
  virtual void OnBehaviorDeactivated() override;
  virtual void BehaviorUpdate() override;
  virtual void HandleWhileActivated(const EngineToGameEvent& event) override;

private:
  enum class Stage : uint8_t { Search, Approach, Ready, Play, Point, End };
  enum class Board : uint8_t { None, Score, YouWin, WallyWins };

  void TransitionToSearch();
  void TransitionToApproach();
  void StartGame();
  void NextRound(EngineTimeStamp_t now_ms);
  void WallyTaps(EngineTimeStamp_t now_ms);
  void Fidget(EngineTimeStamp_t now_ms);
  void ShowBoard(Board board, int flash, EngineTimeStamp_t now_ms);
  void DrawBoard(EngineTimeStamp_t now_ms);
  void LiftBackUp(EngineTimeStamp_t now_ms);
  void Point(bool toPlayer, EngineTimeStamp_t now_ms);
  void EndGame();
  void ShowLights(const std::array<u32, 4>& colors, u32 duration_ms);
  const ObservableObject* ClosestCube() const;
  bool CubeKnown() const;
  bool InPosition() const;
  void SayAndStop(const std::string& line);

  struct InstanceConfig {
    ICozmoBehaviorPtr searchBehavior;
  };
  struct DynamicVariables {
    Stage stage = Stage::Search;
    ObjectID cube;
    CubeLightComponent::AnimationHandle lightHandle = 0;
    bool lightsSent = false;
    int scorePlayer = 0;
    int scoreWally = 0;
    Round round = Round::Plain;
    EngineTimeStamp_t searchEnd_ms = 0;
    EngineTimeStamp_t nextChange_ms = 0;   // next colour change
    EngineTimeStamp_t wallyTapAt_ms = 0;   // when he starts his lift tap this round (0: he won't)
    EngineTimeStamp_t wallyLands_ms = 0;   // when his lift reaches the cube (0: not tapping)
    EngineTimeStamp_t wallyTapStart_ms = 0; // when his last tap started
    EngineTimeStamp_t ignoreTapsUntil_ms = 0; // the cube feels his own lift: not a player's tap
    EngineTimeStamp_t pauseUntil_ms = 0;
    EngineTimeStamp_t lastPlayerTap_ms = 0;
    bool roundDecided = false;
    int approachTries = 0;
    bool fidgeting = false;
    Board board = Board::None;
    int boardFlash = 0;                     // 1: the player's number flashes, 2: his
    EngineTimeStamp_t boardStart_ms = 0;
    EngineTimeStamp_t boardUntil_ms = 0;
    EngineTimeStamp_t liftUpAt_ms = 0;     // when his lift goes back up after a tap (0: not tapping)
    EngineTimeStamp_t nextFidget_ms = 0;
  };

  InstanceConfig _iConfig;
  DynamicVariables _dVars;
};

} // namespace Vector
} // namespace Anki

#endif
