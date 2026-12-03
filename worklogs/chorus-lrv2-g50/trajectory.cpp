// Actual research module state trace: 48 kHz, OS Off, Depth/Amount .5, Rate .5 Hz.
#include "dsp/ChorusEngine.h"
#include <cstdio>
namespace anamorph { struct ChorusResearchTestAccess {
 static double base(const ChorusEngine& c){return c.chorusBase;}
 static double q(const ChorusEngine& c,int ch){return ch?c.chorusControl.readR:c.chorusControl.readL;}
 static double s(const ChorusEngine& c,int ch){return ch?c.chorusControl.stateR:c.chorusControl.stateL;}
}; }
int main(){
 anamorph::ChorusEngine c;c.prepare(48000.*8);c.setWorkingRate(48000.);c.setDepth(.5f);c.setRate(.5f);c.setAmount(.5f);c.snapToTargets();
 std::puts("sample,time_s,delay_l_samples,delay_r_samples,state_l_samples,state_r_samples");
 for(int n=0;n<192000;++n){float l=0,r=0;c.processBlock(&l,&r,1);if(n%48==0)std::printf("%d,%.8f,%.9f,%.9f,%.9f,%.9f\n",n+1,(n+1)/48000.,anamorph::ChorusResearchTestAccess::base(c)+anamorph::ChorusResearchTestAccess::q(c,0),anamorph::ChorusResearchTestAccess::base(c)+anamorph::ChorusResearchTestAccess::q(c,1),anamorph::ChorusResearchTestAccess::s(c,0),anamorph::ChorusResearchTestAccess::s(c,1));}
}
