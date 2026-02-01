import math
import streamlit as st

# MUST be first Streamlit command
st.set_page_config(page_title="Framing Math", layout="wide")

# ============================================================
# Helpers
# ============================================================
def ft_in_to_inches(ft: float, inch: float) -> float:
    return ft * 12.0 + inch

def inches_to_ft_in(x: float) -> tuple[int, float]:
    ft = int(x // 12)
    inch = x - ft * 12
    return ft, inch

def fmt_in(x: float, decimals: int = 2) -> str:
    ft, inch = inches_to_ft_in(x)
    return f"{x:.{decimals}f} in  ({ft} ft {inch:.{decimals}f} in)"

def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))

def pitch_angle_deg(pitch_rise_per_12: float) -> float:
    return math.degrees(math.atan(pitch_rise_per_12 / 12.0))

def rise_from_run(run_in: float, pitch_rise_per_12: float) -> float:
    return run_in * (pitch_rise_per_12 / 12.0)

def rafter_len(run_in: float, rise_in: float) -> float:
    return math.sqrt(run_in * run_in + rise_in * rise_in)

def hip_or_valley_len_45(common_run_in: float, rise_in: float) -> float:
    # 45° in plan assumption (equal pitches in a rectangle hip/valley situation)
    diag_run = common_run_in * math.sqrt(2.0)
    return math.sqrt(diag_run * diag_run + rise_in * rise_in)

def roof_output_grid(title: str, items: list[tuple[str, float]], cols: int = 3):
    st.subheader(title)
    grid = st.columns(cols)
    for i, (label, val) in enumerate(items):
        with grid[i % cols]:
            st.write(f"**{label}**")
            st.write(fmt_in(val))

def angle_output_grid(title: str, items: list[tuple[str, float]], cols: int = 3):
    st.subheader(title)
    grid = st.columns(cols)
    for i, (label, val) in enumerate(items):
        with grid[i % cols]:
            st.write(f"**{label}**")
            st.write(f"{val:.2f}°")

# ============================================================
# Jack table (kept inside expander so UI stays clean)
# ============================================================
def build_jack_table(common_run_in: float, pitch: float, overhang_in: float, spacing_in: float, count: int):
    rows = []
    for i in range(1, count + 1):
        run_plate = max(0.0, common_run_in - i * spacing_in)
        rise_plate = rise_from_run(run_plate, pitch)
        len_plate = rafter_len(run_plate, rise_plate)

        run_oh = run_plate + overhang_in
        rise_oh = rise_from_run(run_oh, pitch)
        len_oh = rafter_len(run_oh, rise_oh)

        rows.append(
            {
                "Jack #": i,
                "Run to plate": fmt_in(run_plate),
                "Len to plate": fmt_in(len_plate),
                "Len w/ overhang": fmt_in(len_oh),
            }
        )
    return rows

# ============================================================
# Stairs math
# ============================================================
def stair_run_math(total_rise_in: float, target_riser_in: float, target_tread_in: float) -> dict:
    if total_rise_in <= 0:
        raise ValueError("Total rise must be > 0")
    if target_riser_in <= 0:
        raise ValueError("Target riser must be > 0")
    if target_tread_in <= 0:
        raise ValueError("Target tread must be > 0")

    risers = max(1, int(round(total_rise_in / target_riser_in)))
    actual_riser = total_rise_in / risers
    treads = max(0, risers - 1)
    total_run = treads * target_tread_in

    stringer_len = math.sqrt(total_rise_in**2 + total_run**2) if total_run > 0 else total_rise_in
    angle_deg = math.degrees(math.atan2(total_rise_in, total_run)) if total_run > 0 else 90.0

    return {
        "rise": total_rise_in,
        "risers": risers,
        "actual_riser": actual_riser,
        "treads": treads,
        "run": total_run,
        "stringer_len": stringer_len,
        "angle_deg": angle_deg,
    }

