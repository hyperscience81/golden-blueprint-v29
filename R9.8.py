import math

# Example footprint: 900 sq ft (e.g., 24 ft x 37.5 ft or 24 ft x 44 ft = 1056 sq ft)
# Let's provide a clear, ready-to-use calculation based on a 24 ft x 38 ft (~912 sq ft) or 24 ft x 44 ft (1,056 sq ft) structure with 9 ft walls, plus exact per-100-sq-ft multipliers so any dimension swaps instantly.

# Let's calculate for a 24 ft x 44 ft (1,056 sq ft) footprint with 9 ft walls (standard 24/44 dimensions):
L = 44.0
W = 24.0
H = 9.0

floor_area = L * W
ceiling_area = L * W
perimeter = 2 * (L + W)
gross_wall_area = perimeter * H
net_wall_area = gross_wall_area * 0.85 # deducting ~15% for windows/doors

# Pallet coverage from HempWool specs:
# R-13 (3.5"): 400 sq ft/pallet
# R-20 (5.5"): 256 sq ft/pallet
# R-28 (7.5"): 192 sq ft/pallet

# 4x8 sheets = 32 sq ft per sheet
sheets_wall = math.ceil((gross_wall_area * 1.10) / 32.0) # 10% waste
sheets_ceiling = math.ceil((ceiling_area * 1.10) / 32.0)
sheets_floor = math.ceil((floor_area * 1.10) / 32.0)

# Fasteners for 2" exterior compressed board over 1/2" sheathing into studs @ 16" OC:
# Screw length: 2" board + 0.5" sheathing + 1.5" stud embedment = 4.0" structural washer-head screws
# ~32 screws per 4x8 sheet (12" OC perimeter, 16" OC field)
screws_ext_board = sheets_wall * 32

# Drywall screws (1-5/8" coarse/fine for 5/8" Type X): ~36 per 4x8 sheet
drywall_screws_wall_ceil = (sheets_wall + sheets_ceiling) * 36

print(f"Footprint: {floor_area} sq ft | Perimeter: {perimeter} ft | Gross Wall: {gross_wall_area} sq ft | Net Wall (85%): {net_wall_area:.1f} sq ft")
print(f"Wall R-20 pallets (256 sf/pallet): {net_wall_area / 256:.2f} pallets ({math.ceil(net_wall_area / 256)} pallets)")
print(f"Ceiling R-28 pallets (192 sf/pallet): {ceiling_area / 192:.2f} pallets ({math.ceil(ceiling_area / 192)} pallets)")
print(f"Ceiling cross-layer R-13 pallets (400 sf/pallet): {ceiling_area / 400:.2f} pallets ({math.ceil(ceiling_area / 400)} pallets)")
print(f"Floor R-28 pallets (192 sf/pallet): {floor_area / 192:.2f} pallets ({math.ceil(floor_area / 192)} pallets)")
print(f"4x8 exterior compressed boards (10% waste): {sheets_wall} sheets")
print(f"4x8 Type X 5/8 drywall sheets (walls + ceiling, 10% waste): {sheets_wall + sheets_ceiling} sheets")
print(f"4-inch structural washer-head screws (exterior board): {screws_ext_board} screws")
print(f"1-5/8 inch drywall screws (5/8 Type X): {drywall_screws_wall_ceil} screws")
