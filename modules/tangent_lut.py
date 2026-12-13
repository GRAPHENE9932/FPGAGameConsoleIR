from amaranth import Elaboratable, Module, Signal, Memory, ReadPort
from amaranth.build import Platform
import math
from fixed import FIXED_WIDTH, float_to_fixed

class TangentLUT(Elaboratable):
    def __init__(self, granularity_bits: int, ports: int):
        # Inputs:
        # BAM angle.
        self.val_in = [Signal(shape=FIXED_WIDTH, name=f"val_in_{i}") for i in range(ports)]
        # Return 1/tan(val_in) instead of tan(val_in)
        self.inverse = [Signal(shape=1, name=f"inverse_{i}") for i in range(ports)]
        # Outputs:
        self.val_out = [Signal(shape=FIXED_WIDTH, name=f"val_out_{i}") for i in range(ports)]
        # Internal:
        # LUT will return an exact value for 2 ** (granularity_bits + 1) angles.
        self._granularity_bits = granularity_bits
        self._ports = ports

    def calculate_values(self) -> list[int]:
        res: list[int] = []
        for i in range(2 ** self._granularity_bits):
            arg: float = i * math.pi / 2 ** self._granularity_bits
            res.append(float_to_fixed(math.tan(arg)))

        return res

    def elaborate(self, platform: Platform) -> Module:
        m = Module()

        values: list[int] = self.calculate_values()
        m.submodules.memory = memory = Memory(width=FIXED_WIDTH, depth=2**self._granularity_bits,
                                              init=values)

        for i in range(self._ports):
            rd_port: ReadPort = memory.read_port(domain="sync")
            lut_addr: Signal = Signal(self._granularity_bits)
            converted: Signal = Signal(FIXED_WIDTH)

            with m.If(self.inverse[i]):
                # 1/tan(x) = tan(pi/2 - x)
                m.d.comb += converted.eq(2 ** (FIXED_WIDTH - 2) - self.val_in[i])
            with m.Else():
                m.d.comb += converted.eq(self.val_in[i])

            m.d.comb += lut_addr.eq(
                converted[FIXED_WIDTH - self._granularity_bits - 1:FIXED_WIDTH-1])

            m.d.comb += rd_port.en.eq(1)
            m.d.comb += rd_port.addr.eq(lut_addr)
            m.d.comb += self.val_out[i].eq(rd_port.data)

        return m