# ============================================================
# Valley math (two pitches)
# Model: two roof planes meeting at a 90° inside corner.
# Plane A rises with pitchA along x direction; Plane B rises with pitchB along y direction.
# Intersection line (valley) satisfies: (pA/12)x = (pB/12)y  ->  y = (pA/pB) x
# You provide a plan distance d from corner to the plate point along the valley line.
# ============================================================
def valley_two_pitch(pitch_a: float, pitch_b: float, valley_plan_distance_in: float) -> dict:
    if pitch_a <= 0 or pitch_b <= 0:
        raise ValueError("Both pitches must be > 0.")
    if valley_plan_distance_in <= 0:
        raise ValueError("Valley plan distance must be > 0.")

    r = pitch_a / pitch_b  # y = r*x
    # direction vector in plan is (1, r). Normalize it.
    denom = math.sqrt(1.0 + r * r)
    ux = 1.0 / denom
    uy = r / denom

    x = valley_plan_distance_in * ux
    y = valley_plan_distance_in * uy

    # Rise from either plane
    rise = (pitch_a / 12.0) * x  # equals (pitch_b/12)*y

    length_3d = math.sqrt(valley_plan_distance_in**2 + rise**2)

    # Plan angle of valley relative to x direction
    plan_angle_deg = math.degrees(math.atan2(y, x))

    # Equivalent valley pitch: rise per 12 of valley plan run
    equiv_pitch = 12.0 * (rise / valley_plan_distance_in)

    return {
        "plan_angle_deg": plan_angle_deg,
        "plan_distance": valley_plan_distance_in,
        "x_component": x,
        "y_component": y,
        "rise": rise,
        "valley_length": length_3d,
        "equiv_pitch": equiv_pitch,
    }

# ============================================================
# Birdsmouth math (simple + useful on site)
# Given pitch and plate width, the vertical notch depth is:
#   notch_depth = plate_width * (pitch/12)
# Heel height estimate:
#   heel_height = rafter_depth - notch_depth
# (This is the common way crews sanity-check; real heel height depends on exact layout/seat.)
# ============================================================
def birdsmouth_calc(pitch: float, plate_width_in: float, rafter_depth_in: float) -> dict:
    if pitch <= 0:
        raise ValueError("Pitch must be > 0.")
    if plate_width_in <= 0:
        raise ValueError("Plate width must be > 0.")
    if rafter_depth_in <= 0:
        raise ValueError("Rafter depth must be > 0.")

    notch_depth = plate_width_in * (pitch / 12.0)
    heel_height = rafter_depth_in - notch_depth
    max_notch = rafter_depth_in * 0.25  # common rule-of-thumb limit

    return {
        "notch_depth": notch_depth,
        "heel_height_est": heel_height,
        "max_notch_25pct": max_notch,
        "over_limit": notch_depth > max_notch,
    }

# ============================================================
# Shared Roof Inputs
# ============================================================
def input_rectangle_plan(key_prefix: str):
    c1, c2, c3 = st.columns(3)

    with c1:
        pitch = st.number_input(
            "Roof pitch (rise in per 12)",
            min_value=0.0,
            value=6.0,
            step=0.25,
            key=f"{key_prefix}_pitch",
        )
        st.write(f"Pitch angle: {pitch_angle_deg(pitch):.2f}°")

    with c2:
        st.write("Building width")
        w_ft = st.number_input("Width feet", min_value=0.0, value=24.0, step=0.5, key=f"{key_prefix}_w_ft")
        w_in = st.number_input("Width extra inches", min_value=0.0, value=0.0, step=0.5, key=f"{key_prefix}_w_in")

    with c3:
        st.write("Building length")
        l_ft = st.number_input("Length feet", min_value=0.0, value=40.0, step=0.5, key=f"{key_prefix}_l_ft")
        l_in = st.number_input("Length extra inches", min_value=0.0, value=0.0, step=0.5, key=f"{key_prefix}_l_in")

    width_in = ft_in_to_inches(w_ft, w_in)
    length_in = ft_in_to_inches(l_ft, l_in)

    o1, o2 = st.columns(2)
    with o1:
        eave_oh = st.number_input(
            "Overhang (horizontal inches) 0 if none",
            min_value=0.0,
            value=16.0,
            step=0.5,
            key=f"{key_prefix}_oh",
        )
    with o2:
        st.number_input(
            "Ridge board thickness (optional) (in)",
            min_value=0.0,
            value=0.0,
            step=0.125,
            key=f"{key_prefix}_ridge_thk",
        )
        st.caption("This rewrite keeps ridge thickness out of the math for now to stay clean and predictable.")

    if width_in <= 0 or length_in <= 0:
        st.warning("Width and length must be > 0.")
        st.stop()

    return pitch, width_in, length_in, eave_oh

