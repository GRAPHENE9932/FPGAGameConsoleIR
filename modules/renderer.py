from amaranth import Elaboratable, Module, Signal, Memory, Mux
from amaranth.build import Platform

def Min(a: Signal, b: Signal) -> Mux:
    return Mux(a > b, b, a)

def Diff(a: Signal | int, b: Signal | int) -> Mux:
    return Mux(a > b, a - b, b - a)

def IncWraparound(m: Module, val: Signal, max: int) -> None:
    with m.If(val == max):
        m.d.sync += val.eq(0)
    with m.Else():
        m.d.sync += val.eq(val + 1)

class Renderer(Elaboratable):
    def __init__(self, w: int, h: int):
        # Outputs:
        self.fb_wr_data = Signal(24)
        self.fb_wr_en = Signal(1)
        self.fb_wr_addr = Signal((w * h - 1).bit_length())
        # Internal:
        self._w = w
        self._h = h

    def elaborate(self, platform: Platform) -> Module:
        m = Module()

        x = Signal(self._w.bit_length())
        y = Signal(self._h.bit_length())

        m.d.comb += self.fb_wr_addr.eq(y * self._w + x)
        m.d.comb += self.fb_wr_en.eq(1)

        IncWraparound(m, y, self._h - 1)
        with m.If(y == self._h - 1):
            IncWraparound(m, x, self._w - 1)

        line_height: Signal = Mux(self._w >= x, self._w - x, 0)

        with m.If(Diff(y, self._h // 2) <= line_height):
            m.d.comb += self.fb_wr_data.eq(0xE0E0E0)
        with m.Else():
            m.d.comb += self.fb_wr_data.eq(0x1F1F1F)

        return m

class RendererWithMemory(Elaboratable):
    def __init__(self, w: int, h: int):
        # Inputs:
        self.fb_rd_addr = Signal((w * h - 1).bit_length())
        self.fb_rd_en = Signal(1)
        # Outputs:
        self.fb_rd_data = Signal(24)
        # Internal:
        self._w = w
        self._h = h

    def elaborate(self, platform: Platform) -> Module:
        m = Module()

        m.submodules.fb_mem = fb_mem = Memory(width=24, depth=self._w*self._h)
        rd_port = fb_mem.read_port(domain="sync")
        wr_port = fb_mem.write_port(domain="sync")

        m.submodules.renderer = renderer = Renderer(self._w, self._h)
        m.d.comb += wr_port.data.eq(renderer.fb_wr_data)
        m.d.comb += wr_port.en.eq(renderer.fb_wr_en)
        m.d.comb += wr_port.addr.eq(renderer.fb_wr_addr)

        m.d.comb += rd_port.addr.eq(self.fb_rd_addr)
        m.d.comb += self.fb_rd_data.eq(rd_port.data)
        m.d.comb += rd_port.en.eq(self.fb_rd_en)

        return m
