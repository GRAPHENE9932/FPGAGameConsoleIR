from amaranth import Signal

FIXED_WIDTH: int = 20

FIXED_FRAC_MASK: int = 2 ** (FIXED_WIDTH // 2) - 1
FIXED_WHOLE_MASK: int = 2 ** FIXED_WIDTH - 1 - FIXED_FRAC_MASK

FIXED_MAX: int = 2 ** (FIXED_WIDTH - 1) - 1
FIXED_MIN: int = 2 ** (FIXED_WIDTH - 1)
FIXED_MIN_INCREMENT: float = 2.0 ** (-FIXED_WIDTH // 2)

BAM_90DEG: int = 2 ** (FIXED_WIDTH - 2)
BAM_180DEG: int = 2 ** (FIXED_WIDTH - 1)
BAM_270DEG: int = BAM_90DEG * 3

def fixed_negate(val: int) -> int:
    return (~val & (2 ** FIXED_WIDTH - 1)) + 1

def fixed_negate_sig(val: Signal) -> Signal:
    assert(val.width == FIXED_WIDTH)
    return ~val + 1

def fixed_round_down_sig(val: Signal) -> Signal:
    return val & FIXED_WHOLE_MASK

def fixed_round_up_sig(val: Signal) -> Signal:
    return fixed_round_down_sig(val + FIXED_FRAC_MASK)

def fixed_mul_sig(a: Signal, b: Signal) -> Signal:
    return (a * b) >> FIXED_WIDTH

# Converts a float to a fixed point number, rounding down.
def float_to_fixed(val: float) -> int:
    if val >= 2 ** (FIXED_WIDTH // 2 - 1):
        return FIXED_MAX

    if val <= -(2 ** (FIXED_WIDTH // 2 - 1)):
        return FIXED_MIN

    whole: int = int(abs(val))
    fractional: int = int(abs(val) * 2 ** (FIXED_WIDTH // 2)) % 2 ** (FIXED_WIDTH // 2)

    res: int = (whole << (FIXED_WIDTH // 2)) | fractional
    if val < 0.0:
        return fixed_negate(res)
    else:
        return res

# Converts a binary angular measurement where FIXED_MIN=-180 deg, FIXED_MAX=almost 180 deg to
# radians.
def bam_to_radians(bam: int) -> float:
    if bam & (1 << (FIXED_WIDTH - 1)): # Tests if it is negative.
        bam = fixed_negate(bam)
        return -(bam * 180.0 / (FIXED_MAX + 1))
    else:
        return bam * 180.0 / (FIXED_MAX + 1)
