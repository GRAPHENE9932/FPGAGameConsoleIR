from amaranth import Elaboratable, Module, Signal, Cat
from amaranth.build import Platform
from amaranth_boards.de1_soc import Display7SegResource
from modules.infrared_rx import InfraredRX

class SSeg(Elaboratable):
    def __init__(self):
        self.digit = Signal(4)
        self.a = Signal()
        self.b = Signal()
        self.c = Signal()
        self.d = Signal()
        self.e = Signal()
        self.f = Signal()
        self.g = Signal()

    def elaborate(self, platform) -> Module:
        m = Module()

        TABLE = [
            0b1111110,
            0b0110000,
            0b1101101,
            0b1111001,
            0b0110011,
            0b1011011,
            0b1011111,
            0b1110000,
            0b1111111,
            0b1111011,
            0b1110111,
            0b0011111,
            0b1001110,
            0b0111101,
            0b1001111,
            0b1000111,
        ]

        segs = Signal(7)
        with m.Switch(self.digit):
            for i, pattern in enumerate(TABLE):
                with m.Case(i):
                    m.d.comb += segs.eq(pattern)

        m.d.comb += Cat(self.g, self.f, self.e, self.d, self.c, self.b, self.a).eq(segs)

        return m

class MainModule(Elaboratable):
    def __init__(self):
        pass

    def elaborate(self, platform: Platform) -> Module:
        m = Module()

        m.submodules.ir_rx = ir_rx = InfraredRX()

        ir_signal = platform.request("switch", 10).i
        leds = Cat([platform.request("led", i).o for i in range(10)])

        m.d.comb += leds.eq(ir_rx.debug[0:10])

        m.d.comb += ir_rx.ir_signal.eq(~ir_signal)
        for i in range(6):
            dp: Display7SegResource = platform.request("display_7seg", i)
            m.submodules[f"sseg_{i}"] = sseg = SSeg()

            m.d.comb += sseg.digit.eq(ir_rx.cur_code[i*4:(i+1)*4])
            m.d.comb += dp.a.o.eq(sseg.a & ir_rx.active)
            m.d.comb += dp.b.o.eq(sseg.b & ir_rx.active)
            m.d.comb += dp.c.o.eq(sseg.c & ir_rx.active)
            m.d.comb += dp.d.o.eq(sseg.d & ir_rx.active)
            m.d.comb += dp.e.o.eq(sseg.e & ir_rx.active)
            m.d.comb += dp.f.o.eq(sseg.f & ir_rx.active)
            m.d.comb += dp.g.o.eq(sseg.g & ir_rx.active)

        return m
