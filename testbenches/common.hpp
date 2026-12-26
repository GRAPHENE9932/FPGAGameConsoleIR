#include <print>
#include <source_location>

template<typename V>
static void tick(V& module) {
    module.clk = 1;
    module.eval();
    module.clk = 0;
    module.eval();
}

template<typename V>
static void reset(V& module) {
    module.rst = 1;
    module.eval();
    module.rst = 0;
    module.eval();
}

template<typename T>
static void assert_eq(const T& real, const T& expected,
                      const std::source_location loc = std::source_location::current()) {
    if (expected != real) {
        std::println("FAILED");
        std::println("    File: {}({}:{})", loc.file_name(), loc.line(), loc.column());
        std::println("    Expected: {}, got: {}", expected, real);
        abort();
    }
}

static void assert_near(double real, double expected, double epsilon = 0.01,
                        const std::source_location loc = std::source_location::current()) {
    if (std::abs(real - expected) > epsilon) {
        std::println("FAILED");
        std::println("    File: {}({}:{})", loc.file_name(), loc.line(), loc.column());
        std::println("    Expected: {}, got: {}, acceptable: {} - {}", expected, real,
                     expected - epsilon, expected + epsilon);
        abort();
    }
}

static void assert_between(double real, double min, double max,
                           const std::source_location loc = std::source_location::current()) {
    if (real < min || real > max) {
        std::println("FAILED");
        std::println("    File: {}({}:{})", loc.file_name(), loc.line(), loc.column());
        std::println("    Acceptable: {} - {}, got: {}", min, max, real);
        abort();
    }
}

