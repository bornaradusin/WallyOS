/**
 * File: wallyFriends.h
 *
 * Description: WallyOS 1.4.9, test feature (off by default, needs more testing). Robot friends: news about the
 *              other robots on the same wire-pod. wire-pod sends app intent intent_wally_friend, param
 *              "<kind>|<friend>|<detail>", only while "Robot friends" is on in its Test features and only to robots
 *              that are awake; UserIntentComponent hands it here. Kinds:
 *                awake    the friend woke up
 *                bedtime  the friend went to sleep
 *                miss     the friend has been away (offline) for hours
 *                home     the friend saw a person; detail = that person's name
 *                pet      the friend is being petted
 *                message  "Tell <name> ..." said to the friend; detail = the message
 *              The news waits in memory for a short while (a message for 3 hours, people seen 30 minutes, the rest a
 *              few minutes); BehaviorWallySayToFace instances with "friendEvent" tell it when someone is in front
 *              of him, otherwise it is dropped. Nothing is kept across a restart. See docs/wirepod-interface.md.
 **/

#ifndef __Engine_Behaviors_WallyFriends_H__
#define __Engine_Behaviors_WallyFriends_H__

#include <string>

namespace Anki {
namespace Vector {
namespace WallyFriends {

struct Item {
  std::string kind;
  std::string friendName;
  std::string detail;
  float       received_s = 0.f;
};

// persistent/wally/friends is "on" (wire-pod's Test features switch, sent as the setting friends=on)
bool Enabled(bool fresh = false);   // fresh: read the file now instead of the value from the last 5 s

// parse and queue a request; false if it is not valid or the feature is off
bool Push(const std::string& param);

// a fresh item of this kind is waiting
bool Has(const std::string& kind);

// takes the oldest fresh item of this kind out of the queue; false if there is none
bool Take(const std::string& kind, Item& out);

} // namespace WallyFriends
} // namespace Vector
} // namespace Anki

#endif