# ============================================================
# Directions (re-usable)
# ============================================================
def directions_box(title: str, bullets: list[str]):
    with st.expander(f"Directions: {title}", expanded=False):
        st.write("\n".join([f"- {b}" for b in bullets]))

# ============================================================
# ROOFS (tabs)
# ============================================================
def roof_gable():
    st.caption("Gable roof: centered ridge, equal pitch both sides.")

    pitch, width_in, length_in, oh = input_rectangle_plan("gable")

    run = width_in / 2.0
    ridge_height = rise_from_run(run, pitch)

    common_len_plate = rafter_len(run, ridge_height)
    common_len_oh = rafter_len(run + oh, rise_from_run(run + oh, pitch))

    roof_output_grid(
        "Core results",
        [
            ("Common run (half width)", run),
            ("Ridge height (above plate)", ridge_height),
            ("Common length to plate", common_len_plate),
            ("Common length w/ overhang", common_len_oh),
        ],
    )

    angle_output_grid(
        "Angles",
        [
            ("Plumb cut angle (common)", pitch_angle_deg(pitch)),
        ],
        cols=3,
    )

    with st.expander("Jack tables (optional)", expanded=False):
        spacing = st.selectbox("Spacing", [16.0, 19.2, 24.0], index=0, key="gable_jack_spacing")
        count = st.slider("Rows", 6, 30, 12, 1, key="gable_jack_count")
        st.dataframe(build_jack_table(run, pitch, oh, spacing, count), use_container_width=True)

    directions_box(
        "Gable roof layout",
        [
            "Measure building width (outside of plates if that’s how you frame) and divide by 2 for the common run.",
            "On the rafter, mark the plumb cut at the top using your pitch.",
            "From the plumb line, measure your rafter length down to the birdsmouth layout point.",
            "Cut birdsmouth (seat on plate), then measure out overhang to tail plumb cut.",
            "Ridge height shown here is rise above the top plate at the ridge line (not including ridge board thickness).",
        ],
    )

def roof_hip():
    st.caption("Hip roof: rectangle plan, equal pitch, 45° hips in plan (standard).")

    pitch, width_in, length_in, oh = input_rectangle_plan("hip")

    common_run = width_in / 2.0
    ridge_height = rise_from_run(common_run, pitch)

    common_len_plate = rafter_len(common_run, ridge_height)
    common_len_oh = rafter_len(common_run + oh, rise_from_run(common_run + oh, pitch))

    hip_len_plate = hip_or_valley_len_45(common_run, ridge_height)
    hip_len_oh = hip_or_valley_len_45(common_run + oh, rise_from_run(common_run + oh, pitch))

    long_side = max(length_in, width_in)
    short_side = min(length_in, width_in)
    ridge_len = max(0.0, long_side - short_side)

    roof_output_grid(
        "Core results",
        [
            ("Common run (half width)", common_run),
            ("Ridge height (above plate)", ridge_height),
            ("Common length to plate", common_len_plate),
            ("Common length w/ overhang", common_len_oh),
            ("Hip length to plate (45°)", hip_len_plate),
            ("Hip length w/ overhang (45°)", hip_len_oh),
            ("Ridge length (rectangle hip)", ridge_len),
        ],
    )

    angle_output_grid(
        "Angles",
        [
            ("Common plumb cut", pitch_angle_deg(pitch)),
            ("Plan angle (hip/valley)", 45.0),
        ],
        cols=3,
    )

    with st.expander("Jack tables (optional)", expanded=False):
        spacing = st.selectbox("Spacing", [16.0, 19.2, 24.0], index=0, key="hip_jack_spacing")
        count = st.slider("Rows", 6, 30, 12, 1, key="hip_jack_count")
        st.dataframe(build_jack_table(common_run, pitch, oh, spacing, count), use_container_width=True)

    directions_box(
        "Hip roof layout",
        [
            "Common run is half the building width.",
            "Ridge height is rise above top plate at centerline.",
            "Hip length shown assumes a true 45° plan hip (square corners, equal pitches).",
            "If the plan is out of square, hip and jack lengths change in the real world.",
            "Layout commons first, then hips, then jacks.",
        ],
    )

