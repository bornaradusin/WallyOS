/**
 * File: alexaImpl.h
 *
 * Description: WallyOS has no Alexa (from gdh / 1.6-claude). Anki's version of this class wrapped Amazon's AVS
 *              device SDK; no robot here ever signed in to Alexa, so the SDK and its libraries
 *              (about 1 MB on the robot) are gone. This stub keeps Alexa (alexa.h), which the
 *              rest of the anim process talks to, compiling: Alexa::CreateImpl never makes one,
 *              so none of these is ever called on a real object.
 *
 **/

#ifndef ANIMPROCESS_COZMO_ALEXAIMPL_H
#define ANIMPROCESS_COZMO_ALEXAIMPL_H

#include "audioUtil/audioDataTypes.h"
#include "util/helpers/noncopyable.h"

#include <cstdint>
#include <functional>
#include <string>

namespace Anki {
namespace Util {
  class Locale;
}
namespace Vector {

enum class AlexaAuthState : uint8_t;
enum class AlexaNetworkErrorType : uint8_t;
enum class AlexaUXState : uint8_t;
namespace Anim {
  class AnimContext;
}

class AlexaImpl : private Util::noncopyable
{
public:
  using InitCompleteCallback = std::function<void(bool initSuccessful)>;
  void Init( const Anim::AnimContext*, InitCompleteCallback&& completionCallback ) { completionCallback( false ); }
  bool IsInitialized() const { return false; }
  void Update() {}
  void SetLocale( const Util::Locale& ) {}
  void Logout() {}
  bool IsAlertActive() const { return false; }
  void StopAlert() {}
  void AddMicrophoneSamples( const AudioUtil::AudioSample* const, size_t ) {}
  uint64_t GetMicrophoneTotalNumSamples() const { return 0; }
  void NotifyOfTapToTalk() {}
  void NotifyOfWakeWord( uint64_t, uint64_t ) {}

  using OnAlexaAuthStateChanged = std::function<void(AlexaAuthState, const std::string&, const std::string&, bool)>;
  void SetOnAlexaAuthStateChanged( const OnAlexaAuthStateChanged& ) {}
  using OnAlexaUXStateChanged = std::function<void(AlexaUXState)>;
  void SetOnAlexaUXStateChanged( const OnAlexaUXStateChanged& ) {}
  using OnLogout = std::function<void(void)>;
  void SetOnLogout( const OnLogout& ) {}
  using OnNetworkError = std::function<void(AlexaNetworkErrorType)>;
  void SetOnNetworkError( const OnNetworkError& ) {}
  using OnNotificationsChanged = std::function<void(bool hasNotification)>;
  void SetOnNotificationsChanged( const OnNotificationsChanged& ) {}
  void RemoveCallbacksForShutdown() {}
  static void ConfirmShutdown() {}
};

} // namespace Vector
} // namespace Anki

#endif // ANIMPROCESS_COZMO_ALEXAIMPL_H
