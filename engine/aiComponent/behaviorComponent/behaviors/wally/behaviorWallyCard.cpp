/**
 * File: behaviorWallyCard.cpp
 *
 * Description: WallyOS. The date and his best snake score, on his screen and out loud (see behaviorWallyCard.h).
 **/

#include "engine/aiComponent/behaviorComponent/behaviors/wally/behaviorWallyCard.h"

#include "anki/cozmo/shared/cozmoConfig.h"
#include "clad/audio/audioEventTypes.h"
#include "coretech/common/engine/colorRGBA.h"
#include "coretech/common/engine/utils/timer.h"
#include "coretech/vision/engine/image.h"
#include "engine/actions/animActions.h"
#include "engine/actions/basicActions.h"
#include "engine/actions/compoundActions.h"
#include "engine/actions/sayTextAction.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/beiRobotInfo.h"
#include "engine/audio/engineRobotAudioClient.h"
#include "engine/components/animationComponent.h"
#include "engine/components/carryingComponent.h"
#include "osState/wallTime.h"
#include "util/fileUtils/fileUtils.h"
#include "util/logging/logging.h"

#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdlib>
#include <cstring>

namespace Anki {
namespace Vector {

namespace {
  const char* kCardKey = "card";
  const char* kBestFile = "/data/data/com.anki.victor/persistent/wally/snake_best";   // behaviorSnakeGame.cpp

  // eyes only, no motors (gen_fx.py): his eyes close before the card comes up, and open again with a smile after it
  const char* kEyesShut = "anim_wally_card_in_01";
  const char* kEyesOpen = "anim_wally_card_out_01";

  const float kHeadShow_deg = 30.f;
  const float kLiftLow_mm  = 32.f;
  const float kLiftFlick_mm = 45.f;    // well below his screen
  const float kWiggle_deg = 12.f;

  // seconds after the start
  const float kCardIn_s   = 0.4f;      // his eyes are shut by then (and stay shut in the clip until the card is up)
  const float kTear_s     = 1.3f;
  const float kTearLen_s  = 0.6f;
  const float kCountFrom_s = 0.6f;
  const float kCountLen_s = 1.8f;
  const float kCounted_s  = kCountFrom_s + kCountLen_s;
  const float kSlide_s    = 0.45f;     // card in and out
  const int   kMaxTicks   = 8;

  const char* kDays[]   = { "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday" };
  const char* kMonths[] = { "January", "February", "March", "April", "May", "June", "July", "August", "September",
                            "October", "November", "December" };

  using GE = AudioMetaData::GameEvent::GenericEvent;

  float Now() { return BaseStationTimer::getInstance()->GetCurrentTimeInSeconds(); }

  float EaseOut(float u)
  {
    u = std::min(1.f, std::max(0.f, u));
    return 1.f - (1.f - u) * (1.f - u) * (1.f - u);
  }

  std::string Ordinal(int n)
  {
    const char* end = "th";
    if( (n < 11) || (n > 13) ) {
      switch( n % 10 ) {
        case 1: end = "st"; break;
        case 2: end = "nd"; break;
        case 3: end = "rd"; break;
        default: break;
      }
    }
    return std::to_string(n) + end;
  }

  std::string Upper(std::string s)
  {
    std::transform(s.begin(), s.end(), s.begin(), [](unsigned char c) { return (char)std::toupper(c); });
    return s;
  }

