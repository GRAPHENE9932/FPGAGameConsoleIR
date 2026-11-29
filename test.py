from modules.shift_register import ShiftRegister
from amaranth.back import verilog
import subprocess
import os

VERILATOR_EXE = "verilator"
MAKE_EXE = "make"
BEAR_EXE = "bear"

GEN_COMPILE_COMMANDS = True
VERILOG_DIR = "build_verilog"
VERILATOR_DIR = "build_verilator"

if __name__ == "__main__":
    module = ShiftRegister(32)
    code_v = verilog.convert(module, name="shift_register",
                             ports=[module.bit_in, module.shift_en, module.value])
    os.makedirs(VERILOG_DIR, exist_ok=True)
    with open(f"{VERILOG_DIR}/shift_register.v", "w") as file:
        file.write(code_v)

    subprocess.run([VERILATOR_EXE, "--cc", f"{VERILOG_DIR}/shift_register.v",
                    "--exe", "testbenches/shift_register.cpp",
                    "--top-module", "shift_register",
                    "--Mdir", VERILATOR_DIR,
                    "-CFLAGS", "-std=c++23"])

    if GEN_COMPILE_COMMANDS:
        subprocess.run([BEAR_EXE, "--",
                        MAKE_EXE, f"--directory={VERILATOR_DIR}", "-f", "Vshift_register.mk"])
    else:
        subprocess.run([MAKE_EXE, f"--directory={VERILATOR_DIR}", "-f", "Vshift_register.mk"])

    subprocess.run([f"{VERILATOR_DIR}/Vshift_register"])
