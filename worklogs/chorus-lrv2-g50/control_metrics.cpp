// Offline instrumentation of the actual candidate control state (not DAW validation).
#include "dsp/ChorusEngine.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
namespace anamorph {
struct ChorusResearchTestAccess {
 static double s(const ChorusEngine& c,int i){return i?c.chorusControl.stateR:c.chorusControl.stateL;}
 static double q(const ChorusEngine& c,int i){return i?c.chorusControl.readR:c.chorusControl.readL;}
}; }
int main() {
 std::puts("host_rate,factor,samples,guard_active_frames,max_state_read_gap,max_delay_step,min_source_step,max_abs_pitch_cents,max_output_step,final_gap");
 for (double fs: {44100.,48000.,96000.,192000.}) for (int k: {1,2,4,8}) {
  anamorph::ChorusEngine e;e.prepare(fs*8);e.setWorkingRate(fs*k,fs);e.setAmount(1);e.snapToTargets();
  long active=0;double maxgap=0,maxstep=0,minsource=10,maxcents=0,maxout=0,prevout=0;double prevq[2]={0,0};
  const int count=(int)(fs*k*.12);
  for(int n=0;n<count;++n){
   const double t=n/(fs*k); e.setRate(t<.03?.05f:(t<.06?5.f:.5f)); e.setDepth(t<.03?1.f:(t<.06?0.f:.5f));
   float l=(float)(.1*std::sin(2*3.141592653589793*997*t)),r=l; e.processBlock(&l,&r,1);
   maxout=std::max(maxout,std::abs((double)l-prevout));prevout=l; bool engaged=false;
   for(int ch=0;ch<2;++ch){double s=anamorph::ChorusResearchTestAccess::s(e,ch),q=anamorph::ChorusResearchTestAccess::q(e,ch);
    double gap=std::abs(s-q),step=q-prevq[ch],source=1-step;prevq[ch]=q;maxgap=std::max(maxgap,gap);maxstep=std::max(maxstep,std::abs(step));
    minsource=std::min(minsource,source);maxcents=std::max(maxcents,std::abs(1200*std::log2(source)));engaged|=gap>1e-9;
   } active+=engaged;
  }
  double finalgap=std::max(std::abs(anamorph::ChorusResearchTestAccess::s(e,0)-prevq[0]),std::abs(anamorph::ChorusResearchTestAccess::s(e,1)-prevq[1]));
  std::printf("%.0f,%d,%d,%ld,%.9f,%.9f,%.9f,%.3f,%.9f,%.9f\n",fs,k,count,active,maxgap,maxstep,minsource,maxcents,maxout,finalgap);
 }
}
