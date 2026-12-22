/**
 * File: behaviorWallyPickedUp.cpp
 *
 * Description: WallyOS. Happy snuggle when picked up after "pick me up!", else the stock pickup reaction.
 **/

#include "engine/aiComponent/behaviorComponent/behaviors/wally/behaviorWallyPickedUp.h"

#include "engine/actions/animActions.h"
#include "engine/actions/compoundActions.h"
#include "engine/actions/sayTextAction.h"
#include "engine/aiComponent/behaviorComponent/behaviorContainer.h"
#include "engine/aiComponent/behaviorComponent/behaviorExternalInterface/behaviorExternalInterface.h"
#include "engine/aiComponent/behaviorComponent/behaviors/wally/behaviorWallyComeToHand.h"
#include "util/logging/logging.h"
#include "util/random/randomGenerator.h"

#define LOG_CHANNEL "Behaviors"

namespace Anki {
namespace Vector {

namespace {
  const char* kAnimSnuggle = "anim_wally_pickme_snuggle_01";
}

BehaviorWallyPickedUp::BehaviorWallyPickedUp(const Json::Value& config)
: ICozmoBehavior(config)
{
}

void BehaviorWallyPickedUp::InitBehavior()
{
  _stockReaction = GetBEI().GetBehaviorContainer().FindBehaviorByID(BEHAVIOR_ID(InitialPickupAnimation));
}

void BehaviorWallyPickedUp::GetAllDelegates(std::set<IBehavior*>& delegates) const
{
  if( _stockReaction != nullptr ) {
    delegates.insert(_stockReaction.get());
  }
}

bool BehaviorWallyPickedUp::WantsToBeActivatedBehavior() const
{
  return BehaviorWallyComeToHand::AskedToBePickedUp() ||
         (_stockReaction != nullptr && _stockReaction->WantsToBeActivated());
}

void BehaviorWallyPickedUp::OnBehaviorActivated()
{
  if( BehaviorWallyComeToHand::TakeAskedToBePickedUp() ) {
    PRINT_NAMED_WARNING("WallyPickedUp.Happy", "picked up after asking: snuggle");
    static const char* kYay[] = { "Yay!", "Hehe, hi!", "Yay, up!", "Wheee!" };
    const char* line = kYay[GetRNG().RandInt(4)];
    DelegateIfInControl(new CompoundActionParallel({ new PlayAnimationAction(kAnimSnuggle), new SayTextAction(line) }));
    return;
  }
  if( _stockReaction != nullptr && _stockReaction->WantsToBeActivated() ) {
    DelegateIfInControl(_stockReaction.get());
  }
}

} // namespace Vector
} // namespace Anki
