<<<<<<< HEAD
import math
import streamlit as st

# Must be the first Streamlit command
st.set_page_config(page_title="Framing Math", layout="wide")


# -------------------------
# Helpers
# -------------------------
def ft_in_to_inches(ft: float, inch: float) -> float:
    return ft * 12.0 + inch


def inches_to_ft_in(x: float) -> tuple[int, float]:
    ft = int(x // 12)
    inch = x - ft * 12
    return ft, inch


def fmt_in(x: float, decimals: int = 2) -> str:
    ft, inch = inches_to_ft_in(x)
    return f"{x:.{decimals}f} in ({ft} ft {inch:.{decimals}f} in)"


def pitch_angle_deg(pitch_rise_per_12: float) -> float:
    return math.degrees(math.atan(pitch_rise_per_12 / 12.0))


def rise_from_run(run_in: float, pitch_rise_per_12: float) -> float:
    return run_in * (pitch_rise_per_12 / 12.0)


def rafter_len(run_in: float, rise_in: float) -> float:
    return math.sqrt(run_in * run_in + rise_in * rise_in)


def hip_or_valley_len_45(common_run_in: float, rise_in: float) -> float:
    diag_run = common_run_in * math.sqrt(2.0)
    return math.sqrt(diag_run * diag_run + rise_in * rise_in)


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


# -------------------------
# App
# -------------------------
st.title("Framing Math")
st.caption("Roof and stairs. Inputs are simple: pitch + dimensions + overhang (0 if none).")

tab_rect, tab_poly, tab_stairs = st.tabs(
    ["Rectangle Roof (gable/hip)", "N Sided Roof (regular polygon)", "Stairs"]
)

# =========================================================
# TAB 1: Rectangle roof
# =========================================================
with tab_rect:
    st.subheader("Rectangle Roof")
    st.caption("Assumes centered ridge, equal pitch, 90° corners, and 45° hips/valleys in plan.")

    top1, top2, top3 = st.columns(3)

    with top1:
        pitch = st.number_input(
            "Roof pitch (rise inches per 12)",
            min_value=0.0,
            value=6.0,
            step=0.25,
            key="rect_pitch",
        )
        st.write(f"Pitch angle: {pitch_angle_deg(pitch):.2f}°")

    with top2:
        st.write("Building width")
        w_ft = st.number_input("Width feet", min_value=0.0, value=24.0, step=0.5, key="rect_w_ft")
        w_in = st.number_input("Width extra inches", min_value=0.0, value=0.0, step=0.5, key="rect_w_in")

    with top3:
        st.write("Building length")
        l_ft = st.number_input("Length feet", min_value=0.0, value=40.0, step=0.5, key="rect_l_ft")
        l_in = st.number_input("Length extra inches", min_value=0.0, value=0.0, step=0.5, key="rect_l_in")

    width_in = ft_in_to_inches(w_ft, w_in)
    length_in = ft_in_to_inches(l_ft, l_in)

    st.divider()
    ov1, ov2 = st.columns(2)
    with ov1:
        eave_overhang = st.number_input(
            "Eave overhang (horizontal inches)",
            min_value=0.0,
            value=16.0,
            step=0.5,
            key="rect_eave_oh",
        )
    with ov2:
        st.number_input(
            "Gable overhang (horizontal inches)",
            min_value=0.0,
            value=0.0,
            step=0.5,
            key="rect_gable_oh",
        )
        st.caption("Gable overhang doesn’t change hip math.")

    if width_in <= 0 or length_in <= 0:
        st.stop()

    common_run = width_in / 2.0
    rise = rise_from_run(common_run, pitch)
    common_len = rafter_len(common_run, rise)

    common_run_oh = common_run + eave_overhang
    rise_oh = rise_from_run(common_run_oh, pitch)
    common_len_oh = rafter_len(common_run_oh, rise_oh)

    st.subheader("Commons and ridge height")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.write(f"Common run (half width): {fmt_in(common_run)}")
        st.write(f"Ridge height (rise): {fmt_in(rise)}")
    with c2:
        st.write(f"Common length to plate: {fmt_in(common_len)}")
    with c3:
        st.write(f"Common length with eave overhang: {fmt_in(common_len_oh)}")

    st.divider()

    st.subheader("Hip roof ridge length")
    long_side = max(length_in, width_in)
    short_side = min(length_in, width_in)
    ridge_len = max(0.0, long_side - short_side)

    h1, h2 = st.columns(2)
    with h1:
        st.write(f"Long side: {fmt_in(long_side)}")
        st.write(f"Short side: {fmt_in(short_side)}")
    with h2:
        if ridge_len == 0:
            st.write("Ridge length: 0 (square plan → pyramid hip under these assumptions)")
        else:
            st.write(f"Ridge length: {fmt_in(ridge_len)}")

    st.divider()

    st.subheader("Hips and valleys (45° plan)")
    hip_len = hip_or_valley_len_45(common_run, rise)
    hip_len_oh = hip_or_valley_len_45(
        common_run + eave_overhang,
        rise_from_run(common_run + eave_overhang, pitch),
    )

    v1, v2 = st.columns(2)
    with v1:
        st.write(f"Hip length to plate: {fmt_in(hip_len)}")
        st.write(f"Hip length with overhang: {fmt_in(hip_len_oh)}")
    with v2:
        st.write("Valley (generic 45°) matches hip length if pitch is equal.")
        st.write(f"Valley length to plate: {fmt_in(hip_len)}")
        st.write(f"Valley length with overhang: {fmt_in(hip_len_oh)}")

    st.divider()

    st.subheader("Jack tables (16 OC and 24 OC)")

    def jack_table(spacing_in: float, count: int = 12):
        rows = []
        for i in range(1, count + 1):
            run_plate = max(0.0, common_run - i * spacing_in)
            rise_plate = rise_from_run(run_plate, pitch)
            len_plate = rafter_len(run_plate, rise_plate)

            run_oh2 = run_plate + eave_overhang
            rise_oh2 = rise_from_run(run_oh2, pitch)
            len_oh2 = rafter_len(run_oh2, rise_oh2)

            rows.append({"Jack #": i, "Len to plate": fmt_in(len_plate), "Len w overhang": fmt_in(len_oh2)})
        return rows

    t1, t2 = st.columns(2)
    with t1:
        st.write("16 OC (first 12)")
        st.table(jack_table(16.0, 12))
    with t2:
        st.write("24 OC (first 12)")
        st.table(jack_table(24.0, 12))

# =========================================================
# TAB 2: N sided regular polygon roof (pyramid)
# =========================================================
with tab_poly:
    st.subheader("N Sided Roof (regular polygon)")
    st.caption("For 6, 8, 12 sided rooms etc. Assumes regular polygon and a pyramid roof to a point.")

    left, mid, right = st.columns(3)

    with left:
        n = st.number_input("Number of sides (N)", min_value=3, value=12, step=1, key="poly_n")
        pitch_n = st.number_input("Roof pitch (rise per 12)", min_value=0.0, value=6.0, step=0.25, key="poly_pitch")
        st.write(f"Pitch angle: {pitch_angle_deg(pitch_n):.2f}°")

    with mid:
        dim_type = st.selectbox("Plan dimension type", ["Across flats", "Across corners"], key="poly_dim_type")
        dim_ft = st.number_input("Dimension feet", min_value=0.0, value=12.0, step=0.5, key="poly_dim_ft")
        dim_in = st.number_input("Dimension extra inches", min_value=0.0, value=0.0, step=0.5, key="poly_dim_in")
        dim_total = ft_in_to_inches(dim_ft, dim_in)

    with right:
        overhang_n = st.number_input("Overhang (horizontal inches, 0 if none)", min_value=0.0, value=16.0, step=0.5, key="poly_oh")
        show_layout = st.checkbox("Show layout numbers", value=True, key="poly_show_layout")

    if dim_total <= 0:
        st.stop()

    ang = math.pi / n
    cos_ang = math.cos(ang)
    sin_ang = math.sin(ang)

    if dim_type == "Across flats":
        a = dim_total / 2.0
        R = a / cos_ang
    else:
        R = dim_total / 2.0
        a = R * cos_ang

    side_len = 2.0 * R * sin_ang
    perimeter = side_len * n

    rise_center = rise_from_run(a, pitch_n)
    common_len = rafter_len(a, rise_center)
    corner_len = rafter_len(R, rise_center)

    a2 = a + overhang_n
    R2 = a2 / cos_ang
    rise2 = rise_from_run(a2, pitch_n)
    common_len_oh = rafter_len(a2, rise2)
    corner_len_oh = rafter_len(R2, rise2)

    st.divider()
    st.subheader("Roof results")

    r1, r2, r3 = st.columns(3)
    with r1:
        st.write(f"Rise to apex: {fmt_in(rise_center)}")
        st.write(f"Run to wall midpoint (apothem): {fmt_in(a)}")
        st.write(f"Run to corner (radius): {fmt_in(R)}")
    with r2:
        st.write(f"Common rafter (to plate): {fmt_in(common_len)}")
        st.write(f"Corner rafter (to corner): {fmt_in(corner_len)}")
    with r3:
        st.write(f"Common rafter (with overhang): {fmt_in(common_len_oh)}")
        st.write(f"Corner rafter (with overhang): {fmt_in(corner_len_oh)}")

    if show_layout:
        st.divider()
        st.subheader("Layout numbers")
        g1, g2, g3 = st.columns(3)
        with g1:
            st.write(f"Each side length: {fmt_in(side_len)}")
            st.write(f"Perimeter: {fmt_in(perimeter)}")
        with g2:
            if dim_type == "Across flats":
                st.write(f"Across flats (input): {fmt_in(dim_total)}")
                st.write(f"Across corners (calc): {fmt_in(2.0 * R)}")
            else:
                st.write(f"Across corners (input): {fmt_in(dim_total)}")
                st.write(f"Across flats (calc): {fmt_in(2.0 * a)}")
        with g3:
            st.write(f"Interior angle: {((n - 2) * 180.0 / n):.2f}°")
            st.write(f"Center angle per side: {(360.0 / n):.2f}°")

# =========================================================
# TAB 3: Stairs (with optional landing)
# =========================================================
with tab_stairs:
    st.subheader("Stairs")
    st.caption("Straight run or one landing. Uses finished-to-finished rise.")

    stair_type = st.radio(
        "Stair type",
        ["No landing (straight run)", "One landing (2 runs)"],
        horizontal=True,
        key="st_type",
    )

    s1, s2, s3 = st.columns(3)

    with s1:
        rough_ft = st.number_input("Rough floor to floor feet", min_value=0.0, value=9.0, step=0.25, key="st_rough_ft")
        rough_in = st.number_input("Rough floor to floor extra inches", min_value=0.0, value=0.0, step=0.25, key="st_rough_in")
        rough_total = ft_in_to_inches(rough_ft, rough_in)

    with s2:
        top_finish = st.number_input("Top finish thickness (in) add", min_value=0.0, value=1.0, step=0.05, key="st_top")
        bottom_finish = st.number_input("Bottom finish thickness (in) subtract", min_value=0.0, value=0.0, step=0.05, key="st_bottom")
        finish_tread = st.number_input("Finish tread thickness (in)", min_value=0.0, value=1.0, step=0.05, key="st_tread_thk")

        total_rise = rough_total + top_finish - bottom_finish
        st.write(f"Finished to finished rise: {fmt_in(total_rise)}")

    with s3:
        target_riser = st.number_input("Target riser (in)", min_value=1.0, value=7.125, step=0.05, key="st_riser")
        target_tread = st.number_input("Target tread (in)", min_value=6.0, value=10.25, step=0.05, key="st_tread")

    landing_rise = None
    if stair_type == "One landing (2 runs)":
        st.divider()
        st.subheader("Landing")
        st.caption("Landing height is finished rise from bottom finished floor to top of landing surface.")

        land1, land2 = st.columns(2)
        with land1:
            land_ft = st.number_input("Landing height feet", min_value=0.0, value=4.0, step=0.25, key="land_ft")
            land_in = st.number_input("Landing height extra inches", min_value=0.0, value=0.0, step=0.25, key="land_in")
            landing_rise = ft_in_to_inches(land_ft, land_in)

        with land2:
            st.write(f"Landing rise: {fmt_in(landing_rise)}")
            if landing_rise <= 0 or landing_rise >= total_rise:
                st.warning("Landing rise must be greater than 0 and less than total rise.")

    try:
        if stair_type == "No landing (straight run)":
            out = stair_run_math(total_rise, target_riser, target_tread)

            col1, col2, col3 = st.columns(3)
            with col1:
                st.write(f"Risers: {out['risers']}")
                st.write(f"Actual finished riser: {out['actual_riser']:.3f} in")
            with col2:
                st.write(f"Treads: {out['treads']}")
                st.write(f"Total run: {fmt_in(out['run'])}")
            with col3:
                st.write(f"Stringer length: {fmt_in(out['stringer_len'])}")
                st.write(f"Angle: {out['angle_deg']:.2f}°")

            st.divider()
            st.subheader("Finish tread adjustment")
            stringer_riser_cut = out["actual_riser"] - finish_tread

            a1, a2 = st.columns(2)
            with a1:
                st.write(f"Finished riser (goal): {out['actual_riser']:.3f} in")
                st.write(f"Finish tread thickness: {finish_tread:.3f} in")
            with a2:
                st.write(f"Stringer riser cut (mark this): {stringer_riser_cut:.3f} in")
                st.caption("Assumes finish tread thickness applies at the bottom step.")

        else:
            if landing_rise is None or landing_rise <= 0 or landing_rise >= total_rise:
                st.stop()

            run1_rise = landing_rise
            run2_rise = total_rise - landing_rise

            run1 = stair_run_math(run1_rise, target_riser, target_tread)
            run2 = stair_run_math(run2_rise, target_riser, target_tread)

            st.divider()
            st.subheader("Run 1 (bottom to landing)")
            c1, c2, c3 = st.columns(3)
            with c1:
                st.write(f"Rise: {fmt_in(run1['rise'])}")
                st.write(f"Risers: {run1['risers']}")
                st.write(f"Actual riser: {run1['actual_riser']:.3f} in")
            with c2:
                st.write(f"Treads: {run1['treads']}")
                st.write(f"Total run: {fmt_in(run1['run'])}")
            with c3:
                st.write(f"Stringer length: {fmt_in(run1['stringer_len'])}")
                st.write(f"Angle: {run1['angle_deg']:.2f}°")

            st.subheader("Run 2 (landing to top)")
            d1, d2, d3 = st.columns(3)
            with d1:
                st.write(f"Rise: {fmt_in(run2['rise'])}")
                st.write(f"Risers: {run2['risers']}")
                st.write(f"Actual riser: {run2['actual_riser']:.3f} in")
            with d2:
                st.write(f"Treads: {run2['treads']}")
                st.write(f"Total run: {fmt_in(run2['run'])}")
            with d3:
                st.write(f"Stringer length: {fmt_in(run2['stringer_len'])}")
                st.write(f"Angle: {run2['angle_deg']:.2f}°")

            st.divider()
            st.subheader("Finish tread adjustment")
            st.write(f"Finish tread thickness: {finish_tread:.3f} in")
            st.write(f"Run 1 stringer riser cut: {(run1['actual_riser'] - finish_tread):.3f} in")
            st.write(f"Run 2 stringer riser cut: {(run2['actual_riser'] - finish_tread):.3f} in")
            st.caption("Assumes each run has a finish tread at its bottom step.")

    except Exception as e:
        st.error(str(e))
=======
import math
import streamlit as st

# Must be the first Streamlit command
st.set_page_config(page_title="Framing Math", layout="wide")


# -------------------------
# Helpers
# -------------------------
def ft_in_to_inches(ft: float, inch: float) -> float:
    return ft * 12.0 + inch


def inches_to_ft_in(x: float) -> tuple[int, float]:
    ft = int(x // 12)
    inch = x - ft * 12
    return ft, inch


def fmt_in(x: float, decimals: int = 2) -> str:
    ft, inch = inches_to_ft_in(x)
    return f"{x:.{decimals}f} in ({ft} ft {inch:.{decimals}f} in)"


def pitch_angle_deg(pitch_rise_per_12: float) -> float:
    return math.degrees(math.atan(pitch_rise_per_12 / 12.0))


def rise_from_run(run_in: float, pitch_rise_per_12: float) -> float:
    return run_in * (pitch_rise_per_12 / 12.0)


def rafter_len(run_in: float, rise_in: float) -> float:
    return math.sqrt(run_in * run_in + rise_in * rise_in)


def hip_or_valley_len_45(common_run_in: float, rise_in: float) -> float:
    diag_run = common_run_in * math.sqrt(2.0)
    return math.sqrt(diag_run * diag_run + rise_in * rise_in)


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


# -------------------------
# App
# -------------------------
st.title("Framing Math")
st.caption("Roof and stairs. Inputs are simple: pitch + dimensions + overhang (0 if none).")

tab_rect, tab_poly, tab_stairs = st.tabs(
    ["Rectangle Roof (gable/hip)", "N Sided Roof (regular polygon)", "Stairs"]
)

# =========================================================
# TAB 1: Rectangle roof
# =========================================================
with tab_rect:
    st.subheader("Rectangle Roof")
    st.caption("Assumes centered ridge, equal pitch, 90° corners, and 45° hips/valleys in plan.")

    top1, top2, top3 = st.columns(3)

    with top1:
        pitch = st.number_input(
            "Roof pitch (rise inches per 12)",
            min_value=0.0,
            value=6.0,
            step=0.25,
            key="rect_pitch",
        )
        st.write(f"Pitch angle: {pitch_angle_deg(pitch):.2f}°")

    with top2:
        st.write("Building width")
        w_ft = st.number_input("Width feet", min_value=0.0, value=24.0, step=0.5, key="rect_w_ft")
        w_in = st.number_input("Width extra inches", min_value=0.0, value=0.0, step=0.5, key="rect_w_in")

    with top3:
        st.write("Building length")
        l_ft = st.number_input("Length feet", min_value=0.0, value=40.0, step=0.5, key="rect_l_ft")
        l_in = st.number_input("Length extra inches", min_value=0.0, value=0.0, step=0.5, key="rect_l_in")

    width_in = ft_in_to_inches(w_ft, w_in)
    length_in = ft_in_to_inches(l_ft, l_in)

    st.divider()
    ov1, ov2 = st.columns(2)
    with ov1:
        eave_overhang = st.number_input(
            "Eave overhang (horizontal inches)",
            min_value=0.0,
            value=16.0,
            step=0.5,
            key="rect_eave_oh",
        )
    with ov2:
        st.number_input(
            "Gable overhang (horizontal inches)",
            min_value=0.0,
            value=0.0,
            step=0.5,
            key="rect_gable_oh",
        )
        st.caption("Gable overhang doesn’t change hip math.")

    if width_in <= 0 or length_in <= 0:
        st.stop()

    common_run = width_in / 2.0
    rise = rise_from_run(common_run, pitch)
    common_len = rafter_len(common_run, rise)

    common_run_oh = common_run + eave_overhang
    rise_oh = rise_from_run(common_run_oh, pitch)
    common_len_oh = rafter_len(common_run_oh, rise_oh)

    st.subheader("Commons and ridge height")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.write(f"Common run (half width): {fmt_in(common_run)}")
        st.write(f"Ridge height (rise): {fmt_in(rise)}")
    with c2:
        st.write(f"Common length to plate: {fmt_in(common_len)}")
    with c3:
        st.write(f"Common length with eave overhang: {fmt_in(common_len_oh)}")

    st.divider()

    st.subheader("Hip roof ridge length")
    long_side = max(length_in, width_in)
    short_side = min(length_in, width_in)
    ridge_len = max(0.0, long_side - short_side)

    h1, h2 = st.columns(2)
    with h1:
        st.write(f"Long side: {fmt_in(long_side)}")
        st.write(f"Short side: {fmt_in(short_side)}")
    with h2:
        if ridge_len == 0:
            st.write("Ridge length: 0 (square plan → pyramid hip under these assumptions)")
        else:
            st.write(f"Ridge length: {fmt_in(ridge_len)}")

    st.divider()

    st.subheader("Hips and valleys (45° plan)")
    hip_len = hip_or_valley_len_45(common_run, rise)
    hip_len_oh = hip_or_valley_len_45(
        common_run + eave_overhang,
        rise_from_run(common_run + eave_overhang, pitch),
    )

    v1, v2 = st.columns(2)
    with v1:
        st.write(f"Hip length to plate: {fmt_in(hip_len)}")
        st.write(f"Hip length with overhang: {fmt_in(hip_len_oh)}")
    with v2:
        st.write("Valley (generic 45°) matches hip length if pitch is equal.")
        st.write(f"Valley length to plate: {fmt_in(hip_len)}")
        st.write(f"Valley length with overhang: {fmt_in(hip_len_oh)}")

    st.divider()

    st.subheader("Jack tables (16 OC and 24 OC)")

    def jack_table(spacing_in: float, count: int = 12):
        rows = []
        for i in range(1, count + 1):
            run_plate = max(0.0, common_run - i * spacing_in)
            rise_plate = rise_from_run(run_plate, pitch)
            len_plate = rafter_len(run_plate, rise_plate)

            run_oh2 = run_plate + eave_overhang
            rise_oh2 = rise_from_run(run_oh2, pitch)
            len_oh2 = rafter_len(run_oh2, rise_oh2)

            rows.append({"Jack #": i, "Len to plate": fmt_in(len_plate), "Len w overhang": fmt_in(len_oh2)})
        return rows

    t1, t2 = st.columns(2)
    with t1:
        st.write("16 OC (first 12)")
        st.table(jack_table(16.0, 12))
    with t2:
        st.write("24 OC (first 12)")
        st.table(jack_table(24.0, 12))

# =========================================================
# TAB 2: N sided regular polygon roof (pyramid)
# =========================================================
with tab_poly:
    st.subheader("N Sided Roof (regular polygon)")
    st.caption("For 6, 8, 12 sided rooms etc. Assumes regular polygon and a pyramid roof to a point.")

    left, mid, right = st.columns(3)

    with left:
        n = st.number_input("Number of sides (N)", min_value=3, value=12, step=1, key="poly_n")
        pitch_n = st.number_input("Roof pitch (rise per 12)", min_value=0.0, value=6.0, step=0.25, key="poly_pitch")
        st.write(f"Pitch angle: {pitch_angle_deg(pitch_n):.2f}°")

    with mid:
        dim_type = st.selectbox("Plan dimension type", ["Across flats", "Across corners"], key="poly_dim_type")
        dim_ft = st.number_input("Dimension feet", min_value=0.0, value=12.0, step=0.5, key="poly_dim_ft")
        dim_in = st.number_input("Dimension extra inches", min_value=0.0, value=0.0, step=0.5, key="poly_dim_in")
        dim_total = ft_in_to_inches(dim_ft, dim_in)

    with right:
        overhang_n = st.number_input("Overhang (horizontal inches, 0 if none)", min_value=0.0, value=16.0, step=0.5, key="poly_oh")
        show_layout = st.checkbox("Show layout numbers", value=True, key="poly_show_layout")

    if dim_total <= 0:
        st.stop()

    ang = math.pi / n
    cos_ang = math.cos(ang)
    sin_ang = math.sin(ang)

    if dim_type == "Across flats":
        a = dim_total / 2.0
        R = a / cos_ang
    else:
        R = dim_total / 2.0
        a = R * cos_ang

    side_len = 2.0 * R * sin_ang
    perimeter = side_len * n

    rise_center = rise_from_run(a, pitch_n)
    common_len = rafter_len(a, rise_center)
    corner_len = rafter_len(R, rise_center)

    a2 = a + overhang_n
    R2 = a2 / cos_ang
    rise2 = rise_from_run(a2, pitch_n)
    common_len_oh = rafter_len(a2, rise2)
    corner_len_oh = rafter_len(R2, rise2)

    st.divider()
    st.subheader("Roof results")

    r1, r2, r3 = st.columns(3)
    with r1:
        st.write(f"Rise to apex: {fmt_in(rise_center)}")
        st.write(f"Run to wall midpoint (apothem): {fmt_in(a)}")
        st.write(f"Run to corner (radius): {fmt_in(R)}")
    with r2:
        st.write(f"Common rafter (to plate): {fmt_in(common_len)}")
        st.write(f"Corner rafter (to corner): {fmt_in(corner_len)}")
    with r3:
        st.write(f"Common rafter (with overhang): {fmt_in(common_len_oh)}")
        st.write(f"Corner rafter (with overhang): {fmt_in(corner_len_oh)}")

    if show_layout:
        st.divider()
        st.subheader("Layout numbers")
        g1, g2, g3 = st.columns(3)
        with g1:
            st.write(f"Each side length: {fmt_in(side_len)}")
            st.write(f"Perimeter: {fmt_in(perimeter)}")
        with g2:
            if dim_type == "Across flats":
                st.write(f"Across flats (input): {fmt_in(dim_total)}")
                st.write(f"Across corners (calc): {fmt_in(2.0 * R)}")
            else:
                st.write(f"Across corners (input): {fmt_in(dim_total)}")
                st.write(f"Across flats (calc): {fmt_in(2.0 * a)}")
        with g3:
            st.write(f"Interior angle: {((n - 2) * 180.0 / n):.2f}°")
            st.write(f"Center angle per side: {(360.0 / n):.2f}°")

# =========================================================
# TAB 3: Stairs (with optional landing)
# =========================================================
with tab_stairs:
    st.subheader("Stairs")
    st.caption("Straight run or one landing. Uses finished-to-finished rise.")

    stair_type = st.radio(
        "Stair type",
        ["No landing (straight run)", "One landing (2 runs)"],
        horizontal=True,
        key="st_type",
    )

    s1, s2, s3 = st.columns(3)

    with s1:
        rough_ft = st.number_input("Rough floor to floor feet", min_value=0.0, value=9.0, step=0.25, key="st_rough_ft")
        rough_in = st.number_input("Rough floor to floor extra inches", min_value=0.0, value=0.0, step=0.25, key="st_rough_in")
        rough_total = ft_in_to_inches(rough_ft, rough_in)

    with s2:
        top_finish = st.number_input("Top finish thickness (in) add", min_value=0.0, value=1.0, step=0.05, key="st_top")
        bottom_finish = st.number_input("Bottom finish thickness (in) subtract", min_value=0.0, value=0.0, step=0.05, key="st_bottom")
        finish_tread = st.number_input("Finish tread thickness (in)", min_value=0.0, value=1.0, step=0.05, key="st_tread_thk")

        total_rise = rough_total + top_finish - bottom_finish
        st.write(f"Finished to finished rise: {fmt_in(total_rise)}")

    with s3:
        target_riser = st.number_input("Target riser (in)", min_value=1.0, value=7.125, step=0.05, key="st_riser")
        target_tread = st.number_input("Target tread (in)", min_value=6.0, value=10.25, step=0.05, key="st_tread")

    landing_rise = None
    if stair_type == "One landing (2 runs)":
        st.divider()
        st.subheader("Landing")
        st.caption("Landing height is finished rise from bottom finished floor to top of landing surface.")

        land1, land2 = st.columns(2)
        with land1:
            land_ft = st.number_input("Landing height feet", min_value=0.0, value=4.0, step=0.25, key="land_ft")
            land_in = st.number_input("Landing height extra inches", min_value=0.0, value=0.0, step=0.25, key="land_in")
            landing_rise = ft_in_to_inches(land_ft, land_in)

        with land2:
            st.write(f"Landing rise: {fmt_in(landing_rise)}")
            if landing_rise <= 0 or landing_rise >= total_rise:
                st.warning("Landing rise must be greater than 0 and less than total rise.")

    try:
        if stair_type == "No landing (straight run)":
            out = stair_run_math(total_rise, target_riser, target_tread)

            col1, col2, col3 = st.columns(3)
            with col1:
                st.write(f"Risers: {out['risers']}")
                st.write(f"Actual finished riser: {out['actual_riser']:.3f} in")
            with col2:
                st.write(f"Treads: {out['treads']}")
                st.write(f"Total run: {fmt_in(out['run'])}")
            with col3:
                st.write(f"Stringer length: {fmt_in(out['stringer_len'])}")
                st.write(f"Angle: {out['angle_deg']:.2f}°")

            st.divider()
            st.subheader("Finish tread adjustment")
            stringer_riser_cut = out["actual_riser"] - finish_tread

            a1, a2 = st.columns(2)
            with a1:
                st.write(f"Finished riser (goal): {out['actual_riser']:.3f} in")
                st.write(f"Finish tread thickness: {finish_tread:.3f} in")
            with a2:
                st.write(f"Stringer riser cut (mark this): {stringer_riser_cut:.3f} in")
                st.caption("Assumes finish tread thickness applies at the bottom step.")

        else:
            if landing_rise is None or landing_rise <= 0 or landing_rise >= total_rise:
                st.stop()

            run1_rise = landing_rise
            run2_rise = total_rise - landing_rise

            run1 = stair_run_math(run1_rise, target_riser, target_tread)
            run2 = stair_run_math(run2_rise, target_riser, target_tread)

            st.divider()
            st.subheader("Run 1 (bottom to landing)")
            c1, c2, c3 = st.columns(3)
            with c1:
                st.write(f"Rise: {fmt_in(run1['rise'])}")
                st.write(f"Risers: {run1['risers']}")
                st.write(f"Actual riser: {run1['actual_riser']:.3f} in")
            with c2:
                st.write(f"Treads: {run1['treads']}")
                st.write(f"Total run: {fmt_in(run1['run'])}")
            with c3:
                st.write(f"Stringer length: {fmt_in(run1['stringer_len'])}")
                st.write(f"Angle: {run1['angle_deg']:.2f}°")

            st.subheader("Run 2 (landing to top)")
            d1, d2, d3 = st.columns(3)
            with d1:
                st.write(f"Rise: {fmt_in(run2['rise'])}")
                st.write(f"Risers: {run2['risers']}")
                st.write(f"Actual riser: {run2['actual_riser']:.3f} in")
            with d2:
                st.write(f"Treads: {run2['treads']}")
                st.write(f"Total run: {fmt_in(run2['run'])}")
            with d3:
                st.write(f"Stringer length: {fmt_in(run2['stringer_len'])}")
                st.write(f"Angle: {run2['angle_deg']:.2f}°")

            st.divider()
            st.subheader("Finish tread adjustment")
            st.write(f"Finish tread thickness: {finish_tread:.3f} in")
            st.write(f"Run 1 stringer riser cut: {(run1['actual_riser'] - finish_tread):.3f} in")
            st.write(f"Run 2 stringer riser cut: {(run2['actual_riser'] - finish_tread):.3f} in")
            st.caption("Assumes each run has a finish tread at its bottom step.")

    except Exception as e:
        st.error(str(e))