def roof_shed():
    st.caption("Shed roof (mono pitch): one plane across full width.")

    c1, c2, c3 = st.columns(3)
    with c1:
        pitch = st.number_input("Roof pitch (rise in per 12)", min_value=0.0, value=3.0, step=0.25, key="shed_pitch")
        st.write(f"Pitch angle: {pitch_angle_deg(pitch):.2f}°")
    with c2:
        w_ft = st.number_input("Width feet (run direction)", min_value=0.0, value=20.0, step=0.5, key="shed_w_ft")
        w_in = st.number_input("Width extra inches", min_value=0.0, value=0.0, step=0.5, key="shed_w_in")
    with c3:
        oh = st.number_input("Overhang (horizontal inches) 0 if none", min_value=0.0, value=12.0, step=0.5, key="shed_oh")

    width_in = ft_in_to_inches(w_ft, w_in)
    if width_in <= 0:
        st.stop()

    run = width_in
    rise = rise_from_run(run, pitch)
    rafter_plate = rafter_len(run, rise)

    run_oh = run + oh
    rafter_oh = rafter_len(run_oh, rise_from_run(run_oh, pitch))

    roof_output_grid(
        "Core results",
        [
            ("Run (full width)", run),
            ("Rise (high wall above low wall)", rise),
            ("Rafter length to plate", rafter_plate),
            ("Rafter length w/ overhang", rafter_oh),
        ],
    )

    directions_box(
        "Shed roof layout",
        [
            "Measure total horizontal run (low wall to high wall).",
            "Rise shown is the height difference between the walls for that run.",
            "Mark top plumb cut using pitch, measure rafter length down to birdsmouth, then tail.",
            "Verify bearing and birdsmouth notch limits for your rafter size.",
        ],
    )

def roof_polygon_pyramid():
    st.caption("N-sided roof (regular polygon) to a point. Great for 6/8/12-sided rooms.")

    c1, c2, c3 = st.columns(3)
    with c1:
        n = st.number_input("Number of sides (N)", min_value=3, value=12, step=1, key="poly_n")
        pitch = st.number_input("Roof pitch (rise in per 12)", min_value=0.0, value=6.0, step=0.25, key="poly_pitch")
        st.write(f"Pitch angle: {pitch_angle_deg(pitch):.2f}°")
    with c2:
        dim_type = st.selectbox("Plan dimension type", ["Across flats", "Across corners"], key="poly_dim_type")
        d_ft = st.number_input("Dimension feet", min_value=0.0, value=12.0, step=0.5, key="poly_d_ft")
        d_in = st.number_input("Dimension extra inches", min_value=0.0, value=0.0, step=0.5, key="poly_d_in")
        dim_total = ft_in_to_inches(d_ft, d_in)
    with c3:
        oh = st.number_input("Overhang (horizontal inches) 0 if none", min_value=0.0, value=16.0, step=0.5, key="poly_oh")
        show_layout = st.checkbox("Show layout numbers", value=True, key="poly_show")

    if dim_total <= 0:
        st.stop()

    ang = math.pi / n
    cos_ang = math.cos(ang)
    sin_ang = math.sin(ang)

    if dim_type == "Across flats":
        a = dim_total / 2.0  # apothem
        R = a / cos_ang      # circumradius
    else:
        R = dim_total / 2.0
        a = R * cos_ang

    side_len = 2.0 * R * sin_ang
    perimeter = side_len * n

    rise_center = rise_from_run(a, pitch)
    common_len = rafter_len(a, rise_center)
    corner_len = rafter_len(R, rise_center)

    a2 = a + oh
    R2 = a2 / cos_ang
    rise2 = rise_from_run(a2, pitch)
    common_len_oh = rafter_len(a2, rise2)
    corner_len_oh = rafter_len(R2, rise2)

    roof_output_grid(
        "Core results",
        [
            ("Rise to apex", rise_center),
            ("Run to wall midpoint (apothem)", a),
            ("Run to corner (radius)", R),
            ("Common rafter to plate", common_len),
            ("Corner rafter to corner", corner_len),
            ("Common rafter w/ overhang", common_len_oh),
            ("Corner rafter w/ overhang", corner_len_oh),
        ],
    )

    if show_layout:
        with st.expander("Layout numbers", expanded=False):
            st.write(f"Each side length: **{fmt_in(side_len)}**")
            st.write(f"Perimeter: **{fmt_in(perimeter)}**")
            st.write(f"Interior angle: **{((n - 2) * 180.0 / n):.2f}°**")
            st.write(f"Center angle per side: **{(360.0 / n):.2f}°**")

    directions_box(
        "Polygon pyramid layout",
        [
            "Across flats means wall-to-wall through the center touching midpoints; across corners means point-to-point through the center.",
            "Common rafter runs from center to midpoint of a side; corner rafter runs from center to a corner.",
            "Cut one test rafter and dry-fit before you cut the whole set.",
        ],
    )

