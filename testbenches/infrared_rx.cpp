#include <memory>
#include <cstdint>
#include <print>
#include "common.hpp"
#include "Vinfrared_rx.h"

constexpr std::uint64_t RNG_SEED { 0x6942013372137777u };
constexpr std::uint64_t CLK_FREQ { 50'000'000u };
constexpr std::uint64_t CLK_PERIOD_NS { 1'000'000'000u / CLK_FREQ };

static void wait_ns(Vinfrared_rx& ir_rx, std::uint64_t ns) {
    const std::uint64_t ticks { ns / CLK_PERIOD_NS };
    for (std::uint64_t i { 0u }; i < ticks; ++i) {
        tick(ir_rx);
        ir_rx.eval();
    }
}

static void send_code(Vinfrared_rx& ir_rx, std::uint32_t code) {
    // Leader Code.
    ir_rx.ir_signal = 1;
    wait_ns(ir_rx, 9'000'000u);
    ir_rx.ir_signal = 0;
    wait_ns(ir_rx, 4'500'000u);

    // Actual data.
    for (std::size_t i { 0u }; i < 32u; ++i) {
        ir_rx.ir_signal = 1;
        wait_ns(ir_rx, 560'000u);
        ir_rx.ir_signal = 0;
        wait_ns(ir_rx, code & 0x80000000u ? 1'690'000u : 560'000u);
        code <<= 1u;
    }

    // Stop bit.
    ir_rx.ir_signal = 1;
    wait_ns(ir_rx, 560'000u);
    ir_rx.ir_signal = 0;
}

static void send_repeat(Vinfrared_rx& ir_rx) {
    // Leader Code.
    ir_rx.ir_signal = 1;
    wait_ns(ir_rx, 9'000'000u);
    ir_rx.ir_signal = 0;
    wait_ns(ir_rx, 2'250'000u);

    // Stop bit.
    ir_rx.ir_signal = 1;
    wait_ns(ir_rx, 560'000u);
    ir_rx.ir_signal = 0;
}

static void test_single(Vinfrared_rx& ir_rx, std::uint32_t code) {
    send_code(ir_rx, code);

    assert_eq(ir_rx.cur_code, code);
    assert_eq<bool>(ir_rx.active, true);

    wait_ns(ir_rx, 25'000'000u);

    assert_eq(ir_rx.cur_code, code);
    assert_eq<bool>(ir_rx.active, true);

    wait_ns(ir_rx, 100'000'000u);

    assert_eq<bool>(ir_rx.active, false);
}

static void test_continuous(Vinfrared_rx& ir_rx, std::uint32_t code, std::size_t repeats) {
    send_code(ir_rx, code);

    assert_eq(ir_rx.cur_code, code);
    assert_eq<bool>(ir_rx.active, true);

    wait_ns(ir_rx, 25'000'000u);

    assert_eq(ir_rx.cur_code, code);
    assert_eq<bool>(ir_rx.active, true);

    for (std::size_t i { 0 }; i < repeats; ++i) {
        send_repeat(ir_rx);

        assert_eq(ir_rx.cur_code, code);
        assert_eq<bool>(ir_rx.active, true);

        wait_ns(ir_rx, 100'000'000u);

        assert_eq(ir_rx.cur_code, code);
        assert_eq<bool>(ir_rx.active, true);
    }

    wait_ns(ir_rx, 50'000'000u);

    assert_eq<bool>(ir_rx.active, false);
}

int main(int argc, char** argv) {
    Verilated::commandArgs(argc, argv);
    auto ir_rx = std::make_unique<Vinfrared_rx>();

    std::println("TESTING infrared_rx.");

    ir_rx->clk = 0;
    ir_rx->rst = 0;
    ir_rx->ir_signal = 0;
    ir_rx->eval();
    reset(*ir_rx);

    assert_eq<bool>(ir_rx->active, false);

    test_single(*ir_rx, 0xDEADBEEFu);
    test_continuous(*ir_rx, 0xABCDEF01, 1u);
    test_continuous(*ir_rx, 0xABCDEF01, 2u);
    test_continuous(*ir_rx, 0xABCDEF01, 3u);

    return 0;
}
