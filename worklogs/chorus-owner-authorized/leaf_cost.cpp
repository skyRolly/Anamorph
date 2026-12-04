// Local relative cost probe, not a host-wide real-time guarantee.
#include <chrono>
#include <cmath>
#include <cstdio>
#include "ChorusEngine.h"
int main() {
 constexpr int B=128, loops=50000;
 for(float amount : {0.f,.5f}) {
  anamorph::ChorusEngine c; c.prepare(384000); c.setWorkingRate(48000); c.setVoice(anamorph::ChorusEngine::Voice::Chorus); c.setRate(.5f); c.setDepth(.5f); c.setAmount(amount); c.snapToTargets();
  float l[B],r[B]; double check=0;
  for(int j=0;j<500;++j) {for(int i=0;i<B;++i){l[i]=.1f;r[i]=.08f;}c.processBlock(l,r,B);}
  auto start=std::chrono::steady_clock::now();
  for(int j=0;j<loops;++j){for(int i=0;i<B;++i){l[i]=(float)((i%19)-9)*.01f;r[i]=(float)((i%13)-6)*.01f;}c.processBlock(l,r,B);check+=l[j%B]+r[j%B];}
  auto end=std::chrono::steady_clock::now();
  double ns=std::chrono::duration<double,std::nano>(end-start).count()/(loops*B);
  std::printf("%.1f,%zu,%.5f,%.7g\n",amount,sizeof(c),ns,check);
 }
}