# ============================================================
# VALLEY (two pitches)
# ============================================================
def page_valleys():
    st.header("Valleys (Two Pitches)")
    st.caption("For an inside corner where two roof planes meet. Put both pitches in, and the distance from the inside corner to where the valley lands on the plate (plan distance).")

    c1, c2, c3 = st.columns(3)
    with c1:
        pitch_a = st.number_input("Roof A pitch (rise per 12)", min_value=0.0, value=6.0, step=0.25, key="val_pitch_a")
        st.write(f"A pitch angle: {pitch_angle_deg(pitch_a):.2f}°")
    with c2:
        pitch_b = st.number_input("Roof B pitch (rise per 12)", min_value=0.0, value=8.0, step=0.25, key="val_pitch_b")
        st.write(f"B pitch angle: {pitch_angle_deg(pitch_b):.2f}°")
    with c3:
        d_ft = st.number_input("Valley plan distance feet", min_value=0.0, value=10.0, step=0.5, key="val_d_ft")
        d_in = st.number_input("Valley plan distance extra inches", min_value=0.0, value=0.0, step=0.5, key="val_d_in")
        d = ft_in_to_inches(d_ft, d_in)

    try:
        out = valley_two_pitch(pitch_a, pitch_b, d)

        roof_output_grid(
            "Valley results",
            [
                ("Plan distance (corner → plate along valley)", out["plan_distance"]),
                ("Rise at that point", out["rise"]),
                ("Valley length (3D)", out["valley_length"]),
                ("X component (Roof A run component)", out["x_component"]),
                ("Y component (Roof B run component)", out["y_component"]),
            ],
            cols=3,
        )

        angle_output_grid(
            "Valley angles",
            [
                ("Valley plan angle from Roof A direction", out["plan_angle_deg"]),
            ],
            cols=3,
        )

        st.subheader("Valley pitch equivalent")
        st.write(f"**Equivalent valley pitch:** {out['equiv_pitch']:.3f} in rise per 12 in run (along the valley plan run)")

        directions_box(
            "Valley measurement + layout",
            [
                "This model assumes two roof planes meet at a 90° inside corner (typical L-roof valley condition).",
                "Measure the plan distance from the inside corner to where the valley rafter hits the plate line (along the valley line).",
                "If pitches are different, the valley line in plan is NOT 45°; this calculator gives the true plan angle.",
                "Use the valley length output as your starting stock length; real jobs still need checking against fascia, overhang, and actual ridge/valley board details.",
                "Cut one test valley and confirm fit before producing the full set.",
            ],
        )

    except Exception as e:
        st.error(str(e))

