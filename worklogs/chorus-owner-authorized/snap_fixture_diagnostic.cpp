// Independent witness for Test 49's settled reference; no production changes.
#include <vector>
#include <algorithm>
#include <cmath>
#include <cstdio>
#define private public
#include "ChorusEngine.h"
#undef private
int main() {
 constexpr int n=512; anamorph::ChorusEngine ref,sub;
 auto arm=[](anamorph::ChorusEngine& c){c.setWorkingRate(48000);c.setVoice(anamorph::ChorusEngine::Voice::Chorus);c.setRate(0);c.setDepth(.9f);c.setAmount(1);};
 ref.prepare(48000);arm(ref);
 for(int k=0;k<200;++k){float l[n]={},r[n]={};ref.processBlock(l,r,n);}
 sub.prepare(48000);arm(sub);sub.reset();sub.snapToTargets();
 const float beforeRef=ref.currentDepth; float l[n],r[n],a[n],b[n];
 unsigned x=4242;for(int i=0;i<n;++i){x=x*1664525u+1013904223u;l[i]=a[i]=(float)((int)(x>>8)-8388608)/33554432.f;x=x*1664525u+1013904223u;r[i]=b[i]=(float)((int)(x>>8)-8388608)/33554432.f;}
 ref.processBlock(l,r,n);sub.processBlock(a,b,n);float prefix=0,all=0;for(int i=0;i<n;++i){float d=std::max(std::abs(l[i]-a[i]),std::abs(r[i]-b[i]));all=std::max(all,d);if(i<128)prefix=std::max(prefix,d);}
 std::printf("reference_depth_before %.9g\nreference_depth_after %.9g\nsubject_depth %.9g\nprefix_difference %.9g\nfull_difference %.9g\n",beforeRef,ref.currentDepth,sub.currentDepth,prefix,all);
}
