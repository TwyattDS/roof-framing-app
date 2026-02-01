import math
import streamlit as st

# MUST be first Streamlit command
st.set_page_config(page_title="Framing Math", layout="wide")

# ------------------------------------------------------------
# Helpers (units + formatting)
# ------------------------------------------------------------
def ft_in_to_inches(ft: float, inch: float) -> float:
    return ft * 12.0 + inch

def inches_to_ft_in(x: float) -> tuple[int, float]:
    ft = int(x // 12)
    inch = x - ft * 12
    return ft, inch

def fmt_in(x: float, decimals: int = 2) -> str:
    ft, inch = inches_to_ft_in(x)
    return f"{x:.{decimals}f} in  ({ft} ft {inch:.{decimals}f} in)"

def pitch_angle_deg(pitch_rise_per_12: float) -> float:
    return math.degrees(math.atan(pitch_rise_per_12 / 12.0))

def rise_from_run(run_in: float, pitch_rise_per_12: float) -> float:
    return run_in * (pitch_rise_per_12 / 12.0)

def rafter_len(run_in: float, rise_in: float) -> float:
    return math.sqrt(run_in * run_in + rise_in * rise_in)

def hip_or_valley_len_45(common_run_in: float, rise_in: float) -> float:
    # 45° in plan assumption
    diag_run = common_run_in * math.sqrt(2.0)
    return math.sqrt(diag_run * diag_run + rise_in * rise_in)

def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))

# ------------------------------------------------------------
# Jack table builder (kept clean + inside expanders)
# ------------------------------------------------------------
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

# ------------------------------------------------------------
# Stairs math
# ------------------------------------------------------------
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

# ------------------------------------------------------------
# Shared roof inputs
# ------------------------------------------------------------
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
        eave_oh = st.number_input("Overhang (horizontal inches) 0 if none", min_value=0.0, value=16.0, step=0.5, key=f"{key_prefix}_oh")
    with o2:
        ridge_board_thk = st.number_input("Ridge board thickness (in) optional", min_value=0.0, value=0.0, step=0.125, key=f"{key_prefix}_ridge_thk")
        st.caption("If you want to later adjust common run for ridge board, we can do that. Leaving it 0 is fine.")

    if width_in <= 0 or length_in <= 0:
        st.warning("Width and length must be > 0.")
        st.stop()

    return pitch, width_in, length_in, eave_oh, ridge_board_thk

def roof_output_block(title: str, items: list[tuple[str, float]]):
    st.subheader(title)
    cols = st.columns(3)
    for i, (label, val) in enumerate(items):
        with cols[i % 3]:
            st.write(f"**{label}**")
            st.write(fmt_in(val))

# ------------------------------------------------------------
# Roof pages
# ------------------------------------------------------------
def roof_gable():
    st.caption("Gable roof: centered ridge, equal pitch both sides. Inputs: pitch, width, length, overhang.")
    pitch, width_in, length_in, oh, _ = input_rectangle_plan("gable")

    run = width_in / 2.0
    rise = rise_from_run(run, pitch)
    common_len_plate = rafter_len(run, rise)

    run_oh = run + oh
    rise_oh = rise_from_run(run_oh, pitch)
    common_len_oh = rafter_len(run_oh, rise_oh)

    roof_output_block(
        "Core results",
        [
            ("Common run (half width)", run),
            ("Ridge height (above plate)", rise),
            ("Common length to plate", common_len_plate),
            ("Common length w/ overhang", common_len_oh),
        ],
    )

    with st.expander("Jack tables (optional)", expanded=False):
        spacing = st.selectbox("Spacing", [16.0, 19.2, 24.0], index=0, key="gable_jack_spacing")
        count = st.slider("How many rows", 6, 30, 12, 1, key="gable_jack_count")
        st.dataframe(build_jack_table(run, pitch, oh, spacing, count), use_container_width=True)

    st.info("Ridge length for a gable is typically the building length (minus gable overhang if you’re trimming it back).")

