#include <cmath>
#include <cstdint>
#include <memory>
#include <print>
#include <random>
#include <vector>
#include <numbers>
#include <array>
#include <stdexcept>

#include "Vtangent_lut.h"
#include "common.hpp"

constexpr std::uint64_t RNG_SEED { 0x6942013372137777u };

constexpr std::size_t LUT_SIZE { 1uz << GRANULARITY_BITS };

constexpr std::int64_t FIXED_MAX { (1u << (FIXED_WIDTH - 1u)) - 1 };
constexpr std::int64_t FIXED_MIN { -(1 << (FIXED_WIDTH - 1u)) };
constexpr std::int64_t FIXED_MASK { (1u << FIXED_WIDTH) - 1 };
constexpr std::int64_t HALF_PI_BAM { 1u << (FIXED_WIDTH - 2u) };

static std::int64_t float_to_fixed(double x) {
    double scaled { x * static_cast<double>(1ull << (FIXED_WIDTH / 2u)) };

    if (scaled > static_cast<double>(FIXED_MAX)) {
        scaled = static_cast<double>(FIXED_MAX);
    }
    if (scaled < static_cast<double>(FIXED_MIN)) {
        scaled = static_cast<double>(FIXED_MIN);
    }

    return static_cast<std::int64_t>(scaled) & FIXED_MASK;
}

static std::vector<std::int64_t> calculate_lut() {
    std::vector<std::int64_t> table(LUT_SIZE);

    for (std::size_t i { 0u }; i < LUT_SIZE; ++i) {
        const double angle {
            static_cast<double>(i) * std::numbers::pi / static_cast<double>(LUT_SIZE)
        };
        table[i] = float_to_fixed(std::tan(angle));
    }

    return table;
}

static std::int64_t expected_val_out(const std::vector<std::int64_t>& table,
                                     std::int64_t val_in, bool inverse) {
    const std::int64_t converted {
        (inverse ? (HALF_PI_BAM - val_in) : val_in) & (FIXED_MASK >> 1u)
    };
    const std::int64_t addr {
        (converted >> (FIXED_WIDTH - GRANULARITY_BITS - 1u)) & FIXED_MASK
    };

    return table[addr];
}

static IData& val_in_ref(Vtangent_lut& m, std::size_t port) {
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

static CData& inverse_ref(Vtangent_lut& m, std::size_t port) {
    switch (port) {
#if PORTS > 0u
    case 0u: return m.inverse_0;
#if PORTS > 1u
    case 1u: return m.inverse_1;
#if PORTS > 2u
    case 2u: return m.inverse_2;
#if PORTS > 3u
    case 3u: return m.inverse_3;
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

static IData& val_out_ref(Vtangent_lut& m, std::size_t port) {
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

int main(int argc, char** argv) {
    Verilated::commandArgs(argc, argv);
    auto lut = std::make_unique<Vtangent_lut>();
    bool failed { false };

    std::println("TESTING tangent_lut GRANULARITY_BITS={} PORTS={}.", GRANULARITY_BITS, PORTS);

    const std::vector<std::int64_t> tan_table { calculate_lut() };

    lut->clk = 0u;
    lut->rst = 0u;
    for (std::size_t i { 0u }; i < PORTS; ++i) {
        val_in_ref(*lut, i) = 0u;
        inverse_ref(*lut, i) = 0u;
    }
    lut->eval();
    reset(*lut);

    // Test every table entry on all ports.
    for (std::size_t addr { 0u }; addr < LUT_SIZE; ++addr) {
        const std::int64_t val_in {
            static_cast<std::int64_t>(addr) << (FIXED_WIDTH - GRANULARITY_BITS)
        };

        for (std::uint8_t inverse_int { 0u }; inverse_int < 2u; ++inverse_int) {
            const bool inverse { static_cast<bool>(inverse_int) };
            const std::int64_t expected { expected_val_out(tan_table, val_in, inverse) };

            for (std::size_t port { 0u }; port < PORTS; ++port) {
                val_in_ref(*lut, port) = val_in;
                inverse_ref(*lut, port) = inverse;
            }

            tick(*lut);

            for (std::size_t port { 0u }; port < PORTS; ++port) {
                assert_eq<std::int64_t>(val_out_ref(*lut, port), expected);
            }
        }
    }

    // Test random values on all ports.
    std::mt19937 rng { RNG_SEED };
    std::uniform_int_distribution<std::int64_t> angle_dist(FIXED_MIN, FIXED_MAX);
    std::uniform_int_distribution<std::uint8_t> inverse_dist(0u, 1u);

    for (std::size_t i { 0u }; i < 4096u; ++i) {
        std::array<std::int64_t, PORTS> expected;

        for (std::size_t port { 0u }; port < PORTS; ++port) {
            const std::int64_t angle { angle_dist(rng) };
            const bool inverse { static_cast<bool>(inverse_dist(rng)) };

            expected[port] = expected_val_out(tan_table, angle, inverse);

            val_in_ref(*lut, port) = angle;
            inverse_ref(*lut, port) = inverse;
        }

        tick(*lut);

        for (std::size_t port { 0u }; port < PORTS; ++port) {
            assert_eq<std::int64_t>(val_out_ref(*lut, port) & FIXED_MASK, expected[port]);
        }
    }

    return 0;
}
