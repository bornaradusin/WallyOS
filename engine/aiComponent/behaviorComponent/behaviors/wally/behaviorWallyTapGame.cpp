/**
 * File: behaviorWallyTapGame.cpp
 *
 * Description: WallyOS. The tap game against Wally (see the header).
 *
 * Who was first: Wally's point is decided by his own timing (the moment his lift reaches the cube), like Anki's
 * Cube Spinner, because the cube doesn't reliably feel every lift tap. A cube tap before that moment is the
 * player's; taps from his own lift (just after it lands) are ignored.
 **/

#include "engine/aiComponent/behaviorComponent/behaviors/wally/behaviorWallyTapGame.h"
#include "engine/aiComponent/behaviorComponent/behaviors/wally/wallyPixelText.h"

#include <algorithm>
#include <array>

#include "clad/externalInterface/messageEngineToGame.h"
#include "clad/audio/audioEventTypes.h"
#include "clad/types/animationTrigger.h"
#include "clad/types/cubeAnimationTrigger.h"
#include "anki/cozmo/shared/cozmoConfig.h"
#include "coretech/common/engine/colorRGBA.h"
#include "coretech/common/engine/utils/timer.h"
#include "engine/actions/animActions.h"
#include "engine/actions/basicActions.h"
#include "engine/actions/compoundActions.h"
#include "engine/actions/driveToActions.h"
#include "engine/actions/sayTextAction.h"
#include "engine/aiComponent/behaviorComponent/behaviorContainer.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/beiRobotInfo.h"
#include "engine/blockWorld/blockWorld.h"
#include "engine/blockWorld/blockWorldFilter.h"
#include "engine/audio/engineRobotAudioClient.h"
#include "engine/components/animationComponent.h"
#include "engine/components/battery/batteryComponent.h"
#include "engine/components/cubes/cubeLights/cubeLightAnimation.h"
#include "util/console/consoleInterface.h"
#include "util/logging/logging.h"

#define LOG_CHANNEL "Behaviors"

namespace Anki {
namespace Vector {

namespace {
#define CONSOLE_GROUP "Wally.TapGame"
  CONSOLE_VAR(int, kWallyTapGamePointsToWin, CONSOLE_GROUP, 5);
  CONSOLE_VAR(int, kWallyTapGameReactMin_ms, CONSOLE_GROUP, 550);
  CONSOLE_VAR(int, kWallyTapGameReactMax_ms, CONSOLE_GROUP, 950);
  CONSOLE_VAR(int, kWallyTapGameEasePerPoint_ms, CONSOLE_GROUP, 90); // slower per point he is ahead
  CONSOLE_VAR(float, kWallyTapGameFallForFake, CONSOLE_GROUP, 0.17f);
  CONSOLE_VAR(int, kWallyTapGameLiftLand_ms, CONSOLE_GROUP, 250);    // from the start of his tap to the cube
  // a cube tap that arrives sooner than this after his tap starts can't be his own lift (it hasn't reached the
  // cube yet, and the cube's report takes a moment to arrive): it's the player's
  CONSOLE_VAR(int, kWallyTapGameOwnTapEarliest_ms, CONSOLE_GROUP, 150);
  // his gentle tap, Anki's anim_spinner_tap_01 heights (rest 92 mm, tap 81 mm, from the Cube Spinner parking spot)
  // but a slower drop than its 66 ms. Lower = harder. Adjustable live on the robot (engine console).
  CONSOLE_VAR(float, kWallyTapGameRestHeight_mm, CONSOLE_GROUP, 92.f);
  CONSOLE_VAR(float, kWallyTapGameTapHeight_mm, CONSOLE_GROUP, 78.f); // 81 (Anki) stopped ~2 mm short
  CONSOLE_VAR(float, kWallyTapGameTapDown_s, CONSOLE_GROUP, 0.09f);
  CONSOLE_VAR(float, kWallyTapGameTapUp_s, CONSOLE_GROUP, 0.15f);
#undef CONSOLE_GROUP