# ============================================================
# BIRDSMOUTH
# ============================================================
def page_birdsmouth():
    st.header("Birdsmouth")
    st.caption("Quick birdsmouth notch depth + heel height sanity check, with a notch limit warning.")

    c1, c2, c3 = st.columns(3)
    with c1:
        pitch = st.number_input("Roof pitch (rise per 12)", min_value=0.0, value=6.0, step=0.25, key="bm_pitch")
        st.write(f"Pitch angle: {pitch_angle_deg(pitch):.2f}°")
    with c2:
        plate_width = st.number_input("Plate width (in)", min_value=0.0, value=3.5, step=0.125, key="bm_plate")
        st.caption("Typical: 2x4 plate = 3.5 in, 2x6 plate = 5.5 in")
    with c3:
        rafter_depth = st.number_input("Rafter actual depth (in)", min_value=0.0, value=7.25, step=0.125, key="bm_rafter")
        st.caption("Example actual depths: 2x6=5.5, 2x8=7.25, 2x10=9.25, 2x12=11.25")

    try:
        out = birdsmouth_calc(pitch, plate_width, rafter_depth)

        roof_output_grid(
            "Birdsmouth results",
            [
                ("Seat cut depth (vertical notch depth)", out["notch_depth"]),
                ("Max notch (25% of rafter depth)", out["max_notch_25pct"]),
                ("Heel height estimate", out["heel_height_est"]),
            ],
            cols=3,
        )

        if out["over_limit"]:
            st.warning("Notch depth is over 25% of rafter depth. Many crews avoid that. Consider bigger rafter, raised heel, or different bearing detail.")
        else:
            st.success("Notch depth is within the 25% rule-of-thumb check.")

        directions_box(
            "Birdsmouth how-to (marking)",
            [
                "Crown the rafter and keep all your layout on the same face.",
                "Mark the top plumb cut first (using the pitch).",
                "From that plumb line, measure down the rafter to your birdsmouth location (based on layout).",
                "At the birdsmouth point, use a framing square: set the tongue to 12 and the body to the pitch rise (example 6).",
                "Draw the plumb line (heel cut). From the inside corner, mark the seat cut across the rafter so the seat length equals your plate width.",
                "Cut the birdsmouth carefully: do not overcut past the inside corner. Finish the corner with a handsaw if needed.",
                "Dry fit on a scrap plate before cutting the full pack.",
            ],
        )

    except Exception as e:
        st.error(str(e))

# ============================================================
# FRAMING SQUARE
# ============================================================
def page_framing_square():
    st.header("Framing Square")
    st.caption("Quick reference math for common and hip/valley using the square (12 and 17). Includes angles and per-foot lengths.")

    c1, c2, c3 = st.columns(3)
    with c1:
        pitch = st.number_input("Pitch (rise per 12)", min_value=0.0, value=6.0, step=0.25, key="sq_pitch")
        st.write(f"Pitch angle: {pitch_angle_deg(pitch):.2f}°")
    with c2:
        plan_angle = st.number_input("Plan angle (deg) for hip/valley (default 45)", min_value=1.0, value=45.0, step=1.0, key="sq_plan")
        st.caption("45° is standard hips/valleys on square corners. Unequal pitch valleys will not be 45°.")
    with c3:
        st.write("Board sizes here are for instructions only (optional).")

    # Common per-foot length
    common_per_12 = math.sqrt(12.0**2 + pitch**2)

    # Hip/valley per-17 length (traditional framing square method)
    hip_per_17 = math.sqrt(17.0**2 + pitch**2)

    # “R4” style hip/valley side cut bevel angle (clean formula using pitch angle + plan angle)
    # R4 = arctan( tan(pitch_angle) / cos(plan_angle) )
    p_ang = math.atan(pitch / 12.0)
    plan_ang = math.radians(plan_angle)
    try:
        hip_side_bevel = math.degrees(math.atan(math.tan(p_ang) / math.cos(plan_ang)))
    except ZeroDivisionError:
        hip_side_bevel = float("nan")

    roof_output_grid(
        "Square numbers",
        [
            ("Common length per 12 run", common_per_12),
            ("Hip/Valley length per 17 run", hip_per_17),
        ],
        cols=3,
    )

    angle_output_grid(
        "Useful angles",
        [
            ("Common plumb cut angle", pitch_angle_deg(pitch)),
            ("Hip/Valley side cut bevel (plan angle applied)", hip_side_bevel),
            ("Plan angle", plan_angle),
        ],
        cols=3,
    )

    directions_box(
        "Using the framing square (common rafters)",
        [
            "Place the framing square on the rafter stock with the tongue at 12 and the body at the pitch rise (example: 6).",
            "Draw along the tongue for the plumb cut line.",
            "To step off lengths, use the ‘common length per 12 run’ value as your per-foot multiplier.",
            "Example: if your run is 10 ft, rafter length (to plate) ≈ 10 × (common length per 12 run).",
        ],
    )

    directions_box(
        "Using the framing square (hip/valley quick method)",
        [
            "Traditional square method treats hip/valley run as 17 instead of 12 (for 45° plan).",
            "Use the ‘hip/valley length per 17 run’ as your per-foot multiplier for a standard 45° hip/valley.",
            "If the roof is not square or pitches differ, hips/valleys need custom geometry (use the Valley section).",
            "The ‘side cut bevel’ here is a clean reference angle when you’re thinking in plan-angle terms.",
        ],
    )