def roof_hip():
    st.caption("Hip roof: rectangle plan, equal pitch, 45° hips in plan. Inputs: pitch, width, length, overhang.")
    pitch, width_in, length_in, oh, _ = input_rectangle_plan("hip")

    common_run = width_in / 2.0
    rise = rise_from_run(common_run, pitch)
    common_len_plate = rafter_len(common_run, rise)
    common_len_oh = rafter_len(common_run + oh, rise_from_run(common_run + oh, pitch))

    # hip/valley at 45° assumption
    hip_len_plate = hip_or_valley_len_45(common_run, rise)
    hip_len_oh = hip_or_valley_len_45(common_run + oh, rise_from_run(common_run + oh, pitch))

    long_side = max(length_in, width_in)
    short_side = min(length_in, width_in)
    ridge_len = max(0.0, long_side - short_side)

    roof_output_block(
        "Core results",
        [
            ("Common run (half width)", common_run),
            ("Ridge height (above plate)", rise),
            ("Common length to plate", common_len_plate),
            ("Common length w/ overhang", common_len_oh),
            ("Hip length to plate (45°)", hip_len_plate),
            ("Hip length w/ overhang (45°)", hip_len_oh),
            ("Ridge length (rectangle hip)", ridge_len),
        ],
    )

    with st.expander("Jack tables (optional)", expanded=False):
        spacing = st.selectbox("Spacing", [16.0, 19.2, 24.0], index=0, key="hip_jack_spacing")
        count = st.slider("How many rows", 6, 30, 12, 1, key="hip_jack_count")
        st.dataframe(build_jack_table(common_run, pitch, oh, spacing, count), use_container_width=True)

def roof_shed():
    st.caption("Shed roof (mono pitch): one plane across full width. Inputs: pitch, width, overhang.")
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

    run = width_in  # full run across
    rise = rise_from_run(run, pitch)
    rafter_plate = rafter_len(run, rise)

    run_oh = run + oh
    rise_oh = rise_from_run(run_oh, pitch)
    rafter_oh = rafter_len(run_oh, rise_oh)

    roof_output_block(
        "Core results",
        [
            ("Run (full width)", run),
            ("Rise (high wall above low wall)", rise),
            ("Rafter length to plate", rafter_plate),
            ("Rafter length w/ overhang", rafter_oh),
        ],
    )

def roof_butterfly():
    st.caption("Butterfly roof: two shed planes sloping inward to a center valley. Inputs: pitch, width, overhang.")
    c1, c2, c3 = st.columns(3)
    with c1:
        pitch = st.number_input("Roof pitch (rise in per 12)", min_value=0.0, value=3.0, step=0.25, key="but_pitch")
        st.write(f"Pitch angle: {pitch_angle_deg(pitch):.2f}°")
    with c2:
        w_ft = st.number_input("Total building width", min_value=0.0, value=30.0, step=0.5, key="but_w_ft")
        w_in = st.number_input("Width extra inches", min_value=0.0, value=0.0, step=0.5, key="but_w_in")
    with c3:
        oh = st.number_input("Overhang (horizontal inches) 0 if none", min_value=0.0, value=12.0, step=0.5, key="but_oh")

    width_in = ft_in_to_inches(w_ft, w_in)
    if width_in <= 0:
        st.stop()

    half_run = width_in / 2.0
    drop_to_valley = rise_from_run(half_run, pitch)  # how far valley drops below outer edges
    rafter_plate = rafter_len(half_run, drop_to_valley)

    half_run_oh = half_run + oh
    drop_oh = rise_from_run(half_run_oh, pitch)
    rafter_oh = rafter_len(half_run_oh, drop_oh)

    roof_output_block(
        "Core results (each side)",
        [
            ("Run (half width)", half_run),
            ("Drop to valley (from outer edge)", drop_to_valley),
            ("Rafter length to plate", rafter_plate),
            ("Rafter length w/ overhang", rafter_oh),
        ],
    )
    st.info("This gives the geometry per side. Real butterfly detailing usually needs valley beam size + drain pitch decisions.")