  const float kDistanceFromMarker_mm = 30.0f;
  const float kPreActionAngleTol_deg = 15.0f;
  const float kMaxDistanceFromCube_mm = kDistanceFromMarker_mm + 20.0f;
  const u32 kSearch_ms = 45000;
  const int kApproachTries = 3;
  const u32 kSnapWindow_ms = 2400;
  const u32 kPlainMin_ms = 1200;
  const u32 kPlainMax_ms = 1900;
  const u32 kPointPause_ms = 2200;
  const float kHesitateOdds = 0.12f;  // now and then he hesitates, like a person would
  const int kHesitateMin_ms = 250;
  const int kHesitateMax_ms = 500;
  const u32 kIgnoreOwnTap_ms = 1200;
  const u32 kIdleEnd_ms = 30 * 1000;           // nobody tapped for 30 s: the game ends (saves the cube battery)
  const float kSnapOdds = 0.22f;
  const float kFakeOdds = 0.14f;

  using GE = AudioMetaData::GameEvent::GenericEvent;
  const u32 kBoard_ms = 1500;      // scoreboard on his screen after a point (the pause is longer)
  const u32 kBoardFlash_ms = 900;  // the side that scored flashes this long
  const u32 kFinal_ms = 2000;      // "YOU WIN" / "WALLY WINS" before his win or sulk

