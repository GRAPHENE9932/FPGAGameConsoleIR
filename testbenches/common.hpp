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