def roof_saltbox():
    st.caption("Saltbox: asymmetrical gable. Inputs: pitch, width, ridge offset (or ratio), overhang.")
    c1, c2, c3 = st.columns(3)

    with c1:
        pitch = st.number_input("Roof pitch (rise in per 12)", min_value=0.0, value=6.0, step=0.25, key="salt_pitch")
        st.write(f"Pitch angle: {pitch_angle_deg(pitch):.2f}°")

    with c2:
        w_ft = st.number_input("Total building width", min_value=0.0, value=24.0, step=0.5, key="salt_w_ft")
        w_in = st.number_input("Width extra inches", min_value=0.0, value=0.0, step=0.5, key="salt_w_in")

    with c3:
        oh = st.number_input("Overhang (horizontal inches) 0 if none", min_value=0.0, value=16.0, step=0.5, key="salt_oh")

    width_in = ft_in_to_inches(w_ft, w_in)
    if width_in <= 0:
        st.stop()

    st.divider()
    mode = st.radio("How is the ridge positioned?", ["Centered (normal)", "Offset by inches", "Offset by percent"], horizontal=True, key="salt_mode")

    if mode == "Centered (normal)":
        run_short = width_in / 2.0
        run_long = width_in / 2.0
    elif mode == "Offset by inches":
        offset_in = st.number_input("Ridge offset from center (inches)", value=24.0, step=1.0, key="salt_offset_in")
        offset_in = clamp(offset_in, -width_in / 2.0 + 1.0, width_in / 2.0 - 1.0)
        run_short = width_in / 2.0 - offset_in
        run_long = width_in / 2.0 + offset_in
    else:
        pct = st.slider("Ridge position (% from left wall)", 10, 90, 40, 1, key="salt_pct")
        run_left = width_in * (pct / 100.0)
        run_right = width_in - run_left
        run_short = min(run_left, run_right)
        run_long = max(run_left, run_right)

    rise_short = rise_from_run(run_short, pitch)
    rise_long = rise_from_run(run_long, pitch)

    len_short = rafter_len(run_short, rise_short)
    len_long = rafter_len(run_long, rise_long)

    len_short_oh = rafter_len(run_short + oh, rise_from_run(run_short + oh, pitch))
    len_long_oh = rafter_len(run_long + oh, rise_from_run(run_long + oh, pitch))

    roof_output_block(
        "Core results",
        [
            ("Short-side run", run_short),
            ("Long-side run", run_long),
            ("Ridge height (above plate)", rise_short if run_short >= 0 else 0.0),
            ("Short rafter to plate", len_short),
            ("Long rafter to plate", len_long),
            ("Short rafter w/ overhang", len_short_oh),
            ("Long rafter w/ overhang", len_long_oh),
        ],
    )
    st.info("Saltbox needs ridge offset input to be truly defined. Pitch + width alone can’t tell which side is longer.")

def roof_gambrel():
    st.caption("Gambrel (barn roof): two pitches per side. Needs a break point. Still clean + simple.")
    c1, c2, c3 = st.columns(3)
    with c1:
        pitch_low = st.number_input("Lower pitch (rise in per 12)", min_value=0.0, value=12.0, step=0.25, key="gam_p1")
        pitch_high = st.number_input("Upper pitch (rise in per 12)", min_value=0.0, value=5.0, step=0.25, key="gam_p2")
    with c2:
        w_ft = st.number_input("Total building width", min_value=0.0, value=30.0, step=0.5, key="gam_w_ft")
        w_in = st.number_input("Width extra inches", min_value=0.0, value=0.0, step=0.5, key="gam_w_in")
    with c3:
        oh = st.number_input("Overhang (horizontal inches) 0 if none", min_value=0.0, value=16.0, step=0.5, key="gam_oh")

    width_in = ft_in_to_inches(w_ft, w_in)
    if width_in <= 0:
        st.stop()

    st.divider()
    st.caption("Break point controls how much horizontal run is lower pitch vs upper pitch (per side).")
    break_run = st.number_input("Lower pitch run per side (inches)", min_value=1.0, value=60.0, step=1.0, key="gam_break")
    half = width_in / 2.0
    break_run = clamp(break_run, 1.0, half - 1.0)
    upper_run = half - break_run

    rise_low = rise_from_run(break_run, pitch_low)
    rise_high = rise_from_run(upper_run, pitch_high)
    total_rise = rise_low + rise_high

    len_low = rafter_len(break_run, rise_low)
    len_high = rafter_len(upper_run, rise_high)

    # crude overhang applied to lower segment
    len_low_oh = rafter_len(break_run + oh, rise_from_run(break_run + oh, pitch_low))

    roof_output_block(
        "Core results (one side)",
        [
            ("Half span (run)", half),
            ("Lower run (to break)", break_run),
            ("Upper run (break to ridge)", upper_run),
            ("Total ridge height (above plate)", total_rise),
            ("Lower rafter length", len_low),
            ("Upper rafter length", len_high),
            ("Lower rafter w/ overhang", len_low_oh),
        ],
    )
    st.info("Gambrel cannot be solved from pitch + width alone. The break point (or wall height/knee) must be provided.")

