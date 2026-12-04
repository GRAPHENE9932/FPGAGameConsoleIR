#include <memory>
#include <random>
#include <cstdint>
#include <print>
#include "common.hpp"
#include "Vshift_register.h"

constexpr std::uint64_t RNG_SEED { 0x6942013372137777u };

static void load_bit(Vshift_register& sr, bool bit) {
    sr.bit_in = bit;
    sr.shift_en = 1;
    tick(sr);
}

static void dont_load_bit(Vshift_register& sr) {
    sr.shift_en = 0;
    tick(sr);
}

int main(int argc, char** argv) {
    Verilated::commandArgs(argc, argv);
    auto sr = std::make_unique<Vshift_register>();
    bool failed { false };

    std::println("TESTING shift_register.");

    sr->clk = 0;
    sr->rst = 0;
    sr->bit_in = 0;
    sr->eval();
    reset(*sr);

    std::mt19937 rng { RNG_SEED };
    std::uniform_int_distribution<std::uint32_t> rand_bit_dist(0, 1);
    std::uint32_t cur_value { sr->value };
    for (std::size_t i { 0u }; i < 2048u; ++i) {
        const bool cur_bit { static_cast<bool>(rand_bit_dist(rng)) };
        const bool idle_cycle { static_cast<bool>(rand_bit_dist(rng)) };

        if (idle_cycle) {
            dont_load_bit(*sr);
        } else {
            cur_value = cur_bit ? (cur_value << 1u) | 1u : (cur_value << 1u);
            load_bit(*sr, cur_bit);
        }

        if (sr->value != cur_value) {
            std::println("Expected: {:#034b}, got: {:#034b}", cur_value, sr->value);
            failed = true;
        }
    }

    return failed ? 1 : 0;
}
