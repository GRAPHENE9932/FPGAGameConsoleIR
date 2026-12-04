from amaranth import Elaboratable, Module, Signal, Cat
from amaranth.build import Platform
from amaranth.lib.cdc import FFSynchronizer
from modules.shift_register import ShiftRegister

# Corresponds to the uPD6121 waveform.
class InfraredRX(Elaboratable):
    def __init__(self):
        # Inputs:
        self.ir_signal = Signal(1)
        # Outputs:
        self.cur_code = Signal(32)
        self.active = Signal(1)
        # Debug outputs:
        self.debug = Signal(32)

    def elaborate(self, platform: Platform) -> Module:
        m = Module()

        STATE_IDLE = 0
        STATE_HIGH_LEADER_CODE = 1
        STATE_LOW_LEADER_CODE = 2
        STATE_DATA_HIGH = 3
        STATE_DATA_LOW = 4
        STATE_STOP_BIT = 5

        CLK_FREQ = 50000000 if platform is None else platform.default_clk_frequency
        MIN_HIGH_LEADER_CODE_DUR = int(0.008 * CLK_FREQ) # Must be 9 ms, take 8.
        MIN_LOW_LEADER_CODE_DUR = int(0.00225 * CLK_FREQ) # Must be 2.25 ms, margin to 2.
        # Must be between 2.25 and 4.5 ms, take 3 ms.
        REPEAT_LOW_LEADER_CODE_BOUNDARY = int(0.003 * CLK_FREQ)
        MIN_DATA_IMPULSE_DUR = int(0.0004 * CLK_FREQ) # Must be 0.56 ms, take 0.40.
        ONE_AND_ZERO_GAP_BOUNDARY = int(0.00065 * CLK_FREQ) # Must be 0.56 ms, take 0.65.
        MIN_GAP_DUR = int(0.0003 * CLK_FREQ) # Must be 0.56 ms, take 0.30.
        MAX_GAP_DUR = int(0.002 * CLK_FREQ) # Must be 1.69 ms, take 2.00.
        IR_SIGNAL_HOLD_TIME = int(0.110 * CLK_FREQ) # Must be 108 ms, 110 ms for continuity.

        m.submodules.shift_reg = shift_reg = ShiftRegister(32)

        ir_sync = Signal(1)
        m.submodules.sync = FFSynchronizer(i=self.ir_signal, o=ir_sync)
        time_cnt = Signal(24) # Overflows after 335 ms at 50 MHz.
        active_time_left = Signal(24) # Overflows after 335 ms at 50 MHz.
        bits_read = Signal(5)
        state = Signal(3, init=STATE_IDLE)

        m.d.comb += self.cur_code.eq(shift_reg.value)
        m.d.comb += self.debug[0:9].eq(state)
        m.d.comb += self.debug[9].eq(self.active)
        m.d.comb += self.active.eq(active_time_left != 0)

        m.d.sync += shift_reg.shift_en.eq(0)

        with m.If(active_time_left == 0):
            m.d.sync += active_time_left.eq(0)
        with m.Else():
            m.d.sync += active_time_left.eq(active_time_left - 1)

        def submit_bit(bit: bool):
            m.d.sync += shift_reg.bit_in.eq(bit)
            m.d.sync += shift_reg.shift_en.eq(1)
            m.d.sync += time_cnt.eq(0)
            m.d.sync += bits_read.eq(bits_read + 1) # At 31 will overflow to 0.
            with m.If(bits_read == 31):
                m.d.sync += state.eq(STATE_STOP_BIT)
                m.d.sync += active_time_left.eq(IR_SIGNAL_HOLD_TIME)
            with m.Else():
                m.d.sync += state.eq(STATE_DATA_HIGH)

        with m.If(state == STATE_IDLE):
            with m.If(ir_sync):
                m.d.sync += state.eq(STATE_HIGH_LEADER_CODE)
                m.d.sync += time_cnt.eq(0)

        with m.Elif(state == STATE_HIGH_LEADER_CODE):
            with m.If(~ir_sync):
                with m.If(time_cnt < MIN_HIGH_LEADER_CODE_DUR):
                    # Corrupted Leader Code, back to square one.
                    m.d.sync += state.eq(STATE_IDLE)
                with m.Else():
                    m.d.sync += state.eq(STATE_LOW_LEADER_CODE)
                    m.d.sync += time_cnt.eq(0)
            with m.Else():
                m.d.sync += time_cnt.eq(time_cnt + 1)

        with m.Elif(state == STATE_LOW_LEADER_CODE):
            with m.If(ir_sync):
                with m.If(time_cnt < MIN_LOW_LEADER_CODE_DUR):
                    # Corrupted Leader Code, back to square one.
                    m.d.sync += state.eq(STATE_IDLE)
                with m.Elif(time_cnt < REPEAT_LOW_LEADER_CODE_BOUNDARY):
                    m.d.sync += state.eq(STATE_IDLE)
                    m.d.sync += active_time_left.eq(IR_SIGNAL_HOLD_TIME)
                with m.Else():
                    m.d.sync += state.eq(STATE_DATA_HIGH)
                    m.d.sync += time_cnt.eq(0)
            with m.Else():
                m.d.sync += time_cnt.eq(time_cnt + 1)

        with m.Elif(state == STATE_DATA_HIGH):
            with m.If(~ir_sync):
                with m.If(time_cnt < MIN_DATA_IMPULSE_DUR):
                    # Corrupted data impulse, back to square one.
                    m.d.sync += state.eq(STATE_IDLE)
                with m.Else():
                    m.d.sync += state.eq(STATE_DATA_LOW)
                    m.d.sync += time_cnt.eq(0)
            with m.Else():
                m.d.sync += time_cnt.eq(time_cnt + 1)

        with m.Elif(state == STATE_DATA_LOW):
            with m.If(ir_sync):
                with m.If(time_cnt < MIN_GAP_DUR):
                    m.d.sync += state.eq(STATE_IDLE) # Low time is too short, reset.
                    m.d.sync += shift_reg.shift_en.eq(0)
                with m.Elif(time_cnt < ONE_AND_ZERO_GAP_BOUNDARY):
                    submit_bit(False)
                with m.Elif(time_cnt < MAX_GAP_DUR):
                    submit_bit(True)
                with m.Else():
                    m.d.sync += state.eq(STATE_IDLE) # Low time is too long, reset.
            with m.Else():
                m.d.sync += time_cnt.eq(time_cnt + 1)

        with m.Elif(state == STATE_STOP_BIT):
            with m.If(~ir_sync):
                m.d.sync += state.eq(STATE_IDLE)

        return m
