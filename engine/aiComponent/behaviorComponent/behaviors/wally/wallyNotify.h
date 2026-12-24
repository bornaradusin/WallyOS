/**
 * File: wallyNotify.h
 *
 * Description: WallyOS. Messages and announcements from wire-pod (Home Assistant): app intent
 *              intent_wally_notify, param "<kind>|<flags>|<text>" (kind message / announce / say, flags "" or
 *              "urgent", which changes nothing now: every notification plays right away). UserIntentComponent hands
 *              them here instead of making a user intent, so they can wait while he can't play them (a voice
 *              command, a cliff or being picked up, low battery); BehaviorWallyNotify plays them. Text is kept in
 *              memory only. See docs/wirepod-interface.md.
 **/

#ifndef __Engine_Behaviors_WallyNotify_H__
#define __Engine_Behaviors_WallyNotify_H__

#include <string>

namespace Anki {
namespace Vector {
namespace WallyNotify {

enum class Kind { Message, Announce, Say };

struct Item {
  Kind        kind = Kind::Message;
  bool        urgent = false;
  std::string text;
  float       received_s = 0.f;
};

const char* KindName(Kind kind);

// parse and queue a request; false (and a "dropped" event) if it is not valid
bool Push(const std::string& param);

// the next item, after dropping old ones (nullptr if none)
const Item* Front();
void Pop();

// tell wire-pod (POST /api-sdk/wally_event, see wallyEvent.h)
void Report(const Item& item, const char* result);

// while "Want me to read it for you?" is open, UserIntentComponent turns yes / no / unmatched / silence into
// wally_read_yes / wally_read_no / wally_read_none, so stock reactions (ReactToAffirmative...) don't take them
void SetReadPromptOpen(bool open);
bool ReadPromptOpen();

// plain ASCII for his screen font: accents dropped (e -> e), other characters '?'
std::string ToScreenText(const std::string& utf8);

} // namespace WallyNotify
} // namespace Vector
} // namespace Anki

#endif
