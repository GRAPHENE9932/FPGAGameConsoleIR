from amaranth import Elaboratable
from modules.shift_register import ShiftRegister
from modules.infrared_rx import InfraredRX
from modules.renderer import RendererWithMemory
from modules.trig_func_lut import TrigFuncLUT
import fixed
from amaranth.back import verilog
import subprocess
import os

VERILATOR_EXE = "verilator"
MAKE_EXE = "make"
BEAR_EXE = "bear"

GEN_COMPILE_COMMANDS = True
VERILOG_DIR = "build_verilog"
VERILATOR_DIR = "build_verilator"

def run_test(module: Elaboratable, ports: list, name: str,
             defines: list[tuple[str, str]] = []) -> None:
    code_v = verilog.convert(module, name=name, ports=ports)
    os.makedirs(VERILOG_DIR, exist_ok=True)
    with open(f"{VERILOG_DIR}/{name}.v", "w") as file:
        file.write(code_v)

    define_args: str = " ".join([f"-D{def_name}={def_val}" for (def_name, def_val) in defines])

    subprocess.run([VERILATOR_EXE, "--cc", f"{VERILOG_DIR}/{name}.v",
                    "--exe", f"testbenches/{name}.cpp",
                    "--top-module", name,
                    "--Mdir", VERILATOR_DIR,
                    "-Wno-lint", "-Wno-style", "-Wno-fatal",
                    "-CFLAGS", f"-std=c++23 {define_args}",
                    "-LDFLAGS", "-lSDL3"],
                    check=True)

    if GEN_COMPILE_COMMANDS:
        subprocess.run([BEAR_EXE, "--",
                        MAKE_EXE, f"--directory={VERILATOR_DIR}", "-f", f"V{name}.mk"],
                        check=True)
    else:
        subprocess.run([MAKE_EXE, f"--directory={VERILATOR_DIR}", "-f", f"V{name}.mk"],
                       check=True)

    subprocess.run([f"{VERILATOR_DIR}/V{name}"], check=True)

def run_trig_func_lut_test(granularity_bits: int, ports: int):
    trig_func_lut = TrigFuncLUT(granularity_bits, ports)
    port_signals = []
    for i in range(ports):
        port_signals.append(trig_func_lut.val_in[i])
        port_signals.append(trig_func_lut.func[i])
        port_signals.append(trig_func_lut.val_out[i])

    run_test(trig_func_lut, port_signals, "trig_func_lut",
             [("GRANULARITY_BITS", str(granularity_bits)),
              ("PORTS", str(ports)),
              ("FIXED_WIDTH", str(fixed.FIXED_WIDTH))])

if __name__ == "__main__":
    run_trig_func_lut_test(9, 2)
    run_trig_func_lut_test(10, 2)
    run_trig_func_lut_test(9, 3)
    run_trig_func_lut_test(10, 3)
    run_trig_func_lut_test(9, 4)
    run_trig_func_lut_test(10, 4)

    rendmem = RendererWithMemory(320, 240)
    run_test(rendmem, [rendmem.fb_rd_addr, rendmem.fb_rd_en, rendmem.fb_rd_data], "renderer_with_memory")

    sr = ShiftRegister(32)
    run_test(sr, [sr.bit_in, sr.shift_en, sr.value], "shift_register")

    ir_rx = InfraredRX()
    run_test(ir_rx, [ir_rx.ir_signal, ir_rx.cur_code, ir_rx.active, ir_rx.debug], "infrared_rx")
