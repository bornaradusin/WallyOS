/**
 * File: speechLevel.cpp
 *
 * Description: See speechLevel.h. From gdh / 1.6-claude (MR 7), used with thanks.
 **/

#include "cozmoAnim/textToSpeech/speechLevel.h"

#include "audioEngine/audioTools/streamingWaveDataInstance.h"

#include "util/logging/logging.h"

#include <algorithm>
#include <cmath>
#include <map>
#include <mutex>
#include <vector>

namespace Anki {
namespace Vector {
namespace Anim {
namespace SpeechLevel {

namespace {
  constexpr float kSlice_sec = 0.010f;

  struct Envelope {
    int sampleRate = 0;
    int samplesPerSlice = 0;
    double sumSquares = 0.0;   // of the slice being filled
    int count = 0;
    std::vector<float> rms;    // one per slice
    float peak = 0.f;
  };

  std::mutex s_lock;
  std::map<const AudioEngine::StreamingWaveDataInstance*, Envelope> s_envelopes;
  std::weak_ptr<AudioEngine::StreamingWaveDataInstance> s_active;
}

void Analyse(const AudioEngine::StreamingWaveDataInstance* stream,
             const short* samples, size_t numSamples, int sampleRate, int numChannels)
{
  if (stream == nullptr || samples == nullptr || sampleRate <= 0) {
    return;
  }
  const int channels = std::max(1, numChannels);
  std::lock_guard<std::mutex> lock(s_lock);
  auto& env = s_envelopes[stream];
  if (env.samplesPerSlice == 0) {
    env.sampleRate = sampleRate;
    env.samplesPerSlice = std::max(1, static_cast<int>(sampleRate * kSlice_sec));
  }
  for (size_t i = 0; i + channels <= numSamples; i += channels) {
    const float s = samples[i] / 32768.f;   // first channel is enough
    env.sumSquares += s * s;
    if (++env.count >= env.samplesPerSlice) {
      const float r = static_cast<float>(std::sqrt(env.sumSquares / env.count));
      env.rms.push_back(r);
      env.peak = std::max(env.peak, r);
      env.sumSquares = 0.0;
      env.count = 0;
    }
  }
}

void SetActive(const std::shared_ptr<AudioEngine::StreamingWaveDataInstance>& stream)
{
  std::lock_guard<std::mutex> lock(s_lock);
  s_active = stream;
}

void Forget(const AudioEngine::StreamingWaveDataInstance* stream)
{
  std::lock_guard<std::mutex> lock(s_lock);
  s_envelopes.erase(stream);
  auto active = s_active.lock();
  if (active.get() == stream) {
    s_active.reset();
  }
}

bool Current(float& level)
{
  level = 0.f;
  std::lock_guard<std::mutex> lock(s_lock);
  auto active = s_active.lock();
  // (The stream's IsPlayingStream() flag is never set by the audio library, so go by how
  // much of it has been played.)
  const size_t played = active ? active->GetNumberOfFramesPlayed() : 0;
  if (!active || played == 0) {
    return false;
  }
  const auto it = s_envelopes.find(active.get());
  if (it == s_envelopes.end() || it->second.samplesPerSlice == 0 || it->second.peak <= 0.f) {
    return false;
  }
  const auto& env = it->second;
  const size_t slice = played / static_cast<size_t>(env.samplesPerSlice);
  if (slice >= env.rms.size()) {
    return false;   // played to the end
  }
  {
    // Relative to the utterance's peak, a little compressed so quieter syllables still show.
    const float rel = std::min(1.f, env.rms[slice] / (0.7f * env.peak));
    level = std::sqrt(rel);
  }
  return true;
}

} // namespace SpeechLevel
} // namespace Anim
} // namespace Vector
} // namespace Anki
