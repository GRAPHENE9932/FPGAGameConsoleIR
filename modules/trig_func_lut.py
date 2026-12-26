from amaranth import Elaboratable, Module, Signal, Memory, ReadPort, Mux
from amaranth.build import Platform
from amaranth.lib import enum
import math
from fixed import FIXED_WIDTH, float_to_fixed, BAM_90DEG, BAM_180DEG, fixed_negate_sig

class TrigFuncLUT(Elaboratable):
    class Func(enum.Enum):
        SIN = 0
        COS = 1
        TAN = 2
        COT = 3
        SEC = 4
        CSC = 5

    def __init__(self, granularity_bits: int, ports: int):
        # Inputs:
        # BAM angle.
        self.val_in = [Signal(shape=FIXED_WIDTH, name=f"val_in_{i}") for i in range(ports)]
        self.func = [Signal(self.Func, name=f"func_{i}") for i in range(ports)]
        # Outputs:
        self.val_out = [Signal(shape=FIXED_WIDTH, name=f"val_out_{i}") for i in range(ports)]
        # Internal:
        # LUT will return an exact value for 2 ** (granularity_bits + 1) angles.
        self._granularity_bits = granularity_bits
        self._ports = ports

    def calculate_sin_lut(self) -> list[int]:
        res: list[int] = []
        for i in range(2 ** self._granularity_bits):
            arg: float = i * math.pi / 2 ** self._granularity_bits
            res.append(float_to_fixed(math.sin(arg)))

        return res

    def calculate_tan_lut(self) -> list[int]:
        res: list[int] = []
        for i in range(2 ** self._granularity_bits):
            arg: float = i * math.pi / 2 ** self._granularity_bits
            res.append(float_to_fixed(math.tan(arg)))

        return res

    def calculate_sec_lut(self) -> list[int]:
        res: list[int] = []
        for i in range(2 ** self._granularity_bits):
            arg: float = i * math.pi / 2 ** self._granularity_bits
            res.append(float_to_fixed(1.0 / math.cos(arg)))

        return res

    def elaborate(self, platform: Platform) -> Module:
        m = Module()

        values: list[int] = self.calculate_sin_lut() + self.calculate_tan_lut() +\
                            self.calculate_sec_lut()

        m.submodules.mem = mem = Memory(width=FIXED_WIDTH, depth=2**self._granularity_bits*3,
                                        init=values)

        for i in range(self._ports):
            rd_port: ReadPort = mem.read_port(domain="sync")
            rd_addr: Signal = Signal(mem.depth.bit_length())
            rd_addr_offset: Signal = Signal(mem.depth.bit_length())
            val_converted: Signal = Signal(FIXED_WIDTH)

            with m.Switch(self.func[i]):
                with m.Case(self.Func.SIN, self.Func.TAN, self.Func.SEC):
                    m.d.comb += val_converted.eq(self.val_in[i])
                with m.Case(self.Func.COS):
                    # cos(x) = sin(x + pi/2)
                    m.d.comb += val_converted.eq(self.val_in[i] + BAM_90DEG)
                with m.Case(self.Func.COT):
                    # cot(x) = tan(pi/2 - x)
                    m.d.comb += val_converted.eq(BAM_90DEG - self.val_in[i])
                with m.Case(self.Func.CSC):
                    # csc(x) = sec(x - pi/2)
                    m.d.comb += val_converted.eq(self.val_in[i] - BAM_90DEG)

            with m.Switch(self.func[i]):
                with m.Case(self.Func.SIN, self.Func.COS):
                    m.d.comb += rd_addr_offset.eq(0)
                with m.Case(self.Func.TAN, self.Func.COT):
                    m.d.comb += rd_addr_offset.eq(2 ** self._granularity_bits)
                with m.Case(self.Func.SEC, self.Func.CSC):
                    m.d.comb += rd_addr_offset.eq(2 ** self._granularity_bits * 2)

            m.d.comb += rd_addr.eq(
                val_converted[FIXED_WIDTH - self._granularity_bits - 1:FIXED_WIDTH-1] +\
                rd_addr_offset
            )

            m.d.comb += rd_port.en.eq(1)
            m.d.comb += rd_port.addr.eq(rd_addr)
            m.d.comb += self.val_out[i].eq(Mux(
                (val_converted >= BAM_180DEG) & (self.func[i] != self.Func.TAN) &
                (self.func[i] != self.Func.COT),
                fixed_negate_sig(rd_port.data),
                rd_port.data
            ))

        return m
