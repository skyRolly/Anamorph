// Offline reproduction of the existing block-seeded float phase clock.
// It intentionally does not fix the separately tracked clock precision issue.
#include <algorithm>
#include <cmath>
#include <cstddef>
extern "C" int phase3_clock(std::size_t count, double workingRate, float rate,
                            int blockSize, double* left, double* right)
{
    if (!left || !right || count==0 || blockSize<=0 || workingRate<=0) return 0;
    constexpr double pi2=6.283185307179586476925286766559;
    const float phaseInc=rate / static_cast<float>(workingRate);
    const double rc=std::cos(pi2*static_cast<double>(phaseInc));
    const double rs=std::sin(pi2*static_cast<double>(phaseInc));
    float phase=0.0f;
    for (std::size_t base=0;base<count;base+=static_cast<std::size_t>(blockSize))
    {
        double s=std::sin(pi2*static_cast<double>(phase));
        double c=std::cos(pi2*static_cast<double>(phase));
        const auto end=std::min(count,base+static_cast<std::size_t>(blockSize));
        for (auto n=base;n<end;++n)
        {
            left[n]=static_cast<float>(s);right[n]=static_cast<float>(c);
            const double next=s*rc+c*rs;c=c*rc-s*rs;s=next;
            phase+=phaseInc;if (phase>=1.0f)phase-=1.0f;
        }
    }
    return 1;
}
