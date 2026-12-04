// Test-only instrumentation; production source is compiled unchanged.
#include <vector>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <limits>
#define private public
#include "ChorusEngine.h"
#undef private

static std::uint32_t randomState = 0x4fa319e1u;
static float noise() { randomState = 1664525u * randomState + 1013904223u; return (float)((double)(randomState >> 8) / 8388608.0 - 1.0) * .2f; }
static void append(std::uint64_t& hash, float value) { std::uint32_t bits; std::memcpy(&bits, &value, sizeof(bits)); for (int i=0; i<4; ++i) { hash ^= (bits >> (8*i)) & 255u; hash *= 1099511628211ULL; } }

int main(int argc, char** argv) {
    const bool shortMap = argc > 1 && std::strcmp(argv[1], "short") == 0;
    std::puts("kind,rate_hz,factor,mode,phase,minimum_source_step,minimum_delay_samples,maximum_delay_samples,ring_capacity,hash");
    for (int mode=1; mode<=4; ++mode) {
        anamorph::ChorusEngine e; e.prepare(768000); e.setWorkingRate(48000); e.setVoice(anamorph::ChorusEngine::Voice::Dimensional); e.setDimMode(mode); e.setDepth(.4f); e.setRate(.5f); e.setAmount(.5f); e.snapToTargets();
        randomState=0x4fa319e1u;
        std::uint64_t h=1469598103934665603ULL;
        for (int b=0; b<600; ++b) {
            if(b==120)e.setAmount(0); if(b==240)e.setAmount(.75f); if(b==360){e.reset(); e.snapToTargets();} if(b==450)e.setDimMode(mode);
            float l[128], r[128]; for(int i=0;i<128;++i){l[i]=noise();r[i]=.7f*noise()+.2f*l[i];} e.processBlock(l,r,128); for(int i=0;i<128;++i){append(h,l[i]);append(h,r[i]);}
        }
        std::printf("dimensional,48000,1,%d,,,,,,%016llx\n",mode,(unsigned long long)h);
    }
    for(int sr : {44100,48000,96000,192000}) for(int factor : {1,2,4,8}) for(float startPhase : {0.f,.125f,.25f,.375f,.5f,.625f,.75f,.875f}) {
        double wr=(double)sr*factor; anamorph::ChorusEngine e; e.prepare(wr); e.setWorkingRate(wr); e.setVoice(anamorph::ChorusEngine::Voice::Chorus); e.setRate(.05f); e.setDepth(0.f); e.setAmount(.5f); e.snapToTargets(); e.phase=startPhase;
        float prevL=0,prevR=0; bool first=true; double minstep=10., mindelay=1e9,maxdelay=-1.; int count=(int)(.050*wr); int split=count/3;
        for(int n=0;n<count;++n) {
            if(n==split){ e.setDepth(1.f); e.setRate(5.f); e.setAmount(1.f); }
            if(n==split*2){ e.setDepth(0.f); e.setRate(.05f); e.setAmount(0.f); }
            float phase=e.phase, l=.12f, r=-.05f; e.processBlock(&l,&r,1);
            const float base=(shortMap?4.f:8.f)*.001f*(float)wr; const double phaseRadians=6.2831853071795864769 * phase;
            float dL=base+e.currentDepth*(float)std::sin(phaseRadians); float dR=base+e.currentDepth*(float)std::cos(phaseRadians);
            mindelay=std::min(mindelay,(double)std::min(dL,dR));maxdelay=std::max(maxdelay,(double)std::max(dL,dR));
            if(!first)minstep=std::min(minstep,1.0-(double)std::max(dL-prevL,dR-prevR));
            first=false;prevL=dL;prevR=dR;
            if(!std::isfinite(l)||!std::isfinite(r)) return 2;
        }
        std::printf("trajectory,%d,%d,0,%.3f,%.9g,%.9g,%.9g,%d,\n",sr,factor,startPhase,minstep,mindelay,maxdelay,e.bufMask+1);
        if(minstep<=0 || mindelay<1 || maxdelay>=e.bufMask-1) return 3;
    }
    return 0;
}
