#pragma once

static void testRmsOverflowPreservesClip()
{
    std::puts ("Test 19: finite-square recovery preserves the RMS clip");
    constexpr int block = 64;
    for (int lane : { 0, 1 })
        for (float sample : { 1.0e20f, std::numeric_limits<float>::infinity(),
                              std::numeric_limits<float>::quiet_NaN(), .25f })
        {
            anamorph::StereoLevel meter;
            meter.prepare (48000.);
            float left[block] {}, right[block] {};
            (lane == 0 ? left : right)[block - 1] = sample;
            meter.process (left, right, block);
            meter.publish();
            const bool clips[] { meter.getRmsClipL(), meter.getRmsClipR() };
            const bool expected = std::isfinite (sample) && sample > 1.0f;
            check (clips[lane] == expected && ! clips[1 - lane],
                   "RMS clip reflects the finite overflow on its own lane only");
            check (std::isfinite (meter.getRmsNumL()) && std::isfinite (meter.getRmsNumR()),
                   "RMS clip publication leaves both held numbers finite");

            meter.resetHold();
            left[block - 1] = right[block - 1] = 0.0f;
            meter.process (left, right, block);
            meter.publish();
            check (! meter.getRmsClipL() && ! meter.getRmsClipR(),
                   "RMS clip clears after the existing hold reset");
        }
}
