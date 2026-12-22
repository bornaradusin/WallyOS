/**
* File: micDataTypes.h
*
* Author: Lee Crippen
* Created: 10/25/2017
*
* Description: Holds types associated with mic data processing.
*
* Copyright: Anki, Inc. 2017
*
*/

#ifndef __MicData_MicDataTypes_H_
#define __MicData_MicDataTypes_H_

#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>

namespace Anki {
namespace Vector {
namespace MicData {

  enum class MicDataType {
    Raw,
    Processed
  };

  static constexpr uint32_t kNumInputChannels               = 4;
  static constexpr uint32_t kSamplesPerBlockPerChannel      = 160;
  static constexpr uint32_t kSampleRateIncoming_hz          = 16000;
  static constexpr uint32_t kTimePerChunk_ms                = 10;
  static constexpr uint32_t kIncomingAudioChunkSize         = kSamplesPerBlockPerChannel * kNumInputChannels;
  static constexpr uint32_t kTriggerOverlapSize_ms          = 50;
  static constexpr uint32_t kTriggerLessOverlapSize_ms      = 0;
  static constexpr uint32_t kTriggerAudioLengthDebug_ms     = 2000; // We only hold onto more audio for FP testing during development
  static constexpr uint32_t kTriggerAudioLengthShipping_ms  = 2000; // WallyOS: was 750, holds the audio said during the earcon
  static constexpr uint32_t kStreamingTimeout_ms            = 8000 + kTriggerOverlapSize_ms; // WallyOS: was 6000
  static constexpr uint32_t kStreamingDefaultMinDuration_ms = 4000;

  // WallyOS: the longest question, 3-15 s, from the wire-pod robot page (persistent/wally/question_len);
  // kStreamingTimeout_ms (8 s) when it isn't set. Re-read at most every 2 s.
  inline uint32_t WallyQuestionLimit_ms()
  {
    static uint32_t sLimit_ms = kStreamingTimeout_ms;
    static std::chrono::steady_clock::time_point sReadAt{};
    const auto now = std::chrono::steady_clock::now();
    if( sReadAt == std::chrono::steady_clock::time_point{} || now - sReadAt > std::chrono::seconds(2) ) {
      sReadAt = now;
      sLimit_ms = kStreamingTimeout_ms;
      if( FILE* f = std::fopen("/data/data/com.anki.victor/persistent/wally/question_len", "r") ) {
        char buf[16] = {};
        if( std::fgets(buf, sizeof(buf), f) ) {
          const int s = std::atoi(buf);
          if( s >= 3 && s <= 15 ) { sLimit_ms = (uint32_t)s * 1000 + kTriggerOverlapSize_ms; }
        }
        std::fclose(f);
      }
    }
    return sLimit_ms;
  }
  static constexpr uint32_t kRawAudioPerBuffer_ms           = 1000;

  using DirectionIndex = uint16_t;
  using DirectionConfidence = int16_t;
  
  static constexpr DirectionIndex kFirstIndex = 0;
  static constexpr DirectionIndex kLastValidIndex = 11;
  static constexpr DirectionIndex kDirectionUnknown = 12;
  static constexpr DirectionIndex kLastIndex = kDirectionUnknown;
  static constexpr size_t kNumDirections = kLastIndex - kFirstIndex + 1;
  using DirectionConfidences = std::array<float, kNumDirections>;

  struct MicDirectionData
  {
    DirectionIndex        winningDirection = 0;
    DirectionConfidence   winningConfidence = 0;
    DirectionIndex        selectedDirection = 0;
    DirectionConfidence   selectedConfidence = 0;
    DirectionConfidences  confidenceList{};
    int                   activeState = 0;
    float                 latestPowerValue = 0.f;
    float                 latestNoiseFloor = 0.f;
  };
} // namespace MicData
} // namespace Vector
} // namespace Anki

#endif // __MicData_MicDataTypes_H_
