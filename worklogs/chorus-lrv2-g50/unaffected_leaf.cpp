// Same-toolchain leaf control for unchanged Haas and Velvet processors.
#include "HaasProcessor.h"
#include "VelvetNoise.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
int main(int argc,char**argv)
{
    if(argc!=3)return 2;
    const double fs=std::atof(argv[1]);const int which=std::atoi(argv[2]);
    anamorph::HaasProcessor h;anamorph::VelvetNoise v;
    h.prepare(fs,128);h.setDelayMs(12.0f);h.setAmount(.75f);h.snapToTargets();
    v.prepare(fs,128);v.setDensity(.5f);v.setAmount(.75f);v.setTransportPlaying(true);v.snapToTargets();
    std::vector<float> l(128),r(128);
    for(int block=0;block<200;++block)
    {
        for(int i=0;i<128;++i){const int n=block*128+i;l[(size_t)i]=(float)(.15*std::sin(n*.051));r[(size_t)i]=(float)(.11*std::cos(n*.031));}
        if(which==0)h.processBlock(l.data(),r.data(),128);else v.processBlock(l.data(),r.data(),128);
        for(int i=0;i<128;++i){if(std::fwrite(&l[(size_t)i],sizeof(float),1,stdout)!=1)return 3;if(std::fwrite(&r[(size_t)i],sizeof(float),1,stdout)!=1)return 3;}
    }
}