# ============================================================
# STAIRS
# ============================================================
def page_stairs():
    st.header("Stairs")
    st.caption("Straight run or one landing. Uses finished-to-finished rise. Adds finish tread thickness adjustment.")

    stair_type = st.radio(
        "Stair type",
        ["No landing (straight)", "One landing (2 runs)"],
        horizontal=True,
        key="st_type",
    )

    a, b, c = st.columns(3)

    with a:
        rough_ft = st.number_input("Rough floor-to-floor feet", min_value=0.0, value=9.0, step=0.25, key="st_rough_ft")
        rough_in = st.number_input("Rough floor-to-floor extra inches", min_value=0.0, value=0.0, step=0.25, key="st_rough_in")
        rough_total = ft_in_to_inches(rough_ft, rough_in)

    with b:
        top_finish = st.number_input("Top finish thickness (in) add", min_value=0.0, value=1.0, step=0.05, key="st_top")
        bottom_finish = st.number_input("Bottom finish thickness (in) subtract", min_value=0.0, value=0.0, step=0.05, key="st_bottom")
        finish_tread = st.number_input("Finish tread thickness (in)", min_value=0.0, value=1.0, step=0.05, key="st_tread_thk")
        total_rise = rough_total + top_finish - bottom_finish
        st.write(f"Finished-to-finished rise: **{fmt_in(total_rise)}**")

    with c:
        target_riser = st.number_input("Target riser (in)", min_value=1.0, value=7.125, step=0.05, key="st_riser")
        target_tread = st.number_input("Target tread (in)", min_value=6.0, value=10.25, step=0.05, key="st_tread")

    landing_rise = None
    if stair_type == "One landing (2 runs)":
        st.divider()
        st.subheader("Landing inputs")
        st.caption("Landing height is finished rise from bottom finished floor to top of landing surface.")

        l1, l2 = st.columns(2)
        with l1:
            land_ft = st.number_input("Landing height feet", min_value=0.0, value=4.0, step=0.25, key="land_ft")
            land_in = st.number_input("Landing height extra inches", min_value=0.0, value=0.0, step=0.25, key="land_in")
            landing_rise = ft_in_to_inches(land_ft, land_in)

        with l2:
            st.write(f"Landing rise: **{fmt_in(landing_rise)}**")
            if landing_rise <= 0 or landing_rise >= total_rise:
                st.warning("Landing rise must be > 0 and < total rise.")

    try:
        if stair_type == "No landing (straight)":
            out = stair_run_math(total_rise, target_riser, target_tread)

            r1, r2, r3 = st.columns(3)
            with r1:
                st.write(f"**Risers:** {out['risers']}")
                st.write(f"**Actual finished riser:** {out['actual_riser']:.3f} in")
            with r2:
                st.write(f"**Treads:** {out['treads']}")
                st.write(f"**Total run:** {fmt_in(out['run'])}")
            with r3:
                st.write(f"**Stringer length:** {fmt_in(out['stringer_len'])}")
                st.write(f"**Angle:** {out['angle_deg']:.2f}°")

            st.divider()
            st.subheader("Finish tread adjustment")
            stringer_riser_cut = out["actual_riser"] - finish_tread
            x1, x2 = st.columns(2)
            with x1:
                st.write(f"Finish tread thickness: **{finish_tread:.3f} in**")
            with x2:
                st.write(f"Stringer riser cut (mark this): **{stringer_riser_cut:.3f} in**")
                st.caption("Assumes finish tread affects bottom step. If your crew does it differently, we can add a toggle.")

        else:
            if landing_rise is None or landing_rise <= 0 or landing_rise >= total_rise:
                st.stop()

            run1 = stair_run_math(landing_rise, target_riser, target_tread)
            run2 = stair_run_math(total_rise - landing_rise, target_riser, target_tread)

            st.divider()
            st.subheader("Run 1 (bottom to landing)")
            r1, r2, r3 = st.columns(3)
            with r1:
                st.write(f"Rise: {fmt_in(run1['rise'])}")
                st.write(f"Risers: {run1['risers']}")
                st.write(f"Actual riser: {run1['actual_riser']:.3f} in")
            with r2:
                st.write(f"Treads: {run1['treads']}")
                st.write(f"Run: {fmt_in(run1['run'])}")
            with r3:
                st.write(f"Stringer: {fmt_in(run1['stringer_len'])}")
                st.write(f"Angle: {run1['angle_deg']:.2f}°")

            st.subheader("Run 2 (landing to top)")
            s1, s2, s3 = st.columns(3)
            with s1:
                st.write(f"Rise: {fmt_in(run2['rise'])}")
                st.write(f"Risers: {run2['risers']}")
                st.write(f"Actual riser: {run2['actual_riser']:.3f} in")
            with s2:
                st.write(f"Treads: {run2['treads']}")
                st.write(f"Run: {fmt_in(run2['run'])}")
            with s3:
                st.write(f"Stringer: {fmt_in(run2['stringer_len'])}")
                st.write(f"Angle: {run2['angle_deg']:.2f}°")

            st.divider()
            st.subheader("Finish tread adjustment")
            st.write(f"Finish tread thickness: **{finish_tread:.3f} in**")
            st.write(f"Run 1 stringer riser cut: **{(run1['actual_riser'] - finish_tread):.3f} in**")
            st.write(f"Run 2 stringer riser cut: **{(run2['actual_riser'] - finish_tread):.3f} in**")

        directions_box(
            "Stairs measurement + marking",
            [
                "Measure rough floor-to-floor, then add top finish thickness and subtract bottom finish thickness to get finished rise.",
                "Pick a target riser, the app will snap riser count and show the actual riser height.",
                "Treads are risers minus 1 for a straight run.",
                "If you have a landing, input the landing rise (finished bottom floor to finished landing surface).",
                "Finish tread adjustment: many crews reduce the first stringer riser cut by tread thickness so finished risers match.",
                "Always verify local code (min/max riser, tread depth, nosing).",
            ],
        )

    except Exception as e:
        st.error(str(e))

