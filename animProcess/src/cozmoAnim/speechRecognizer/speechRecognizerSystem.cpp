/**
 * File: speechRecognizerSystem.cpp
 *
 * Author: Jordan Rivas
 * Created: 10/23/2018
 *
 * Description: Speech Recognizer System handles high level speech features, such as, locale and multiple triggers
 *
 * Copyright: Anki, Inc. 2018
 *
 */

#include "cozmoAnim/speechRecognizer/speechRecognizerSystem.h"

#include "audioUtil/speechRecognizer.h"
#include "speechRecognizerPicovoice.h"                        // swapped in Picovoice
#include "util/console/consoleInterface.h"
#include "util/logging/logging.h"

#include <algorithm>


namespace Anki {
namespace Vector {

namespace {
#define LOG_CHANNEL "SpeechRecognizer"

// WallyOS: how much of the audio from before the mic VAD woke up is given to the wake word detector (0 = off)
CONSOLE_VAR_RANGED(uint, kTriggerPreRoll_ms, "MicData", 300, 0, 500);

} // namespace

SpeechRecognizerSystem::SpeechRecognizerSystem(const Anim::AnimContext*)
{
}

SpeechRecognizerSystem::~SpeechRecognizerSystem()
{
  if (_victorTrigger) {
    _victorTrigger->Stop();
  }
}

void SpeechRecognizerSystem::InitVector(TriggerWordDetectedCallback callback)
{
  if (_victorTrigger) {
    LOG_WARNING("SpeechRecognizerSystem.InitVector", "Victor Recognizer is already running");
    return;
  }

  _victorTrigger = std::make_unique<SpeechRecognizerPicovoice>();
  _victorTrigger->Init();
  _victorTrigger->SetCallback(std::move(callback));
}

void SpeechRecognizerSystem::Update(const AudioUtil::AudioSample * audioData, unsigned int audioDataLen, bool vadActive)
{
  // Update recognizer
  if (_victorTrigger && vadActive) {
    // WallyOS: first give it the audio skipped just before the VAD woke up (pre-roll)
    if (_preRollCount > 0) {
      const size_t wanted = std::min<size_t>(_preRollCount, kTriggerPreRoll_ms / 10);
      for (size_t i = wanted; i > 0; --i) {
        const size_t idx = (_preRollHead + kPreRollMaxChunks - i) % kPreRollMaxChunks;
        _victorTrigger->Update(_preRoll[idx].data(), (unsigned int)kPreRollChunkSamples);
      }
      _preRollCount = 0;
    }
    _victorTrigger->Update(audioData, audioDataLen);
  }
  else if (_victorTrigger && (audioDataLen == kPreRollChunkSamples) && (kTriggerPreRoll_ms > 0)) {
    std::copy(audioData, audioData + kPreRollChunkSamples, _preRoll[_preRollHead].begin());
    _preRollHead = (_preRollHead + 1) % kPreRollMaxChunks;
    _preRollCount = std::min(_preRollCount + 1, kPreRollMaxChunks);
  }
}

} // end namespace Vector
} // end namespace Anki
