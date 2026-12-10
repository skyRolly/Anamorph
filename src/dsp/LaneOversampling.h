#pragma once

#include <array>
#include <juce_dsp/juce_dsp.h>

namespace anamorph
{
// Each filter owns only one history. Their working samples are passed to
// the existing stereo algorithm as one block with a single control clock.
class LaneOversampling
{
public:
    explicit LaneOversampling (size_t log2Factor)
        : lane { juce::dsp::Oversampling<float> (1, log2Factor, filter, true, true),
                 juce::dsp::Oversampling<float> (1, log2Factor, filter, true, true) }
    {
    }

    void initProcessing (size_t blockSize)
    {
        for (auto& oversampler : lane)
            oversampler.initProcessing (blockSize);
    }

    void reset() noexcept
    {
        for (auto& oversampler : lane)
            oversampler.reset();
    }

    void resetLane (size_t channel) noexcept { lane[channel].reset(); }

    float getLatencyInSamples() const noexcept { return lane[0].getLatencyInSamples(); }
    size_t getOversamplingFactor() const noexcept { return lane[0].getOversamplingFactor(); }

    using Block = juce::dsp::AudioBlock<float>;

    std::array<Block, 2> processSamplesUp (const Block& block) noexcept
    {
        return { lane[0].processSamplesUp (block.getSingleChannelBlock (0)),
                 lane[1].processSamplesUp (block.getSingleChannelBlock (1)) };
    }

    void processSamplesDown (const Block& block) noexcept
    {
        auto left = block.getSingleChannelBlock (0);
        auto right = block.getSingleChannelBlock (1);
        lane[0].processSamplesDown (left);
        lane[1].processSamplesDown (right);
    }

private:
    static constexpr auto filter = juce::dsp::Oversampling<float>::filterHalfBandPolyphaseIIR;
    std::array<juce::dsp::Oversampling<float>, 2> lane;
};
}
