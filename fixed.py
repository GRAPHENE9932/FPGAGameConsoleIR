from amaranth import Signal

FIXED_WIDTH: int = 20

FIXED_MAX: int = 2 ** (FIXED_WIDTH - 1) - 1
FIXED_MIN: int = 2 ** (FIXED_WIDTH - 1)
FIXED_MIN_INCREMENT: float = 2.0 ** (-FIXED_WIDTH // 2)

def fixed_negate(val: int) -> int:
    return (~val & (2 ** FIXED_WIDTH - 1)) + 1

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
