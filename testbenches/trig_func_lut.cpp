#include <cmath>
#include <cstdint>
#include <memory>
#include <print>
#include <numbers>
#include <stdexcept>
#include <set>

#include "Vtrig_func_lut.h"
#include "common.hpp"

constexpr std::uint64_t RNG_SEED { 0x6942013372137777u };

constexpr std::size_t LUT_SIZE { 1uz << GRANULARITY_BITS };
constexpr std::int64_t X_TOLERANCE_DEG { 1 };
constexpr double Y_TOLERANCE { 0.025 };

constexpr std::int64_t FIXED_MAX { (1u << (FIXED_WIDTH - 1u)) - 1 };
constexpr std::int64_t FIXED_MIN { -(1 << (FIXED_WIDTH - 1u)) };
constexpr std::int64_t FIXED_MASK { (1u << FIXED_WIDTH) - 1 };
constexpr std::int64_t HALF_PI_BAM { 1u << (FIXED_WIDTH - 2u) };

enum FuncChoice : std::uint64_t {
    SIN = 0u,
    COS = 1u,
    TAN = 2u,
    COT = 3u,
    SEC = 4u,
    CSC = 5u,
};

static double fixed_to_float(std::int64_t x) {
    if (x & (1ll << (FIXED_WIDTH - 1u))) {
        // Sign-extend.
        x |= static_cast<std::uint64_t>(-1) ^ FIXED_MASK;
    }

    return static_cast<double>(x) / static_cast<double>(1ull << (FIXED_WIDTH / 2u));
}

template<typename T>
concept TrigFunc = requires(T f) {
    { f(0.1) } -> std::same_as<double>;
};

static IData& val_in_ref(Vtrig_func_lut& m, std::size_t port) {
    switch (port) {
#if PORTS > 0u
    case 0u: return m.val_in_0;
#if PORTS > 1u
    case 1u: return m.val_in_1;
#if PORTS > 2u
    case 2u: return m.val_in_2;
#if PORTS > 3u
    case 3u: return m.val_in_3;
#if PORTS > 4u
    static_assert(!"Too many ports defined. Expand the getter.");
#endif // PORTS > 4
#endif // PORTS > 3
#endif // PORTS > 2
#endif // PORTS > 1
#endif // PORTS > 0
    default: throw std::invalid_argument(std::format("Port {} does not exist.", port));
    }
}

static CData& func_ref(Vtrig_func_lut& m, std::size_t port) {
    switch (port) {
#if PORTS > 0u
    case 0u: return m.func_0;
#if PORTS > 1u
    case 1u: return m.func_1;
#if PORTS > 2u
    case 2u: return m.func_2;
#if PORTS > 3u
    case 3u: return m.func_3;
#if PORTS > 4u
    static_assert(!"Too many ports defined. Expand the getter.");
#endif // PORTS > 4
#endif // PORTS > 3
#endif // PORTS > 2
#endif // PORTS > 1
#endif // PORTS > 0
    default: throw std::invalid_argument(std::format("Port {} does not exist.", port));
    }
}

static IData& val_out_ref(Vtrig_func_lut& m, std::size_t port) {
    switch (port) {
#if PORTS > 0u
    case 0u: return m.val_out_0;
#if PORTS > 1u
    case 1u: return m.val_out_1;
#if PORTS > 2u
    case 2u: return m.val_out_2;
#if PORTS > 3u
    case 3u: return m.val_out_3;
#if PORTS > 4u
    static_assert(!"Too many ports defined. Expand the getter.");
#endif // PORTS > 4
#endif // PORTS > 3
#endif // PORTS > 2
#endif // PORTS > 1
#endif // PORTS > 0
    default: throw std::invalid_argument(std::format("Port {} does not exist.", port));
    }
}

[[nodiscard]] static double sind(double rad) { return std::sin(rad); }
[[nodiscard]] static double cosd(double rad) { return std::cos(rad); }
[[nodiscard]] static double tand(double rad) { return std::tan(rad); }
[[nodiscard]] static double cotd(double rad) { return std::cos(rad) / std::sin(rad); }
[[nodiscard]] static double secd(double rad) { return 1.0 / std::cos(rad); }
[[nodiscard]] static double cscd(double rad) { return 1.0 / std::sin(rad); }

[[nodiscard]]
static std::int64_t deg_to_bom(std::int64_t deg) {
    return deg * (1ll << FIXED_WIDTH) / 360;
}

[[nodiscard]]
static double deg_to_rad(std::int64_t deg) {
    return deg * std::numbers::pi / 180.0;
}

template<std::uint64_t Choice, TrigFunc auto Func, std::int64_t... Exceptions>
static void test_linear(Vtrig_func_lut& m) {
    for (std::size_t i { 0u }; i < PORTS; ++i) {
        func_ref(m, i) = Choice;
    }

    for (std::int64_t deg { 0 }; deg < 360; ++deg) {
        if (std::set<std::int64_t>{Exceptions...}.contains(deg)) {
            continue;
        }

        const std::int64_t bom { deg_to_bom(deg) };
        const double rad { deg_to_rad(deg) };

        for (std::size_t port { 0u }; port < PORTS; ++port) {
            val_in_ref(m, port) = bom;
        }

        tick(m);

        const double earlier {
            Func(deg_to_rad(std::max<std::int64_t>(deg - X_TOLERANCE_DEG, 0)))
        };
        const double currently { Func(deg_to_rad(deg)) };
        const double later {
            Func(deg_to_rad(std::min<std::int64_t>(deg + X_TOLERANCE_DEG, 359)))
        };

        const double acceptable_min { std::min({ earlier, currently, later }) - Y_TOLERANCE };
        const double acceptable_max { std::max({ earlier, currently, later }) + Y_TOLERANCE };

        for (std::size_t port { 0u }; port < PORTS; ++port) {
            const std::int64_t fixed { val_out_ref(m, port) };
            assert_between(fixed_to_float(fixed), acceptable_min, acceptable_max);
        }
    }
}

int main(int argc, char** argv) {
    Verilated::commandArgs(argc, argv);
    auto lut = std::make_unique<Vtrig_func_lut>();
    bool failed { false };

    std::println("TESTING trig_func_lut GRANULARITY_BITS={} PORTS={}.", GRANULARITY_BITS, PORTS);

    lut->clk = 0u;
    lut->rst = 0u;
    for (std::size_t i { 0u }; i < PORTS; ++i) {
        val_in_ref(*lut, i) = 0u;
        func_ref(*lut, i) = 0u;
    }
    lut->eval();
    reset(*lut);

    test_linear<FuncChoice::SIN, sind>(*lut);
    test_linear<FuncChoice::COS, cosd>(*lut);
    test_linear<FuncChoice::TAN, tand, 89, 90, 91, 269, 270, 271>(*lut);
    test_linear<FuncChoice::COT, cotd, 0, 1, 179, 180, 181, 359>(*lut);
    test_linear<FuncChoice::SEC, secd, 89, 90, 91, 269, 270, 271>(*lut);
    test_linear<FuncChoice::CSC, cscd, 0, 1, 179, 180, 181, 359>(*lut);

    return 0;
}
