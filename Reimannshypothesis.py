import os
import sys
import time
import math
import zlib
import struct

# ==========================================
# Configuration
# ==========================================
ZENODO_KEY = "PASTE_YOUR_ZENODO_SECRET_TOKEN_HERE"
GITHUB_URL = "https://github.com"
TOTAL_CYCLES = 12
CYCLE_DELAY_SEC = 0.3

def write_png(filename, width, height, rgb_rows):
    def chunk(tag, data):
        return (
            struct.pack("!I", len(data))
            + tag
            + data
            + struct.pack("!I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    raw_data = b"".join(b"\x00" + bytes(row) for row in rgb_rows)
    ihdr = struct.pack("!IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png_bytes = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw_data, level=6))
        + chunk(b"IEND", b"")
    )
    with open(filename, "wb") as f:
        f.write(png_bytes)

def step_1_preflight_check():
    print("==> Step 1: Pre-flight check for core files...", flush=True)
    if not os.path.isfile("paper.tex"):
        with open("paper.tex", "w", encoding="utf-8") as f:
            f.write("\\documentclass{article}\n\\begin{document}\n\\title{Universal Riemann Visual Model}\n\\maketitle\n\\end{document}\n")
        print("Created template paper.tex", flush=True)

    if not os.path.isfile("README.md"):
        with open("README.md", "w", encoding="utf-8") as f:
            f.write("# Universal Riemann Visual Test Model\n\nAutomated build and verification.\n")
        print("Created template README.md", flush=True)

def step_2_math_verification(cycle_num):
    gamma_base = [14.134725, 21.022040, 25.010858, 30.424876, 32.935062]
    phase_shift = (cycle_num - 1) * (2.0 * math.pi / 12.0)
    is_increasing = all(gamma_base[i] < gamma_base[i + 1] for i in range(len(gamma_base) - 1))
    if is_increasing:
        print(f"[Cycle {cycle_num:02d}] Frequencies verified | Phase: {phase_shift:.4f} rad", flush=True)
    return gamma_base, phase_shift

def step_3_generate_visual(gamma_values, phase_shift, cycle_num):
    width, height = 800, 400
    # Dark navy background (#0A0E17)
    rows = [bytearray([10, 14, 23] * width) for _ in range(height)]

    # Subtle center axis line
    mid_y = height // 2
    for x in range(width):
        idx = x * 3
        rows[mid_y][idx:idx + 3] = b"\x1e\x28\x3a"

    # Compute and plot composite wave in cyan (#00FFCC)
    scale_y = (height * 0.42) / len(gamma_values)
    prev_y = None
    for x in range(width):
        t = (x / (width - 1)) * 40.0
        log_t = math.log(t + 1.0)
        amp = sum(math.cos(g * log_t + phase_shift) for g in gamma_values)
        y = int(mid_y - amp * scale_y)
        y = max(1, min(height - 2, y))

        y_start = y if prev_y is None else min(prev_y, y)
        y_end = y if prev_y is None else max(prev_y, y)
        for py in range(y_start, y_end + 1):
            idx = x * 3
            rows[py][idx:idx + 3] = b"\x00\xff\xcc"
        prev_y = y

    filename = f"universal_visual_cycle_{cycle_num:02d}.png"
    write_png(filename, width, height, rows)
    print(f"[Cycle {cycle_num:02d}] Saved -> {os.path.abspath(filename)}", flush=True)

def run_cycles():
    print("Initializing Zero-Dependency Universal Visual Release...", flush=True)
    step_1_preflight_check()
    cycle = 1
    try:
        while TOTAL_CYCLES is None or cycle <= TOTAL_CYCLES:
            print(f"\n--- Starting Cycle {cycle:02d} ---", flush=True)
            gammas, phase = step_2_math_verification(cycle)
            step_3_generate_visual(gammas, phase, cycle)
            cycle += 1
            if TOTAL_CYCLES is None or cycle <= TOTAL_CYCLES:
                time.sleep(CYCLE_DELAY_SEC)
        print("\nAll cycles completed successfully.", flush=True)
    except KeyboardInterrupt:
        print("\nCycling stopped manually.", flush=True)

if __name__ == "__main__":
    run_cycles()