  const u32 kOff = 0x00000000;
  const std::array<u32, 4> kColors = {{ 0xFF0000FF, 0x00FF00FF, 0x0000FFFF, 0xFFFF00FF }}; // red green blue yellow
}

BehaviorWallyTapGame::BehaviorWallyTapGame(const Json::Value& config)
  : ICozmoBehavior(config)
{
  SubscribeToTags({ EngineToGameTag::ObjectTapped });
}

void BehaviorWallyTapGame::GetBehaviorOperationModifiers(BehaviorOperationModifiers& modifiers) const
{
  modifiers.behaviorAlwaysDelegates = false;
  modifiers.wantsToBeActivatedWhenOnCharger = false; // the voice command drives him off the charger first
  modifiers.cubeConnectionRequirements = BehaviorOperationModifiers::CubeConnectionRequirements::RequiredManaged;
}

void BehaviorWallyTapGame::GetAllDelegates(std::set<IBehavior*>& delegates) const
{
  if( _iConfig.searchBehavior ) {
    delegates.insert(_iConfig.searchBehavior.get());
  }
}

void BehaviorWallyTapGame::InitBehavior()
{
  // Anki's "find your cube" search: checks where the cube was last seen, looks straight ahead, backs up and
  // looks again (the cube can be too close to see right after he drives off the charger), then search turns
  _iConfig.searchBehavior = GetBEI().GetBehaviorContainer().FindBehaviorByID(BEHAVIOR_ID(FindCube));
}

void BehaviorWallyTapGame::OnBehaviorActivated()
{
  _dVars = DynamicVariables();
  LOG_WARNING("BehaviorWallyTapGame.Start", "tap game");
  if( CubeKnown() ) {
    TransitionToApproach();
  } else {
    TransitionToSearch();
  }
}

void BehaviorWallyTapGame::OnBehaviorDeactivated()
{
  if( _dVars.lightsSent ) {
    GetBEI().GetCubeLightComponent().StopLightAnimAndResumePrevious(_dVars.lightHandle, _dVars.cube);
  }
}

const ObservableObject* BehaviorWallyTapGame::ClosestCube() const
{
  // only his cube: the charger is a located object too, and a plain filter would send him to park at it
  BlockWorldFilter filter;
  filter.AddFilterFcn(&BlockWorldFilter::IsLightCubeFilter);
  return GetBEI().GetBlockWorld().FindLocatedObjectClosestTo(GetBEI().GetRobotInfo().GetPose(), filter);
}

bool BehaviorWallyTapGame::CubeKnown() const
{
  return ClosestCube() != nullptr;
}

bool BehaviorWallyTapGame::InPosition() const
{
  if( !_dVars.cube.IsSet() ) {
    return false;
  }
  const auto* obj = GetBEI().GetBlockWorld().GetLocatedObjectByID(_dVars.cube);
  f32 distSq = 0;
  return (obj != nullptr) &&
         ComputeDistanceSQBetween(obj->GetPose(), GetBEI().GetRobotInfo().GetPose(), distSq) &&
         (distSq <= Util::Square(kMaxDistanceFromCube_mm + 45.0f)); // marker distance + half the cube
}

void BehaviorWallyTapGame::TransitionToSearch()
{
  _dVars.stage = Stage::Search;
  _dVars.searchEnd_ms = BaseStationTimer::getInstance()->GetCurrentTimeStamp() + kSearch_ms;
  if( _iConfig.searchBehavior && _iConfig.searchBehavior->WantsToBeActivated() ) {
    DelegateIfInControl(_iConfig.searchBehavior.get());
  }
}

void BehaviorWallyTapGame::TransitionToApproach()
{
  const auto* obj = ClosestCube();
  if( obj == nullptr ) {
    TransitionToSearch();
    return;
  }
  _dVars.cube = obj->GetID();
  _dVars.stage = Stage::Approach;
  auto* drive = new DriveToAlignWithObjectAction(_dVars.cube, kDistanceFromMarker_mm);
  drive->SetPreActionPoseAngleTolerance(DEG_TO_RAD(kPreActionAngleTol_deg));
  // lift up before driving in (as Anki's Cube Spinner): raised after parking, the lift catches on the cube
  DelegateIfInControl(new CompoundActionSequential({
    new MoveLiftToHeightAction(MoveLiftToHeightAction::Preset::HIGH_DOCK),
    drive
  }), [this](ActionResult result) {
    if( result == ActionResult::SUCCESS && InPosition() ) {
      // lift to the rest height over the cube (Anki's tap starts from 92 mm)
      DelegateIfInControl(new MoveLiftToHeightAction(kWallyTapGameRestHeight_mm, 4.f), [this]() { StartGame(); });
    } else if( ++_dVars.approachTries < kApproachTries ) {
      // his map often shifts just after he leaves the charger (the cube gets a new place): look it up again
      LOG_WARNING("BehaviorWallyTapGame.ApproachRetry", "try %d failed", _dVars.approachTries);
      _dVars.cube.UnSet();
      if( CubeKnown() ) {
        TransitionToApproach();
      } else {
        TransitionToSearch();
      }
    } else {
      SayAndStop("I can't reach my cube.");
    }
  });
}

void BehaviorWallyTapGame::SayAndStop(const std::string& line)
{
  LOG_WARNING("BehaviorWallyTapGame.Stop", "%s", line.c_str());
  _dVars.stage = Stage::End;
  CancelDelegates(false);
  DelegateIfInControl(new SayTextAction(line), [this]() { CancelSelf(); });
}

void BehaviorWallyTapGame::ShowLights(const std::array<u32, 4>& colors, u32 duration_ms)
{
  CubeLightAnimation::LightPattern p;
  p.name = "WallyTapGame";
  p.duration_ms = duration_ms;
  for( int i = 0; i < CubeLightAnimation::kNumCubeLEDs && i < 4; i++ ) {
    p.lights.onColors[i] = colors[i];
    p.lights.offColors[i] = colors[i];
    p.lights.onPeriod_ms[i] = duration_ms;
  }
  CubeLightAnimation::Animation anim;
  anim.push_back(p);
  auto& lights = GetBEI().GetCubeLightComponent();
  if( _dVars.lightsSent ) {
    lights.StopAndPlayLightAnim(_dVars.cube, _dVars.lightHandle, anim, "WallyTapGame");
  } else {
    _dVars.lightsSent = lights.PlayLightAnim(_dVars.cube, anim, {}, "WallyTapGame", _dVars.lightHandle);
  }
}

void BehaviorWallyTapGame::StartGame()
{
  const auto now = BaseStationTimer::getInstance()->GetCurrentTimeStamp();
  _dVars.stage = Stage::Ready;
  _dVars.lastPlayerTap_ms = now;
  ShowLights({{ kOff, kOff, kOff, kOff }}, 1200);
  _dVars.pauseUntil_ms = now + 1200; // "get ready": the lights go dark, then the first colours
  ShowBoard(Board::Score, 0, now);
  GetBEI().GetRobotAudioClient().PostEvent(GE::Play__Robot_Vic_Sfx__Blackjack_Getin, AudioMetaData::GameObjectType::Behavior);
  // say how to play; the first round waits until he has finished speaking
  DelegateIfInControl(new SayTextAction("Tap the cube when all four lights match!"), [this]() {
    const auto t = BaseStationTimer::getInstance()->GetCurrentTimeStamp();
    _dVars.pauseUntil_ms = t + 800;
    _dVars.lastPlayerTap_ms = t;
  });
}

void BehaviorWallyTapGame::NextRound(EngineTimeStamp_t now_ms)
{
  auto& rng = GetBEI().GetRobotInfo().GetRNG();
  std::array<u32, 4> c;
  const double r = rng.RandDbl();
  const u32 base = kColors[rng.RandIntInRange(0, 3)];
  if( r < kSnapOdds ) {
    _dVars.round = Round::Snap;
    c.fill(base);
  } else if( r < kSnapOdds + kFakeOdds ) {
    _dVars.round = Round::Fake;
    c.fill(base);
    u32 other = base;
    while( other == base ) {
      other = kColors[rng.RandIntInRange(0, 3)];
    }
    c[rng.RandIntInRange(0, 3)] = other;
  } else {
    _dVars.round = Round::Plain;
    // no 4-alike and no 3-alike: those mean snap and fake
    while( true ) {
      for( auto& x : c ) {
        x = kColors[rng.RandIntInRange(0, 3)];
      }
      int most = 0;
      for( const auto& a : c ) {
        int n = 0;
        for( const auto& b : c ) {
          n += (a == b);
        }
        most = std::max(most, n);
      }
      if( most < 3 ) {
        break;
      }
    }
  }
  const u32 dur = (_dVars.round == Round::Snap) ? kSnapWindow_ms : (u32)rng.RandIntInRange(kPlainMin_ms, kPlainMax_ms);
  ShowLights(c, dur + 200);
  _dVars.nextChange_ms = now_ms + dur;
  _dVars.roundDecided = false;
  _dVars.wallyTapAt_ms = 0;
  _dVars.wallyLands_ms = 0;
  const int ahead = std::max(0, _dVars.scoreWally - _dVars.scorePlayer);
  if( _dVars.round == Round::Snap ) {
    int react = rng.RandIntInRange(kWallyTapGameReactMin_ms, kWallyTapGameReactMax_ms) + ahead * kWallyTapGameEasePerPoint_ms;
    if( rng.RandDbl() < kHesitateOdds ) {
      react += rng.RandIntInRange(kHesitateMin_ms, kHesitateMax_ms);
    }
    _dVars.wallyTapAt_ms = now_ms + react;
  } else if( _dVars.round == Round::Fake && rng.RandDbl() < kWallyTapGameFallForFake ) {
    _dVars.wallyTapAt_ms = now_ms + rng.RandIntInRange(650, 1000); // he falls for it
  }
}

void BehaviorWallyTapGame::LiftBackUp(EngineTimeStamp_t now_ms)
{
  if( _dVars.liftUpAt_ms == 0 || now_ms < _dVars.liftUpAt_ms ) {
    return;
  }
  _dVars.liftUpAt_ms = 0;
  CancelDelegates(false);
  auto* up = new MoveLiftToHeightAction(kWallyTapGameRestHeight_mm, 4.f);
  up->SetDuration(kWallyTapGameTapUp_s);
  DelegateIfInControl(up);
}

void BehaviorWallyTapGame::ShowBoard(Board board, int flash, EngineTimeStamp_t now_ms)
{
  _dVars.board = board;
  _dVars.boardFlash = flash;
  _dVars.boardStart_ms = now_ms;
  _dVars.boardUntil_ms = now_ms + ((board == Board::Score) ? kBoard_ms : kFinal_ms);
}

void BehaviorWallyTapGame::DrawBoard(EngineTimeStamp_t now_ms)
{
  // the scoreboard on his screen, in his eye colour (his scan lines are added by the face drawer); his normal
  // eyes come back when it stops being sent. One small picture per tick, only in the pauses.
  if( _dVars.board == Board::None ) {
    return;
  }
  if( now_ms >= _dVars.boardUntil_ms ) {
    _dVars.board = Board::None;
    return;
  }
  using WallyPixelText::Box;
  using WallyPixelText::Text;
  Vision::Image img(FACE_DISPLAY_HEIGHT, FACE_DISPLAY_WIDTH, NamedColors::BLACK);
  const u8 on = 255;
  const int w = FACE_DISPLAY_WIDTH;
  const int h = FACE_DISPLAY_HEIGHT;
  if( _dVars.board == Board::Score ) {
    const u32 t = (u32)(now_ms - _dVars.boardStart_ms);
    const bool blinkOff = (t < kBoardFlash_ms) && ((t / 150) % 2 == 1);
    const int left = w / 4;
    const int right = w * 3 / 4;
    Text(img, "YOU", left, 8, 2, on);
    Text(img, "WALLY", right, 8, 2, on);
    if( !(blinkOff && _dVars.boardFlash == 1) ) {
      Text(img, std::to_string(_dVars.scorePlayer), left, 30, 7, on);
    }
    if( !(blinkOff && _dVars.boardFlash == 2) ) {
      Text(img, std::to_string(_dVars.scoreWally), right, 30, 7, on);
    }
    Box(img, w / 2 - 3, 42, 6, 6, on); // the colon
    Box(img, w / 2 - 3, 62, 6, 6, on);
  } else {
    const bool you = (_dVars.board == Board::YouWin);
    Text(img, you ? "YOU" : "WALLY", w / 2, h / 2 - 32, 4, on);
    Text(img, you ? "WIN" : "WINS", w / 2, h / 2 + 4, 4, on);
  }
  GetBEI().GetAnimationComponent().DisplayFaceImage(img, 1, true);
}

void BehaviorWallyTapGame::Fidget(EngineTimeStamp_t now_ms)
{
  // while he waits for the next round: a small lift bob or head tilt every couple of seconds, so he doesn't
  // look frozen with his lift up. Only when no tap of his is coming soon.
  if( IsControlDelegated() || now_ms < _dVars.nextFidget_ms || _dVars.wallyLands_ms != 0 ||
      (_dVars.wallyTapAt_ms != 0 && _dVars.wallyTapAt_ms < now_ms + 700) ) {
    return;
  }
  auto& rng = GetBEI().GetRobotInfo().GetRNG();
  _dVars.nextFidget_ms = now_ms + rng.RandIntInRange(1500, 3000);
  IActionRunner* move = nullptr;
  if( rng.RandDbl() < 0.5 ) {
    const float dip = (float)rng.RandIntInRange(4, 6); // stays above the cube (tap height 81)
    move = new CompoundActionSequential({
      new MoveLiftToHeightAction(kWallyTapGameRestHeight_mm - dip, 3.f),
      new MoveLiftToHeightAction(kWallyTapGameRestHeight_mm, 3.f)
    });
  } else {
    move = new MoveHeadToAngleAction(DEG_TO_RAD((float)rng.RandIntInRange(-8, 12)));
  }
  _dVars.fidgeting = true;
  DelegateIfInControl(move, [this]() { _dVars.fidgeting = false; });
}

void BehaviorWallyTapGame::WallyTaps(EngineTimeStamp_t now_ms)
{
  _dVars.wallyTapAt_ms = 0;
  _dVars.wallyTapStart_ms = now_ms;
  _dVars.wallyLands_ms = now_ms + kWallyTapGameLiftLand_ms;
  _dVars.ignoreTapsUntil_ms = _dVars.wallyLands_ms + kIgnoreOwnTap_ms; // from now: any cube tap is his own
  // a gentle tap of his own (Anki's anim_spinner_tap_01 slams the cube and knocks it or him out of place)
  // Down, then up after a fixed time: the lift stops on the cube before it reaches the down height, so waiting for
  // the down move to finish would leave it pressing on the cube (it did: he never lifted again)
  auto* down = new MoveLiftToHeightAction(kWallyTapGameTapHeight_mm, 4.f);
  down->SetDuration(kWallyTapGameTapDown_s);
  _dVars.fidgeting = false;
  CancelDelegates(false);
  DelegateIfInControl(down);
  _dVars.liftUpAt_ms = now_ms + (u32)(kWallyTapGameTapDown_s * 1000.f) + 120;
}

void BehaviorWallyTapGame::Point(bool toPlayer, EngineTimeStamp_t now_ms)
{
  _dVars.roundDecided = true;
  _dVars.wallyTapAt_ms = 0;
  _dVars.wallyLands_ms = 0;
  (toPlayer ? _dVars.scorePlayer : _dVars.scoreWally)++;
  LOG_WARNING("BehaviorWallyTapGame.Point", "%s (you %d, Wally %d)", toPlayer ? "player" : "wally",
              _dVars.scorePlayer, _dVars.scoreWally);
  const u32 g = kColors[1], rd = kColors[0];
  ShowLights(toPlayer ? std::array<u32, 4>{{ g, kOff, g, kOff }} : std::array<u32, 4>{{ kOff, rd, kOff, rd }}, kPointPause_ms);
  const bool gameOver = (_dVars.scorePlayer >= kWallyTapGamePointsToWin || _dVars.scoreWally >= kWallyTapGamePointsToWin);
  if( !gameOver ) {
    ShowBoard(Board::Score, toPlayer ? 1 : 2, now_ms);
    GetBEI().GetRobotAudioClient().PostEvent(toPlayer ? GE::Play__Robot_Vic_Sfx__Concentrate_Success
                                                      : GE::Play__Robot_Vic_Sfx__Scan_Face_Success,
                                             AudioMetaData::GameObjectType::Behavior);
  }
  if( _dVars.scorePlayer >= kWallyTapGamePointsToWin || _dVars.scoreWally >= kWallyTapGamePointsToWin ) {
    EndGame();
    return;
  }
  _dVars.stage = Stage::Point;
  _dVars.pauseUntil_ms = now_ms + kPointPause_ms;
}

void BehaviorWallyTapGame::EndGame()
{
  _dVars.stage = Stage::End;
  const bool wallyWon = _dVars.scoreWally > _dVars.scorePlayer;
  LOG_WARNING("BehaviorWallyTapGame.End", "%s won %d-%d", wallyWon ? "wally" : "player",
              std::max(_dVars.scoreWally, _dVars.scorePlayer), std::min(_dVars.scoreWally, _dVars.scorePlayer));
  if( _dVars.cube.IsSet() ) {
    if( _dVars.lightsSent ) {
      GetBEI().GetCubeLightComponent().StopLightAnimAndResumePrevious(_dVars.lightHandle, _dVars.cube);
      _dVars.lightsSent = false;
    }
    GetBEI().GetCubeLightComponent().PlayLightAnimByTrigger(_dVars.cube,
      wallyWon ? CubeAnimationTrigger::SpeedTapWin : CubeAnimationTrigger::SpeedTapLose);
  }
  CancelDelegates(false);
  const auto now = BaseStationTimer::getInstance()->GetCurrentTimeStamp();
  ShowBoard(wallyWon ? Board::WallyWins : Board::YouWin, 0, now);
  GetBEI().GetRobotAudioClient().PostEvent(wallyWon ? GE::Play__Robot_Vic_Sfx__Blackjack_Win
                                                    : GE::Play__Robot_Vic_Sfx__Blackjack_Lose,
                                           AudioMetaData::GameObjectType::Behavior);
  DelegateIfInControl(new WaitAction(kFinal_ms / 1000.f), [this, wallyWon]() {
    DelegateIfInControl(new TriggerAnimationAction(wallyWon ? AnimationTrigger::BlackJack_VictorWin
                                                            : AnimationTrigger::BlackJack_VictorLose),
                        [this]() { CancelSelf(); });
  });
}

void BehaviorWallyTapGame::BehaviorUpdate()
{
  if( !IsActivated() ) {
    return;
  }
  const auto now = BaseStationTimer::getInstance()->GetCurrentTimeStamp();
  DrawBoard(now);

  switch( _dVars.stage ) {
    case Stage::Search:
      if( CubeKnown() ) {
        CancelDelegates(false);
        TransitionToApproach();
      } else if( now > _dVars.searchEnd_ms || !IsControlDelegated() ) {
        SayAndStop("I can't find my cube.");
      }
      return;
    case Stage::Approach:
    case Stage::End:
      return;
    default:
      break;
  }

  // the game: stop on a low battery or when nobody has tapped for a while
  if( GetBEI().GetRobotInfo().GetBatteryLevel() == BatteryLevel::Low ) {
    SayAndStop("My battery is low. Let's play later.");
    return;
  }
  if( now > _dVars.lastPlayerTap_ms && now - _dVars.lastPlayerTap_ms > kIdleEnd_ms ) {
    LOG_WARNING("BehaviorWallyTapGame.Idle", "nobody tapped for 30 s");
    if( _dVars.scorePlayer == 0 && _dVars.scoreWally == 0 ) {
      SayAndStop("Okay, let's play later.");
    } else {
      EndGame();
    }
    return;
  }

  LiftBackUp(now); // also during the pause after a point (his point is decided while the lift is down)

  if( _dVars.stage == Stage::Ready || _dVars.stage == Stage::Point ) {
    if( now >= _dVars.pauseUntil_ms && !(_dVars.stage == Stage::Ready && IsControlDelegated()) ) {
      _dVars.stage = Stage::Play;
      NextRound(now);
    }
    return;
  }

  // Stage::Play
  if( !_dVars.roundDecided && _dVars.wallyTapAt_ms != 0 && now >= _dVars.wallyTapAt_ms ) {
    if( _dVars.fidgeting && IsControlDelegated() ) {
      CancelDelegates(false); // a small wait move never delays his tap
      _dVars.fidgeting = false;
    }
    if( !IsControlDelegated() ) {
      WallyTaps(now);
    }
  }
  Fidget(now);
  if( !_dVars.roundDecided && _dVars.wallyLands_ms != 0 && now >= _dVars.wallyLands_ms ) {
    // his lift reached the cube first: his point on a snap, the player's on a fake or plain round
    Point(_dVars.round != Round::Snap, now);
    return;
  }
  if( !_dVars.roundDecided && _dVars.wallyLands_ms == 0 && now >= _dVars.nextChange_ms ) {
    NextRound(now);
  }
}

void BehaviorWallyTapGame::HandleWhileActivated(const EngineToGameEvent& event)
{
  if( event.GetData().GetTag() != EngineToGameTag::ObjectTapped ) {
    return;
  }
  if( _dVars.stage != Stage::Play || _dVars.roundDecided || !_dVars.cube.IsSet() ||
      event.GetData().Get_ObjectTapped().objectID != _dVars.cube ) {
    return;
  }
  const auto now = BaseStationTimer::getInstance()->GetCurrentTimeStamp();
  const bool tooSoonToBeHis = (_dVars.wallyLands_ms != 0) &&
                              (now < _dVars.wallyTapStart_ms + kWallyTapGameOwnTapEarliest_ms);
  if( now < _dVars.ignoreTapsUntil_ms && !tooSoonToBeHis ) {
    // his own lift: from the moment his tap starts (the lift reaches the cube sooner than the cube's report
    // arrives) until it has settled
    LOG_WARNING("BehaviorWallyTapGame.Tap", "his own tap, ignored");
    return;
  }
  LOG_WARNING("BehaviorWallyTapGame.Tap", "player tap (%s round)",
              _dVars.round == Round::Snap ? "snap" : (_dVars.round == Round::Fake ? "fake" : "plain"));
  _dVars.lastPlayerTap_ms = now;
  // the player was first: a point on a snap, the other way round on a fake or plain round
  Point(_dVars.round == Round::Snap, now);
}

} // namespace Vector
} // namespace Anki
