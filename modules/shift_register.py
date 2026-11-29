from amaranth import Elaboratable, Module, Signal
from amaranth.build import Platform

class ShiftRegister(Elaboratable):
    def __init__(self, n: int):
        # Inputs:
        self.bit_in = Signal(1)
        self.shift_en = Signal(1)
        # Outputs:
        self.value = Signal(n)
        # Internal:
        self._n = n

    def elaborate(self, platform: Platform) -> Module:
        m = Module()

        with m.If(self.shift_en):
            m.d.sync += self.value[0].eq(self.bit_in)
            for i in range(1, self._n):
                m.d.sync += self.value[i].eq(self.value[i - 1])

        return m
