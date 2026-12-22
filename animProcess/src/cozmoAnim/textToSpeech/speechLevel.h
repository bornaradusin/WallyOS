/**
 * File: speechLevel.h
 *
 * Description: How loud the robot's speech is right now, for the back lights.
 *              From gdh / 1.6-claude (MR 7), used with thanks.
 *
 *              As text-to-speech audio is produced (ahead of playback), its loudness is
 *              measured in 10 ms slices. While an utterance plays, Current() looks up the slice
 *              at the stream's playback position, so the level rises and falls with each
 *              syllable, in step with the sound.
 **/

#ifndef __Anki_Cozmo_SpeechLevel_H__
#define __Anki_Cozmo_SpeechLevel_H__

#include <cstddef>
#include <memory>

namespace Anki {
namespace AudioEngine {
  class StreamingWaveDataInstance;
}
namespace Vector {
namespace Anim {
namespace SpeechLevel {

  // Measure audio produced for a stream (called as samples are appended to it).
  void Analyse(const AudioEngine::StreamingWaveDataInstance* stream,
               const short* samples, size_t numSamples, int sampleRate, int numChannels);

  // The stream that is about to play / has finished (or was cancelled).
  void SetActive(const std::shared_ptr<AudioEngine::StreamingWaveDataInstance>& stream);
  void Forget(const AudioEngine::StreamingWaveDataInstance* stream);

  // True while speech is playing; level is 0..1 (loudness relative to the utterance's peak).
  bool Current(float& level);

} // namespace SpeechLevel
} // namespace Anim
} // namespace Vector
} // namespace Anki

#endif
