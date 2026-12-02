#pragma once

#include "dsp/ChorusEngine.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <limits>
#include <vector>

namespace chorus_centre_tests
{
// The REF8 parent retains the original dry/wet trajectory test. This Side
// variant replaces its incompatible gain-law assertion with an independent
// frozen-phase delay/filter oracle and adds warm-history and stereo controls.
constexpr double centreMs = 4.0;
constexpr double pi = 3.14159265358979323846;

inline int pow2 (int n) { int p = 1; while (p < n) p <<= 1; return p; }
inline void test()
{
    std::printf ("ADR-0078 SIDE4-200: tap trajectories, single filter and history\n");
    struct Spec { double host; int factor, block; };
    const Spec specs[] = { {44100,1,64}, {48000,2,32}, {48000,1,128},
                           {96000,4,256}, {192000,8,512} };
    double largestOracleError=0.0,largestMidResidual=0.0;
    for (const auto& spec : specs)
    {
        const double sr = spec.host * spec.factor;
        const int block = spec.block * spec.factor;
        const int ringSize = pow2 ((int) std::ceil (0.030 * spec.host * 8.0) + 9);
        const int mask = ringSize - 1;
        for (float depth : {0.0f, 0.25f, 0.5f, 0.75f, 1.0f})
        for (int phaseIndex = 0; phaseIndex < 8; ++phaseIndex)
        {
            anamorph::ChorusEngine c;
            c.prepare (spec.host * 8.0); c.setWorkingRate (sr);
            c.setDepth (depth); c.setAmount (0.5f); c.setRate (5.0f); c.snapToTargets();
            const int before = (int) std::round (sr * (double) phaseIndex / 40.0);
            std::vector<float> l ((size_t) block), r ((size_t) block);
            for (int done=0; done<before; done+=block)
            {
                const int n=std::min(block,before-done);
                std::fill_n(l.data(),n,0.0f); std::fill_n(r.data(),n,0.0f);
                c.processBlock(l.data(),r.data(),n);
            }
            float phase=0.0f; const float inc=5.0f/(float)sr;
            for (int i=0;i<before;++i) { phase+=inc; if (phase>=1.0f) phase-=1.0f; }
            c.setRate (0.0f);
            const float base=4.0f*0.001f*(float)sr;
            const float excursion=(0.3f+1.7f*depth)*0.001f*(float)sr;
            const float dL=base+excursion*(float)std::sin(2*pi*(double)phase);
            const float dR=base+excursion*(float)std::cos(2*pi*(double)phase);
            const bool valid = std::min(dL,dR)>1.0f && std::max(dL,dR)<0.030*sr-1.0;
            check (valid, "Side Chorus delay reads fit interpolation and ring bounds");
            const int total=(int)std::ceil(sr*0.035);
            const int impulseIndex=before&mask;
            const double k=std::tan(pi*200.0/sr), feed=1.0/(1.0+k), pole=(1.0-k)/(1.0+k);
            double previousInput=0.0,previousOutput=0.0,maxError=0.0,sumError=0.0,maxMidError=0.0,expectedEnergy=0.0,actualEnergy=0.0;
            for (int done=0;done<total;done+=block)
            {
                const int count=std::min(block,total-done);
                std::fill_n(l.data(),count,0.0f);std::fill_n(r.data(),count,0.0f);
                if (done==0) l[0]=r[0]=0.25f;
                c.processBlock(l.data(),r.data(),count);
                for(int i=0;i<count;++i)
                {
                    const int n=done+i,write=(before+n)&mask;
                    const auto impulseAt = [write,mask,impulseIndex](float delay)
                    {
                        const float position=(float)write-delay;
                        const int i0=(int)std::floor(position),i1=i0+1;
                        const float fraction=position-(float)i0;
                        const float v0=(i0&mask)==impulseIndex ? 0.25f : 0.0f;
                        const float v1=(i1&mask)==impulseIndex ? 0.25f : 0.0f;
                        return v0+fraction*(v1-v0);
                    };
                    const double side=0.5*((double)impulseAt(dL)-(double)impulseAt(dR));
                    const double filtered=feed*(side-previousInput)+pole*previousOutput;
                    previousInput=side;previousOutput=filtered;
                    const float dry=n==0 ? 0.25f : 0.0f;
                    const float effect=(float)(0.5*filtered);
                    const float expectedL=dry+effect,expectedR=dry-effect;
                    sumError+=std::abs((double)l[(size_t)i]-expectedL)+std::abs((double)r[(size_t)i]-expectedR);
                    maxError=std::max({maxError,std::abs((double)l[(size_t)i]-expectedL),std::abs((double)r[(size_t)i]-expectedR)});
                    maxMidError=std::max(maxMidError,std::abs(0.5*((double)l[(size_t)i]+r[(size_t)i])-dry));
                    expectedEnergy+=(double)effect*effect;
                    const double actual=0.5*((double)l[(size_t)i]-r[(size_t)i]); actualEnergy+=actual*actual;
                }
            }
            if (sumError>0.00005 || maxMidError>0.000001)
                std::printf("  sr %.0f depth %.2f phase %d: sum oracle %.9g, mid %.9g\n",sr,(double)depth,phaseIndex,sumError,maxMidError);
            largestOracleError=std::max(largestOracleError,maxError);
            largestMidResidual=std::max(largestMidResidual,maxMidError);
            check (sumError<0.00005, "Side tap centres, excursion, phase and 200 Hz filter match the summed-error impulse oracle");
            check (maxMidError<0.000001, "Side output preserves mono input within measured float precision");
            check (expectedEnergy<1.0e-12 ? actualEnergy<1.0e-9 : actualEnergy>expectedEnergy*0.9,
                   "Side impulse oracle is non-vacuous or reaches its expected zero");
        }
    }
    std::printf("  maximum oracle error %.9g; maximum Mid residual %.9g\n",largestOracleError,largestMidResidual);

    // Preserve the old test's 25/50/75% gain coverage for the new Side law.
    {
        std::vector<float> referenceL,referenceR;
        for(float amount : {.25f,.5f,.75f,1.0f})
        {
            anamorph::ChorusEngine c;c.prepare(48000.0*8);c.setWorkingRate(48000);c.setRate(0.0f);c.setDepth(.5f);c.setAmount(amount);c.snapToTargets();
            std::vector<float> l(2048,0.0f),r(2048,0.0f);l[0]=r[0]=.25f;c.processBlock(l.data(),r.data(),(int)l.size());
            if(referenceL.empty()){referenceL=l;referenceR=r;}
            else
            {
                double error=0.0,energy=0.0;const double gain=(double)amount/.25;
                for(size_t i=0;i<l.size();++i){const double dry=i==0?.25:0.;const double el=dry+gain*((double)referenceL[i]-dry),er=dry+gain*((double)referenceR[i]-dry);error+=std::abs((double)l[i]-el)+std::abs((double)r[i]-er);energy+=std::abs(el-dry)+std::abs(er-dry);}
                check(error<0.00005 && energy>0.01,"Side Amount gain scales the frozen response at 25/50/75/100%");
            }
        }
    }

    // The parked Side path must still warm the filter and delay history.
    {
        constexpr double sr=48000.0; constexpr int block=128;
        anamorph::ChorusEngine parked,active;
        for (auto* c : {&parked,&active}) { c->prepare(sr*8);c->setWorkingRate(sr);c->setRate(.5f);c->setDepth(.5f); }
        parked.setAmount(0.0f);active.setAmount(.5f);parked.snapToTargets();active.snapToTargets();
        std::vector<float> l(block),r(block),a(block),b(block);bool identical=true;
        for(int t=0;t<100;++t)
        {
            for(int i=0;i<block;++i)
            {
                const auto index=(size_t)i;
                l[index]=a[index]=.13f*std::sin((float)(t*block+i)*.073f);
                r[index]=b[index]=.1f*std::cos((float)(t*block+i)*.031f);
            }
            const auto origL=l,origR=r;parked.processBlock(l.data(),r.data(),block);active.processBlock(a.data(),b.data(),block);
            identical &= std::memcmp(l.data(),origL.data(),block*sizeof(float))==0 && std::memcmp(r.data(),origR.data(),block*sizeof(float))==0;
        }
        check(identical,"Amount-zero Side output is bit-identical while the effect history warms");
        parked.setAmount(.5f);parked.snapToTargets();active.snapToTargets();double err=0.0;
        for(int t=0;t<20;++t)
        {
            for(int i=0;i<block;++i)
            {
                const auto index=(size_t)i;
                l[index]=a[index]=.11f*std::sin((float)(t*block+i)*.041f);
                r[index]=b[index]=.09f*std::cos((float)(t*block+i)*.019f);
            }
            parked.processBlock(l.data(),r.data(),block);active.processBlock(a.data(),b.data(),block);
            for(int i=0;i<block;++i)
            {
                const auto index=(size_t)i;
                err=std::max({err,std::abs((double)l[index]-a[index]),std::abs((double)r[index]-b[index])});
            }
        }
        check(err<1.0e-6,"Re-engagement matches a continuously warm Side filter");
    }
    // Signed zeros remain bit-identical in the parked path.
    {
        anamorph::ChorusEngine c;c.prepare(48000.0*8);c.setWorkingRate(48000);c.setAmount(0.0f);c.snapToTargets();
        std::vector<float> l(512),r(512);
        for(size_t i=0;i<l.size();++i){l[i]=(i&1)?-0.0f:0.0f;r[i]=(i&1)?0.0f:-0.0f;}
        const auto a=l,b=r;c.processBlock(l.data(),r.data(),(int)l.size());
        check(std::memcmp(l.data(),a.data(),l.size()*sizeof(float))==0 && std::memcmp(r.data(),b.data(),r.size()*sizeof(float))==0,
              "Parked Side path preserves positive and negative zero bit patterns");
    }
    // A poisoned wet read must not permanently poison the single filter state.
    {
        anamorph::ChorusEngine c;c.prepare(48000.0*8);c.setWorkingRate(48000);c.setRate(.5f);c.setDepth(.5f);c.setAmount(.5f);c.snapToTargets();
        std::vector<float> l(8192,0.0f),r(8192,0.0f);l[0]=std::numeric_limits<float>::quiet_NaN();
        c.processBlock(l.data(),r.data(),(int)l.size());bool finite=true;
        for(size_t i=4096;i<l.size();++i)finite &= std::isfinite(l[i]) && std::isfinite(r[i]);
        check(finite,"Side filter state recovers after a non-finite delayed read");
    }
    // A Side-dominant anti-phase input has zero Mid and creates no new Side.
    {
        anamorph::ChorusEngine c;c.prepare(48000.0*8);c.setWorkingRate(48000);c.setRate(.5f);c.setDepth(.5f);c.setAmount(1.0f);c.snapToTargets();
        std::vector<float> l(4096),r(4096);for(size_t i=0;i<l.size();++i){l[i]=.1f*std::sin((float)i*.03f);r[i]=-l[i];}
        const auto a=l,b=r;c.processBlock(l.data(),r.data(),(int)l.size());
        check(std::memcmp(l.data(),a.data(),l.size()*sizeof(float))==0 && std::memcmp(r.data(),b.data(),r.size()*sizeof(float))==0,
              "Side-dominant anti-phase stereo input is preserved");
    }
    // Floating-point channel additions need not produce a bit-exact Mid.
    {
        anamorph::ChorusEngine c;c.prepare(48000.0*8);c.setWorkingRate(48000);c.setRate(.5f);c.setDepth(.8f);c.setAmount(.75f);c.snapToTargets();
        std::vector<float> l(32768),r(32768);
        for(size_t i=0;i<l.size();++i){l[i]=.31f*std::sin((float)i*.073f)+.11f*std::cos((float)i*.013f);r[i]=.23f*std::cos((float)i*.037f);}
        const auto a=l,b=r;c.processBlock(l.data(),r.data(),(int)l.size());
        double maxResidual=0.0,maxChange=0.0;
        for(size_t i=0;i<l.size();++i){maxResidual=std::max(maxResidual,std::abs(.5*((double)l[i]+r[i]-(double)a[i]-b[i])));maxChange=std::max(maxChange,std::abs((double)l[i]-a[i]));}
        std::printf("  stereo input Mid residual %.9g, maximum channel change %.9g\n",maxResidual,maxChange);
        check(maxResidual<1.0e-6 && maxChange>1.0e-4,"Stereo Mid residual remains bounded and the Side effect is active");
    }
}
}
