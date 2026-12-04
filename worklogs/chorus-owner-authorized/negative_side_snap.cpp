// Broken-snap control for the Side reset oracle; no production code changes.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include "ChorusEngine.h"
int main() {
 for(float amount : {1.f,.7f}) {
  float outL[2][1024],outR[2][1024];
  for(int snap=0;snap<2;++snap) {
   anamorph::ChorusEngine c;c.prepare(48000.*8);c.setWorkingRate(48000);c.setVoice(anamorph::ChorusEngine::Voice::Chorus);c.setRate(.5f);c.setDepth(.5f);c.setAmount(amount);c.reset();if(snap)c.snapToTargets();
   std::fill_n(outL[snap],1024,.5f);std::fill_n(outR[snap],1024,.5f);
   for(int n=0;n<1024;n+=256)c.processBlock(outL[snap]+n,outR[snap]+n,256);
  }
  double error=0,active=0;for(int i=0;i<1024;++i){error=std::max({error,std::abs((double)outL[0][i]-outL[1][i]),std::abs((double)outR[0][i]-outR[1][i])});active=std::max(active,std::abs((double)outL[1][i]-.5));}
  std::printf("amount %.1f without-snap deviation %.9g snapped-response activity %.9g\n",amount,error,active);
  if(!(error>1.e-3 && active>1.e-3))return 1;
 }
}