  // 5x7 letters, one row per byte, leftmost pixel = bit 4
  struct Glyph { char c; u8 rows[7]; };
  const Glyph kFont[] = {
    { 'A', { 0x0e, 0x11, 0x11, 0x1f, 0x11, 0x11, 0x11 } },
    { 'B', { 0x1e, 0x11, 0x11, 0x1e, 0x11, 0x11, 0x1e } },
    { 'C', { 0x0e, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0e } },
    { 'D', { 0x1e, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1e } },
    { 'E', { 0x1f, 0x10, 0x10, 0x1e, 0x10, 0x10, 0x1f } },
    { 'F', { 0x1f, 0x10, 0x10, 0x1e, 0x10, 0x10, 0x10 } },
    { 'G', { 0x0e, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0f } },
    { 'H', { 0x11, 0x11, 0x11, 0x1f, 0x11, 0x11, 0x11 } },
    { 'I', { 0x0e, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0e } },
    { 'J', { 0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0c } },
    { 'L', { 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1f } },
    { 'M', { 0x11, 0x1b, 0x15, 0x15, 0x11, 0x11, 0x11 } },
    { 'N', { 0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11 } },
    { 'O', { 0x0e, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0e } },
    { 'P', { 0x1e, 0x11, 0x11, 0x1e, 0x10, 0x10, 0x10 } },
    { 'R', { 0x1e, 0x11, 0x11, 0x1e, 0x14, 0x12, 0x11 } },
    { 'S', { 0x0f, 0x10, 0x10, 0x0e, 0x01, 0x01, 0x1e } },
    { 'T', { 0x1f, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04 } },
    { 'U', { 0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0e } },
    { 'V', { 0x11, 0x11, 0x11, 0x11, 0x11, 0x0a, 0x04 } },
    { 'W', { 0x11, 0x11, 0x11, 0x15, 0x15, 0x1b, 0x11 } },
    { 'Y', { 0x11, 0x11, 0x0a, 0x04, 0x04, 0x04, 0x04 } },
    { '0', { 0x0e, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0e } },
    { '1', { 0x04, 0x0c, 0x04, 0x04, 0x04, 0x04, 0x0e } },
    { '2', { 0x0e, 0x11, 0x01, 0x02, 0x04, 0x08, 0x1f } },
    { '3', { 0x1f, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0e } },
    { '4', { 0x02, 0x06, 0x0a, 0x12, 0x1f, 0x02, 0x02 } },
    { '5', { 0x1f, 0x10, 0x1e, 0x01, 0x01, 0x11, 0x0e } },
    { '6', { 0x06, 0x08, 0x10, 0x1e, 0x11, 0x11, 0x0e } },
    { '7', { 0x1f, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08 } },
    { '8', { 0x0e, 0x11, 0x11, 0x0e, 0x11, 0x11, 0x0e } },
    { '9', { 0x0e, 0x11, 0x11, 0x0f, 0x01, 0x02, 0x0c } },
  };

  const Glyph* FindGlyph(char c)
  {
    for( const auto& g : kFont ) {
      if( g.c == c ) {
        return &g;
      }
    }
    return nullptr;
  }

  // anything outside the screen is cut off
  void Box(Vision::Image& img, int x, int y, int w, int h, u8 value)
  {
    const int x0 = std::max(0, x);
    const int x1 = std::min((int)img.GetNumCols(), x + w);
    const int y1 = std::min((int)img.GetNumRows(), y + h);
    for( int r = std::max(0, y); (r < y1) && (x0 < x1); ++r ) {
      std::memset(img.GetRow(r) + x0, value, (size_t)(x1 - x0));
    }
  }

  void Text(Vision::Image& img, const std::string& text, int centerX, int y, int scale, u8 value)
  {
    int x = centerX - ((int)text.size() * 6 - 1) * scale / 2;
    for( const char c : text ) {
      if( const Glyph* g = FindGlyph(c) ) {
        for( int r = 0; r < 7; ++r ) {
          for( int b = 0; b < 5; ++b ) {
            if( g->rows[r] & (0x10 >> b) ) {
              Box(img, x + b * scale, y + r * scale, scale, scale, value);
            }
          }
        }
      }
      x += 6 * scale;
    }
  }

