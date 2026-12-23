/**
* File: speechRecognizerSystem.h
*
* Author: Jordan Rivas
* Created: 10/23/2018
*
* Description: Speech Recognizer System handles high level speech features, such as, locale and multiple triggers
*
* Copyright: Anki, Inc. 2018
*
*/

#ifndef __AnimProcess_VictorAnim_SpeechRecognizerSystem_H_
#define __AnimProcess_VictorAnim_SpeechRecognizerSystem_H_

#include "audioUtil/audioDataTypes.h"
#include <atomic>
#include <functional>
#include <memory>
#include <array>
#include <string>

namespace Anki {
  namespace AudioUtil {
    class SpeechRecognizer;
    struct SpeechRecognizerCallbackInfo;
  }
  namespace Vector {
    namespace Anim {
      class AnimContext;
    }
    class SpeechRecognizerPicovoice;
  }
}

namespace Anki {
namespace Vector {

class SpeechRecognizerSystem
{
public:


  SpeechRecognizerSystem(const Anim::AnimContext* context);
  
  ~SpeechRecognizerSystem();
  
  SpeechRecognizerSystem(const SpeechRecognizerSystem& other) = delete;
  SpeechRecognizerSystem& operator=(const SpeechRecognizerSystem& other) = delete;
  
  using TriggerWordDetectedCallback = std::function<void(const AudioUtil::SpeechRecognizerCallbackInfo& info)>;
  
  // Init Vector trigger detector
  // Note: This always happens at boot
  void InitVector(TriggerWordDetectedCallback callback);

  // Update recognizer audio
  // NOTE: Always call from the same thread
  void Update(const AudioUtil::AudioSample * audioData, unsigned int audioDataLen, bool vadActive);


private:

  std::unique_ptr<SpeechRecognizerPicovoice>  _victorTrigger;

  // WallyOS: the wake word detector only runs while the mic VAD hears something, so keep the last few hundred ms of
  // the skipped audio and give it to the detector first when the VAD wakes up (a soft "Hey" isn't cut off)
  static constexpr size_t kPreRollMaxChunks = 50;    // 500 ms of 10 ms chunks
  static constexpr size_t kPreRollChunkSamples = 160;
  std::array<std::array<AudioUtil::AudioSample, kPreRollChunkSamples>, kPreRollMaxChunks> _preRoll;
  size_t                                      _preRollHead = 0;   // next slot to write
  size_t                                      _preRollCount = 0;  // valid chunks
};


} // end namespace Vector
} // end namespace Anki

#endif // __AnimProcess_VictorAnim_SpeechRecognizerSystem_H_