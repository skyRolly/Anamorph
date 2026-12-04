// Informational same-toolchain leaf timing. Not a realtime budget or host gate.
#include "ChorusEngine.h"
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
int main(int argc,char**argv){
 if(argc!=3)return 2; const int k=std::atoi(argv[1]);const float amount=(float)std::atof(argv[2]);
 anamorph::ChorusEngine e;e.prepare(48000.*8);
#ifdef LRV2_REF8_BASELINE
 e.setWorkingRate(48000.*k);
#else
 e.setWorkingRate(48000.*k,48000.);
#endif
 e.setRate(.5f);e.setDepth(.5f);e.setAmount(amount);e.snapToTargets();
 constexpr int block=128,loops=30000;std::vector<float> l(block),r(block);double checksum=0;
 auto begin=std::chrono::steady_clock::now();
 for(int n=0;n<loops;++n){for(int i=0;i<block;++i){l[i]=(float)(.1*std::sin((i+n*block)*.01));r[i]=.8f*l[i];}e.processBlock(l.data(),r.data(),block);checksum+=l[n%block];}
 double elapsed=std::chrono::duration<double>(std::chrono::steady_clock::now()-begin).count();
 std::printf("%d,%.2f,%.4f,%.6f\n",k,amount,elapsed*1e9/(loops*block),checksum);
}
