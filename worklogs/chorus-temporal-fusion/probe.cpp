#include "ChorusEngine.h"

#ifdef CHORUS_FULL_PROBE
#include "PluginProcessor.h"
#include "AnamorphEngine.h"
#endif

#include <algorithm>
#include <array>
#include <cstddef>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <type_traits>
#include <vector>

namespace
{
struct Case
{
    std::string name, layer, file, event;
    int rate = 0, block = 0, inputs = 0, os = 0, ms = 0, bands = 0, mono = 0, eventAt = 0;
    float amount = 0, depth = 0, speed = 0, mix = 0, width = 1, drive = 0;
};

using Frame = std::array<float, 2>;
using Audio = std::vector<Frame>;
static_assert (sizeof (Frame) == 8);

bool readCase (std::istream& in, Case& c)
{
    std::string line;
    if (! std::getline (in, line))
        return false;
    if (! line.empty() && line.back() == '\r')
        line.pop_back();

    std::istringstream fields (line);
    const auto read = [&] (auto& value)
    {
        std::string field;
        if (! std::getline (fields, field, '\t') || field.empty())
            return false;
        if constexpr (std::is_same_v<std::decay_t<decltype (value)>, std::string>)
        {
            value = field;
            return true;
        }
        else
        {
            std::istringstream number (field);
            return static_cast<bool> (number >> value) && number.eof();
        }
    };
    c.name.clear();
    if (! (read (c.name) && read (c.layer) && read (c.file) && read (c.rate)
           && read (c.block) && read (c.inputs) && read (c.amount) && read (c.depth)
           && read (c.speed) && read (c.mix) && read (c.os) && read (c.ms)
           && read (c.bands) && read (c.width) && read (c.drive) && read (c.mono)
           && read (c.event) && read (c.eventAt))
        || ! fields.eof() || c.rate < 1 || c.block < 1 || c.eventAt % c.block != 0)
        throw std::runtime_error ("Invalid scenario " + c.name);
    return true;
}

Audio readAudio (const std::string& file)
{
    std::ifstream in (file, std::ios::binary | std::ios::ate);
    const auto size = static_cast<std::streamoff> (in.tellg());
    if (size <= 0 || size % static_cast<std::streamoff> (sizeof (Frame)) != 0)
        throw std::runtime_error ("Invalid f32le input " + file);
    Audio frames (static_cast<std::size_t> (size) / sizeof (Frame));
    in.seekg (0);
    if (! in.read (reinterpret_cast<char*> (frames.data()), size))
        throw std::runtime_error ("Could not read " + file);
    return frames;
}

void writeAudio (const std::filesystem::path& file, const Audio& audio)
{
    std::ofstream out (file, std::ios::binary);
    out.write (reinterpret_cast<const char*> (audio.data()),
               static_cast<std::streamsize> (audio.size() * sizeof (Frame)));
    if (! out)
        throw std::runtime_error ("Could not write " + file.string());
}

float rampProgress (const Case& c, int frame)
{
    return std::clamp (static_cast<float> (frame - c.eventAt) / (0.15f * static_cast<float> (c.rate)), 0.0f, 1.0f);
}

void leaf (const Case& c, Audio& audio)
{
    anamorph::ChorusEngine chorus;
    // On the leaf route rate is the actual working rate, so a high rate directly
    // witnesses the internal clock without any resampling filters.
    chorus.prepare (c.rate);
    chorus.setWorkingRate (c.rate);
    chorus.setAmount (c.amount);
    chorus.setDepth (c.depth);
    chorus.setRate (c.speed);
#ifndef CHORUS_HISTORICAL
    if (c.event == "dimensional")
        chorus.setVoice (anamorph::ChorusEngine::Voice::Dimensional);
    if (c.event != "unsnapped")
        chorus.snapToTargets();
#endif
    std::vector<float> l (static_cast<std::size_t> (c.block)), r (l.size());
    for (int start = 0, n = static_cast<int> (audio.size()); start < n; start += c.block)
    {
        const int count = std::min (c.block, n - start);
        if (c.event == "depth-step" && start == c.eventAt)
            chorus.setDepth (1.0f);
        if (c.event == "rate-step" && start == c.eventAt)
            chorus.setRate (5.0f);
        if (c.event == "rate-ramp" && start >= c.eventAt)
            chorus.setRate (c.speed + (5.0f - c.speed) * rampProgress (c, start));
        if (c.event == "arm" && start == c.eventAt)
            chorus.setAmount (0.5f);
        auto* block = audio.data() + start;
        for (std::size_t i = 0; i < static_cast<std::size_t> (count); ++i)
        {
            l[i] = block[i][0];
            r[i] = c.inputs == 1 ? l[i] : block[i][1];
        }
        chorus.processBlock (l.data(), r.data(), count);
        for (std::size_t i = 0; i < static_cast<std::size_t> (count); ++i)
            block[i] = { l[i], r[i] };
    }
}

#ifdef CHORUS_FULL_PROBE
using anamorph::Algorithm;
using anamorph::AnamorphEngine;
using anamorph::EngineParameters;
using anamorph::OversampleFactor;

EngineParameters parameters (const Case& c)
{
    EngineParameters p;
    p.algorithm = c.event == "dimensional" ? Algorithm::Dimensional
                 : c.event == "factory" ? Algorithm::Velvet : Algorithm::Chorus;
    p.algoAmount = c.amount;
    p.chorusRate = c.speed;
    p.chorusDepth = c.depth;
    p.mix = c.mix;
    p.width = c.width;
    p.driveDb = c.drive;
    p.oversample = static_cast<OversampleFactor> (c.os);
    p.msMode = c.ms != 0;
    p.mbEnable = c.bands > 0;
    p.mbBands = std::max (1, c.bands);
    if (c.bands == 3)
    {
        p.mbWidthLow = 0.9f;
        p.mbWidthMid = 1.35f;
        p.mbWidthHiMid = 1.6f;
    }
    p.monoMakerEnable = c.mono != 0;
    p.dimMode = 2;
    return p;
}

void set (AnamorphAudioProcessor& proc, const char* id, float value)
{
    auto* param = proc.getAPVTS().getParameter (id);
    if (param == nullptr)
        throw std::runtime_error (std::string ("Missing parameter ") + id);
    param->setValueNotifyingHost (param->convertTo0to1 (value));
}

void setOversampling (AnamorphAudioProcessor& proc, int index)
{
    // InternalState serializes the 1-based combo ID. EngineParameters uses a
    // 0-based factor index. Check the decoded snapshot before measuring.
    auto state = proc.getInternal().copyState();
    state.setProperty (anamorph::iid::oversample, index + 1, nullptr);
    proc.getInternal().restoreState (state);
    if (static_cast<int> (proc.readEngineSnapshot().oversample) != index)
        throw std::runtime_error ("Oversampling snapshot does not match scenario");
}

void configure (AnamorphAudioProcessor& proc, const Case& c, const EngineParameters& p)
{
    auto layout = proc.getBusesLayout();
    layout.inputBuses.set (0, c.inputs == 1 ? juce::AudioChannelSet::mono()
                                           : juce::AudioChannelSet::stereo());
    if (! proc.setBusesLayout (layout))
        throw std::runtime_error ("Bus layout rejected");
    if (c.event != "factory")
    {
        set (proc, pid::advancedMode, 1.0f);
        set (proc, pid::algorithm, static_cast<float> (p.algorithm));
        set (proc, pid::amount, p.algoAmount);
        set (proc, pid::chorusRate, p.chorusRate);
        set (proc, pid::chorusDepth, p.chorusDepth);
        set (proc, pid::mix, p.mix);
        set (proc, pid::width, p.width);
        set (proc, pid::drive, p.driveDb);
        set (proc, pid::msMode, p.msMode ? 1.0f : 0.0f);
        set (proc, pid::mbEnable, p.mbEnable ? 1.0f : 0.0f);
        if (p.mbEnable)
        {
            // The public parameter is a 1...4 valued integer.
            set (proc, pid::mbBands, static_cast<float> (p.mbBands));
            set (proc, pid::mbWidthLow, p.mbWidthLow);
            set (proc, pid::mbWidthMid, p.mbWidthMid);
            set (proc, pid::mbWidthHiMid, p.mbWidthHiMid);
            set (proc, pid::mbWidthHigh, p.mbWidthHigh);
        }
        set (proc, pid::monoMakerOn, p.monoMakerEnable ? 1.0f : 0.0f);
        setOversampling (proc, c.os);
    }
    proc.setNonRealtime (true);
    proc.setRateAndBufferSizeDetails (c.rate, c.block);
    proc.prepareToPlay (c.rate, c.block);
}

class PlayHead final : public juce::AudioPlayHead
{
public:
    juce::Optional<PositionInfo> getPosition() const override { return position; }
    PositionInfo position;
};

void render (const Case& c, Audio& audio)
{
    juce::ScopedNoDenormals noDenormals;
    std::unique_ptr<AnamorphAudioProcessor> proc;
    std::unique_ptr<AnamorphEngine> engine;
    PlayHead playHead;
    auto p = parameters (c);
    if (c.layer == "processor")
    {
        proc = std::make_unique<AnamorphAudioProcessor>();
        configure (*proc, c, p);
        if (c.event == "transport")
            proc->setPlayHead (&playHead);
    }
    else if (c.layer == "engine")
    {
        engine = std::make_unique<AnamorphEngine>();
        engine->primeParameters (p);
        engine->prepare (c.rate, c.block);
    }
    else
    {
        throw std::runtime_error ("Unknown path " + c.layer);
    }

    const auto latency = [&] { return proc ? proc->getLatencySamples() : engine->getLatencySamples(); };
    const int latencyBefore = latency();
    juce::AudioBuffer<float> buffer (2, c.block);
    juce::MidiBuffer midi;
    for (int start = 0, n = static_cast<int> (audio.size()); start < n; start += c.block)
    {
        const int count = std::min (c.block, n - start);
        if (start == c.eventAt)
        {
            if (c.event == "reset")
            {
                if (proc) proc->reset();
                else engine->reset (AnamorphEngine::ResetScope::audioTailsOnly);
            }
            if (c.event == "arm")
            {
                p.algoAmount = 0.5f;
                if (proc) set (*proc, pid::amount, p.algoAmount);
            }
            if (c.event == "switch")
            {
                p.algorithm = Algorithm::Dimensional;
                if (proc) set (*proc, pid::algorithm, 3.0f);
            }
            if (c.event == "os-switch")
            {
                p.oversample = OversampleFactor::x8;
                if (proc) setOversampling (*proc, 3);
            }
            if (c.event == "mix-down")
            {
                p.mix = 0.0f;
                if (proc) set (*proc, pid::mix, 0.0f);
            }
        }
        if (proc && c.event == "transport")
        {
            const bool stopped = start >= c.eventAt && start < c.eventAt + 3*c.block;
            playHead.position.setIsPlaying (! stopped);
            playHead.position.setTimeInSamples (stopped ? c.eventAt : start);
        }

        buffer.setSize (2, count, false, false, true);
        auto* l = buffer.getWritePointer (0);
        auto* r = buffer.getWritePointer (1);
        auto* block = audio.data() + start;
        for (int i = 0; i < count; ++i)
        {
            l[i] = block[i][0];
            r[i] = c.inputs == 1 ? (proc ? 0.0f : l[i]) : block[i][1];
        }
        if (proc)
            proc->processBlock (buffer, midi);
        else
        {
            engine->setParameters (p);
            engine->process (buffer);
        }
        for (int i = 0; i < count; ++i)
            block[i] = { l[i], r[i] };
    }
    std::cout << c.name << '\t' << latencyBefore << '\t' << latency() << '\n';
    if (proc)
    {
        proc->setPlayHead (nullptr);
        proc->releaseResources();
    }
}
#endif
} // namespace

int main (int argc, char** argv)
{
    try
    {
        if (argc != 3)
            throw std::runtime_error ("Usage: probe CASES.tsv OUTPUT_DIRECTORY");
#ifdef CHORUS_FULL_PROBE
        juce::ScopedJuceInitialiser_GUI initialiser;
#endif
        std::ifstream cases (argv[1]);
        if (! cases)
            throw std::runtime_error ("Cannot open scenario manifest");
        const std::filesystem::path destination (argv[2]);
        std::filesystem::create_directories (destination);
        Case c;
        while (readCase (cases, c))
        {
            auto audio = readAudio (c.file);
            if (c.layer == "leaf")
                leaf (c, audio);
#ifdef CHORUS_FULL_PROBE
            else
                render (c, audio);
#else
            else
                throw std::runtime_error ("This executable only runs the leaf path");
#endif
            writeAudio (destination / (c.name + ".f32"), audio);
        }
    }
    catch (const std::exception& error)
    {
        std::cerr << error.what() << '\n';
        return 2;
    }
}
