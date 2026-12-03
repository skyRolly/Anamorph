// Witness for State test 126's first-64-frame SHORT4 condition.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include "ChorusEngine.h"
int main() {
 for (float amount : {1.0f,.7f}) {
  double err[2]={};
  for(int snap=0;snap<2;++snap) {
   anamorph::ChorusEngine c; c.prepare(48000.*8);c.setWorkingRate(48000);c.setVoice(anamorph::ChorusEngine::Voice::Chorus);c.setRate(.5f);c.setDepth(.5f);c.setAmount(amount);c.reset();if(snap)c.snapToTargets();
   float l[256],r[256];std::fill_n(l,256,.5f);std::fill_n(r,256,.5f);c.processBlock(l,r,256);
   for(int i=0;i<64;++i)err[snap]=std::max({err[snap],std::abs((double)l[i]-.5*(1.-amount)),std::abs((double)r[i]-.5*(1.-amount))});
  }
  std::printf("amount %.1f without snap %.9g with snap %.9g\n",amount,err[0],err[1]);
  if(!(err[0]>1.e-3 && err[1]<1.e-6))return 1;
 }
}