# ============================================================
# ROOF HUB
# ============================================================
def page_roofs():
    st.header("Roofs")
    st.caption("Clean roof tabs. These cover the common roof types you’ll actually see most. Valley + birdsmouth live in their own pages so the roof area stays readable.")

    roof_tabs = st.tabs(
        [
            "Gable",
            "Hip",
            "Shed (Mono)",
            "Polygon (Pyramid)",
        ]
    )

    with roof_tabs[0]:
        roof_gable()
    with roof_tabs[1]:
        roof_hip()
    with roof_tabs[2]:
        roof_shed()
    with roof_tabs[3]:
        roof_polygon_pyramid()

    st.divider()
    st.subheader("Next upgrades (if you want)")
    st.write(
        "- Cross gable / cross hip (needs intersection/ridge offsets)\n"
        "- Gambrel / mansard as full production-grade layout tools (needs break definitions and details)\n"
        "- Out-of-square correction (measured diagonals)\n"
        "- Export cut sheet / print page\n"
    )

# ============================================================
# ABOUT
# ============================================================
def page_about():
    st.header("About / Phone use")
    st.write(
        "This is a Streamlit web app. Once deployed, open the link on your phone.\n\n"
        "**Add to Home Screen:**\n"
        "- iPhone Safari: Share → Add to Home Screen\n"
        "- Android Chrome: Menu → Add to Home screen\n\n"
        "If you want it to feel more like a real app (icon, splash screen, install prompt), we can add a PWA wrapper later."
    )

# ============================================================
# MAIN NAV
# ============================================================
st.title("Framing Math")
st.caption("Roofs, Valleys, Birdsmouth, Framing Square, and Stairs. Clean tabs with expandable how-to directions.")

main_tabs = st.tabs(["Roofs", "Valleys", "Birdsmouth", "Framing Square", "Stairs", "About"])

with main_tabs[0]:
    page_roofs()
with main_tabs[1]:
    page_valleys()
with main_tabs[2]:
    page_birdsmouth()
with main_tabs[3]:
    page_framing_square()
with main_tabs[4]:
    page_stairs()
with main_tabs[5]:
    page_about()