def roof_mansard():
    st.caption("Mansard: steep lower pitch + shallow upper pitch (all sides). Needs a break point.")
    c1, c2, c3 = st.columns(3)
    with c1:
        pitch_low = st.number_input("Lower pitch (rise in per 12)", min_value=0.0, value=18.0, step=0.25, key="man_p1")
        pitch_high = st.number_input("Upper pitch (rise in per 12)", min_value=0.0, value=3.0, step=0.25, key="man_p2")
    with c2:
        w_ft = st.number_input("Width (for one side calculation)", min_value=0.0, value=24.0, step=0.5, key="man_w_ft")
        w_in = st.number_input("Width extra inches", min_value=0.0, value=0.0, step=0.5, key="man_w_in")
    with c3:
        oh = st.number_input("Overhang (horizontal inches) 0 if none", min_value=0.0, value=12.0, step=0.5, key="man_oh")

    width_in = ft_in_to_inches(w_ft, w_in)
    if width_in <= 0:
        st.stop()

    st.divider()
    break_run = st.number_input("Lower pitch run per side (inches)", min_value=1.0, value=36.0, step=1.0, key="man_break")
    half = width_in / 2.0
    break_run = clamp(break_run, 1.0, half - 1.0)
    upper_run = half - break_run

    rise_low = rise_from_run(break_run, pitch_low)
    rise_high = rise_from_run(upper_run, pitch_high)
    total_rise = rise_low + rise_high

    len_low = rafter_len(break_run, rise_low)
    len_high = rafter_len(upper_run, rise_high)

    len_low_oh = rafter_len(break_run + oh, rise_from_run(break_run + oh, pitch_low))

    roof_output_block(
        "Core results (one side)",
        [
            ("Half span (run)", half),
            ("Lower run (to break)", break_run),
            ("Upper run (break to ridge)", upper_run),
            ("Total height (above plate)", total_rise),
            ("Lower rafter length", len_low),
            ("Upper rafter length", len_high),
            ("Lower rafter w/ overhang", len_low_oh),
        ],
    )
    st.info("Mansard needs a break definition. Pitch + width alone can’t define where the steep part stops.")