  void CalendarPage(Vision::Image& img, const struct tm& day, int offsetY)
  {
    const bool tall = img.GetNumRows() > 90;    // 1.0: 184x96, 2.0: 160x80
    const int w = 118;
    const int h = (int)img.GetNumRows() - 10;
    const int cx = (int)img.GetNumCols() / 2;
    const int x = cx - w / 2;
    const int y = 5 + offsetY;
    Box(img, x - 2, y - 2, w + 4, h + 4, 0);
    Box(img, x, y, w, h, 56);
    Text(img, Upper(kDays[day.tm_wday]), cx, y + 3, 2, 255);
    Box(img, x, y + 18, w, 2, 255);
    Text(img, std::to_string(day.tm_mday), cx, y + (tall ? 24 : 23), tall ? 5 : 4, 255);
    Text(img, Upper(kMonths[day.tm_mon]), cx, y + h - 16, 2, 255);
  }
}

BehaviorWallyCard::BehaviorWallyCard(const Json::Value& config)
: ICozmoBehavior(config)
{
  const std::string card = config.get(kCardKey, "date").asString();
  ANKI_VERIFY((card == "date") || (card == "snakeBest"), "BehaviorWallyCard.BadCard", "%s", card.c_str());
  _iConfig.card = (card == "snakeBest") ? Card::SnakeBest : Card::Date;
}

BehaviorWallyCard::~BehaviorWallyCard()
{
}

void BehaviorWallyCard::GetBehaviorJsonKeys(std::set<const char*>& expectedKeys) const
{
  expectedKeys.insert(kCardKey);
}

void BehaviorWallyCard::AddLift(CompoundActionSequential& seq, float height_mm) const
{
  if( _dVars.canLift ) {
    seq.AddAction(new MoveLiftToHeightAction(height_mm), true);
  }
}

void BehaviorWallyCard::OnBehaviorActivated()
{
  _dVars = DynamicVariables();
  _dVars.start_s = Now();
  const auto& robot = GetBEI().GetRobotInfo();
  _dVars.canLift = !robot.GetCarryingComponent().IsCarryingObject();
  _dVars.canTurn = !robot.IsOnChargerPlatform() && !robot.IsOnChargerContacts() && !robot.IsPickedUp();

  // screen towards you, then the moves; actions that can't be done (arm held down) don't stop the rest
  auto* moves = new CompoundActionSequential();
  auto* start = new CompoundActionParallel();
  start->AddAction(new PlayAnimationAction(kEyesShut), true);    // the card's first picture ends this clip
  start->AddAction(new MoveHeadToAngleAction(DEG_TO_RAD(kHeadShow_deg)), true);
  moves->AddAction(start, true);

  if( _iConfig.card == Card::Date ) {
    if( !WallTime::getInstance()->GetApproximateLocalTime(_dVars.today) ) {
      delete moves;
      DelegateIfInControl(new SayTextAction("I don't know the date yet."));
      return;
    }
    // noon in plain calendar arithmetic, so no clock change can skip a day
    struct tm noon = _dVars.today;
    noon.tm_hour = 12;
    const time_t noon_s = timegm(&noon);
    const time_t before_s = noon_s - 24 * 60 * 60;
    gmtime_r(&noon_s, &_dVars.today);
    gmtime_r(&before_s, &_dVars.yesterday);
    _dVars.line = std::string("It's ") + kDays[_dVars.today.tm_wday] + ", the " + Ordinal(_dVars.today.tm_mday) +
                  " of " + kMonths[_dVars.today.tm_mon] + ".";
    moves->AddAction(new WaitAction(std::max(0.f, kTear_s - 0.55f)), true);
    AddLift(*moves, kLiftFlick_mm);
    AddLift(*moves, kLiftLow_mm);
  } else {
    const std::string saved = Util::FileUtils::ReadFile(kBestFile);
    _dVars.best = saved.empty() ? 0 : std::min(999, std::max(0, std::atoi(saved.c_str())));
    moves->AddAction(new WaitAction(kCounted_s - 0.4f), true);
    if( _dVars.best > 0 ) {
      _dVars.line = "My best snake score is " + std::to_string(_dVars.best) + "!";
      for( int i = 0; i < 2; ++i ) {
        AddLift(*moves, kLiftFlick_mm);
        if( _dVars.canTurn ) {
          moves->AddAction(new TurnInPlaceAction(DEG_TO_RAD(i ? -kWiggle_deg : kWiggle_deg), false), true);
        }
        AddLift(*moves, kLiftLow_mm);
      }
      moves->AddAction(new WaitAction(0.9f), true);   // let the win tune finish
    } else {
      _dVars.line = "I don't have a best score yet. Watch me play!";
      moves->AddAction(new MoveHeadToAngleAction(DEG_TO_RAD(-15.f)), true);
      moves->AddAction(new WaitAction(1.0f), true);
      moves->AddAction(new MoveHeadToAngleAction(DEG_TO_RAD(25.f)), true);
    }
  }

  _dVars.image.reset(new Vision::Image(FACE_DISPLAY_HEIGHT, FACE_DISPLAY_WIDTH, NamedColors::BLACK));
  PRINT_NAMED_WARNING("BehaviorWallyCard.Start", "%s", _iConfig.card == Card::Date ? "date" : "snake best");
  DelegateIfInControl(moves, [this](ActionResult) { Speak(); });
}

void BehaviorWallyCard::Speak()
{
  auto* say = new SayTextAction(_dVars.line);
  if( _iConfig.card == Card::Date ) {
    // small nods while he says it
    auto* nods = new CompoundActionSequential();
    for( int i = 0; i < 2; ++i ) {
      nods->AddAction(new WaitAction(0.6f), true);
      nods->AddAction(new MoveHeadToAngleAction(DEG_TO_RAD(kHeadShow_deg - 6.f)), true);
      nods->AddAction(new MoveHeadToAngleAction(DEG_TO_RAD(kHeadShow_deg)), true);
    }
    auto* both = new CompoundActionParallel();
    both->AddAction(say);
    both->AddAction(nods, true);
    DelegateIfInControl(both, [this](ActionResult) { Leave(); });
    return;
  }
  DelegateIfInControl(say, [this](ActionResult) { Leave(); });
}

void BehaviorWallyCard::Leave()
{
  // long enough to read, then the card goes away with a happy chirp and his head comes down
  auto* hold = new WaitAction(0.8f);
  DelegateIfInControl(hold, [this](ActionResult) {
    _dVars.leave_s = Now();
    if( (_iConfig.card == Card::Date) || (_dVars.best > 0) ) {
      GetBEI().GetRobotAudioClient().PostEvent(GE::Play__Robot_Vic_Sfx__Emote_Happy_Short,
                                               AudioMetaData::GameObjectType::Behavior);
    }
    DelegateIfInControl(new WaitAction(kSlide_s), [this](ActionResult) {
      // the screen stays black until the eyes clip takes over, so his eyes never pop in open
      if( _dVars.image != nullptr ) {
        std::memset(_dVars.image->GetDataPointer(), 0, _dVars.image->GetNumElements());
        GetBEI().GetAnimationComponent().DisplayFaceImage(*_dVars.image, 300, true);
        _dVars.image.reset();
      }
      auto* open = new CompoundActionParallel();
      open->AddAction(new PlayAnimationAction(kEyesOpen), true);
      open->AddAction(new MoveHeadToAngleAction(0.f), true);
      DelegateIfInControl(open);
    });
  });
}

void BehaviorWallyCard::OnBehaviorDeactivated()
{
  _dVars = DynamicVariables();
}

void BehaviorWallyCard::PlaySounds(float t)
{
  // timed with the picture: {when, sound}; one after another
  const int ticks = std::min(kMaxTicks, _dVars.best);
  for( ;; ) {
    float when = -1.f;
    GE sound = GE::Invalid;
    const int i = _dVars.sounds;
    if( _iConfig.card == Card::Date ) {
      if( i == 0 )      { when = kCardIn_s; sound = GE::Play__Robot_Vic_Sfx__Blackjack_Getin; }
      else if( i == 1 ) { when = kTear_s;   sound = GE::Play__Robot_Vic_Sfx__Blackjack_Swipe; }
    } else if( i == 0 ) {
      when = kCardIn_s; sound = GE::Play__Robot_Vic_Sfx__Blackjack_Spread;
    } else if( _dVars.best == 0 ) {
      if( i == 1 )      { when = 1.6f;      sound = GE::Play__Robot_Vic_Sfx__Emote_Sad_Short; }
    } else if( i <= ticks ) {
      // slower and slower, like the number on his screen
      when = kCountFrom_s + kCountLen_s * (1.f - std::cbrt(1.f - (float)i / (float)ticks));
      sound = GE::Play__Robot_Vic_Sfx__Blackjack_Deal;
    } else if( i == ticks + 1 ) {
      when = kCounted_s; sound = GE::Play__Robot_Vic_Sfx__Blackjack_Win;
    }
    if( (when < 0.f) || (t < when) ) {
      return;
    }
    ++_dVars.sounds;
    GetBEI().GetRobotAudioClient().PostEvent(sound, AudioMetaData::GameObjectType::Behavior);
  }
}

void BehaviorWallyCard::BehaviorUpdate()
{
  if( !IsActivated() || (_dVars.image == nullptr) ) {
    return;
  }
  const float now = Now();
  const float t = now - _dVars.start_s;
  PlaySounds(t);
  if( t < kCardIn_s ) {
    return;                         // his eyes, while the head goes up
  }
  float slide = 1.f - EaseOut((t - kCardIn_s) / kSlide_s);
  if( _dVars.leave_s >= 0.f ) {
    const float u = std::min(1.f, std::max(0.f, (now - _dVars.leave_s) / kSlide_s));
    slide = u * u;                  // gone at 1, then Leave() opens his eyes
  }

  auto& img = *_dVars.image;
  std::memset(img.GetDataPointer(), 0, img.GetNumElements());
  if( _iConfig.card == Card::Date ) {
    DrawDate(img, t, slide);
  } else if( _dVars.leave_s < 0.f ) {
    DrawSnake(img, t);
  }
  GetBEI().GetAnimationComponent().DisplayFaceImage(img, 1, true);
}

void BehaviorWallyCard::DrawDate(Vision::Image& img, float t, float slide) const
{
  const int rows = (int)img.GetNumRows();
  const int offset = (int)(slide * rows);
  CalendarPage(img, _dVars.today, offset);
  const float r = std::max(0.f, (t - kTear_s) / kTearLen_s);
  if( r < 1.f ) {
    CalendarPage(img, _dVars.yesterday, offset - (int)(r * r * (rows + 20)));
  }
}

void BehaviorWallyCard::DrawSnake(Vision::Image& img, float t) const
{
  const bool tall = img.GetNumRows() > 90;
  const int cell = 8;
  const int cols = (int)img.GetNumCols() / cell;
  const int rows = (int)img.GetNumRows() / cell;
  const int around = 2 * (cols + rows) - 4;
  const int steps = (int)((t - kCardIn_s) * 15.f);
  const int length = std::min(6 + steps / 3, around / 2);
  for( int i = 0; (i < length) && (i <= steps); ++i ) {
    // cell number (steps - i) along the edge, clockwise from the top left
    int p = (steps - i) % around;
    int x = 0, y = 0;
    if( p < cols )                          { x = p; }
    else if( (p -= cols) < rows - 1 )       { x = cols - 1; y = p + 1; }
    else if( (p -= rows - 1) < cols - 1 )   { x = cols - 2 - p; y = rows - 1; }
    else                                    { p -= cols - 1; y = rows - 2 - p; }
    Box(img, x * cell + 1, y * cell + 1, cell - 2, cell - 2, (u8)(255.f * (1.f - 0.6f * i / length)));
    if( i == 0 ) {
      Box(img, x * cell + 3, y * cell + 3, 2, 2, 0);   // his eye
    }
  }

  const int cx = (int)img.GetNumCols() / 2;
  Text(img, "BEST", cx, 11, 2, 190);
  const bool blinkOff = (t > kCounted_s) && (t < kCounted_s + 0.6f) && (((int)(t * 8.f)) % 2 == 1);
  if( !blinkOff ) {
    const int shown = (int)std::lround(_dVars.best * EaseOut((t - kCountFrom_s) / kCountLen_s));
    Text(img, std::to_string(shown), cx, tall ? 34 : 30, tall ? 6 : 5, 255);
  }
}

} // namespace Vector
} // namespace Anki
