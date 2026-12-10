#pragma once
// PiMapper: explicit shutdown countdown.  No external services needed.
// It is intentionally process-local; exiting PiMapper cancels the countdown.
#include <chrono>
#include <cstdint>

namespace pm_shutdown {
class Timer {
public:
    using Clock = std::chrono::steady_clock;
    using TimePoint = Clock::time_point;

    // One minute granularity, 0 = disabled; maximum ten hours.
    void arm_minutes(int minutes, TimePoint now = Clock::now()) {
        if(minutes <= 0 || minutes > 600) { cancel(); return; }
        deadline_ = now + std::chrono::minutes(minutes);
        armed_ = true;
    }
    void cancel() { armed_ = false; }
    bool active() const { return armed_; }
    bool expired(TimePoint now = Clock::now()) const {
        return armed_ && now >= deadline_;
    }
    // Round UP to a second, so 1 minute initially shows 00:01:00.
    std::int64_t remaining_seconds(TimePoint now = Clock::now()) const {
        if(!armed_ || now >= deadline_) return 0;
        auto delta = deadline_ - now;
        return std::chrono::duration_cast<std::chrono::seconds>(
            delta + std::chrono::seconds(1) - Clock::duration(1)).count();
    }
private:
    TimePoint deadline_{};
    bool armed_ = false;
};
}