def roof_polygon_pyramid():
    st.caption("N-sided roof (regular polygon) to a point. Great for 6/8/12 sided rooms.")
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

    roof_output_block(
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
            st.write(f"Each wall side length: **{fmt_in(side_len)}**")
            st.write(f"Perimeter: **{fmt_in(perimeter)}**")
            st.write(f"Interior angle: **{((n - 2) * 180.0 / n):.2f}°**")
            st.write(f"Center angle per side: **{(360.0 / n):.2f}°**")

def roof_cone():
    st.caption("Cone / witches hat roof (approx): uses diameter and pitch to estimate slant length.")
    c1, c2, c3 = st.columns(3)
    with c1:
        pitch = st.number_input("Roof pitch (rise in per 12)", min_value=0.0, value=8.0, step=0.25, key="cone_pitch")
        st.write(f"Pitch angle: {pitch_angle_deg(pitch):.2f}°")
    with c2:
        d_ft = st.number_input("Diameter feet", min_value=0.0, value=12.0, step=0.5, key="cone_d_ft")
        d_in = st.number_input("Diameter extra inches", min_value=0.0, value=0.0, step=0.5, key="cone_d_in")
        diam = ft_in_to_inches(d_ft, d_in)
    with c3:
        oh = st.number_input("Overhang (horizontal inches) 0 if none", min_value=0.0, value=12.0, step=0.5, key="cone_oh")

    if diam <= 0:
        st.stop()

    radius = diam / 2.0
    rise = rise_from_run(radius, pitch)
    slant = rafter_len(radius, rise)

    radius_oh = radius + oh
    rise_oh = rise_from_run(radius_oh, pitch)
    slant_oh = rafter_len(radius_oh, rise_oh)

    roof_output_block(
        "Core results",
        [
            ("Radius", radius),
            ("Rise to apex (above plate)", rise),
            ("Slant length to plate", slant),
            ("Slant length w/ overhang", slant_oh),
        ],
    )
    st.info("Cone roof is an approximation. If you want exact segment layout (gores), we can add that next.")

# ------------------------------------------------------------
# Roof hub (tabbed + clean)
# ------------------------------------------------------------
def page_roofs():
    st.header("Roofs")
    st.caption("Choose a roof type tab. Most types use pitch + plan + overhang. Some types require one extra definition (break point / ridge offset).")

    roof_tabs = st.tabs(
        [
            "Gable",
            "Hip",
            "Shed (Mono)",
            "Butterfly",
            "Saltbox (Asym)",
            "Gambrel",
            "Mansard",
            "Polygon (Pyramid)",
            "Cone (Witches Hat)",
        ]
    )

    with roof_tabs[0]:
        roof_gable()
    with roof_tabs[1]:
        roof_hip()
    with roof_tabs[2]:
        roof_shed()
    with roof_tabs[3]:
        roof_butterfly()
    with roof_tabs[4]:
        roof_saltbox()
    with roof_tabs[5]:
        roof_gambrel()
    with roof_tabs[6]:
        roof_mansard()
    with roof_tabs[7]:
        roof_polygon_pyramid()
    with roof_tabs[8]:
        roof_cone()

    st.divider()
    st.subheader("Coming next (when you want)")
    st.write(
        "- Cross gable / cross hip (needs intersection/ridge offsets)\n"
        "- L roof valleys (needs valley run + ridge alignment inputs)\n"
        "- Unequal pitch valleys (needs both pitches + plan geometry)\n"
        "- Out-of-square corner correction (needs measured diagonals)\n"
        "- Dodecagon with top cap ring (flat top instead of point)\n"
        "- Export cut sheet PDF / print view (optional)"
    )

# ------------------------------------------------------------
# Stairs page (clean + landing)
# ------------------------------------------------------------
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

    except Exception as e:
        st.error(str(e))

# ------------------------------------------------------------
# About
# ------------------------------------------------------------
def page_about():
    st.header("About / How to use on your phone")
    st.write(
        "This is a Streamlit web app. Once deployed, you can open it on your phone in a browser.\n\n"
        "**Add to Home Screen:**\n"
        "- iPhone Safari: Share → Add to Home Screen\n"
        "- Android Chrome: Menu → Add to Home screen\n\n"
        "If you want this to feel like a real app (icon, splash screen, offline caching), we can do a PWA upgrade later."
    )

# ------------------------------------------------------------
# Main
# ------------------------------------------------------------
st.title("Framing Math")
st.caption("Roofs + stairs in clean tabs. Most roofs use pitch + plan + overhang. Some require one extra definition.")

main_tabs = st.tabs(["Roofs", "Stairs", "About"])
with main_tabs[0]:
    page_roofs()
with main_tabs[1]:
    page_stairs()
with main_tabs[2]:
    page_about()
