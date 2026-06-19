"""
Power Triangle Calculator & Verification Page

Interactive calculators, data verification, and educational content
for understanding the relationships between kW, kVAr, kVA, and Power Factor.
"""

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# Add parent directory to path to import utils
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from utils.calculations import (
    calculate_kva_from_kw_kvar,
    calculate_pf_from_kw_kva,
    calculate_kvar_from_kw_kva,
    calculate_kw_from_kva_pf,
    calculate_kvar_from_kw_pf,
    calculate_power_angle,
    is_power_triangle_valid,
    verify_power_readings_df,
)

st.set_page_config(page_title="Power Triangle", page_icon="⚡", layout="wide")

# ── Session State Validation ──────────────────────────────────────────────────
if "data_loaded" not in st.session_state or not st.session_state.data_loaded:
    st.warning("⚠️ No data loaded. Calculator is available, but data verification requires loaded data.")
    st.info("👉 Return to the main page to load energy data for verification.")
    data_available = False
else:
    data_available = True
    df = st.session_state.df

# ── Page Header ───────────────────────────────────────────────────────────────
st.title("⚡ Power Triangle Calculator & Verification")
st.markdown(
    """
Verify electrical calculations and understand the relationship between:
- **kW (Real Power)** - Power doing actual work
- **kVAr (Reactive Power)** - Power oscillating in the system
- **kVA (Apparent Power)** - Total power supplied
- **PF (Power Factor)** - Ratio of real to apparent power (kW/kVA)
"""
)

st.markdown("---")

# ── Interactive Calculators ──────────────────────────────────────────────────
st.header("🧮 Interactive Calculators")
st.markdown("Use these calculators to verify relationships or explore what-if scenarios.")

calc_tabs = st.tabs(["Calculate kVA", "Calculate PF", "Calculate kVAr", "Calculate kW"])

# Tab 1: Calculate kVA from kW and kVAr
with calc_tabs[0]:
    st.subheader("Calculate kVA from kW and kVAr")
    st.markdown("**Given:** Real Power (kW) and Reactive Power (kVAr)")
    st.markdown("**Find:** Apparent Power (kVA) and Power Factor")

    col1, col2 = st.columns(2)
    with col1:
        kw_input = st.number_input(
            "Real Power (kW)",
            min_value=0.0,
            value=300.0,
            step=10.0,
            help="Active power doing actual work"
        )
    with col2:
        kvar_input = st.number_input(
            "Reactive Power (kVAr)",
            min_value=0.0,
            value=400.0,
            step=10.0,
            help="Reactive power oscillating in the system"
        )

    # Calculate
    kva_result = calculate_kva_from_kw_kvar(kw_input, kvar_input)
    pf_result = calculate_pf_from_kw_kva(kw_input, kva_result)
    angle_result = calculate_power_angle(pf_result)

    # Display results
    st.markdown("### Results")
    res_col1, res_col2, res_col3 = st.columns(3)
    with res_col1:
        st.metric("Apparent Power (kVA)", f"{kva_result:.2f}")
    with res_col2:
        st.metric("Power Factor", f"{pf_result:.3f}")
    with res_col3:
        st.metric("Phase Angle", f"{angle_result:.1f}°")

    if pf_result < 0.9:
        st.warning(f"⚠️ Power Factor ({pf_result:.3f}) is below optimal threshold (0.90)")

    # Show calculation details
    with st.expander("📐 Calculation Details"):
        st.code(
            f"""
kVA = √(kW² + kVAr²)
kVA = √({kw_input}² + {kvar_input}²)
kVA = √({kw_input**2:.2f} + {kvar_input**2:.2f})
kVA = √{kw_input**2 + kvar_input**2:.2f}
kVA = {kva_result:.2f}

PF = kW / kVA
PF = {kw_input} / {kva_result:.2f}
PF = {pf_result:.3f}

Phase Angle θ = arccos(PF)
θ = arccos({pf_result:.3f})
θ = {angle_result:.1f}°
            """,
            language="text"
        )

# Tab 2: Calculate PF from kW and kVA
with calc_tabs[1]:
    st.subheader("Calculate Power Factor from kW and kVA")
    st.markdown("**Given:** Real Power (kW) and Apparent Power (kVA)")
    st.markdown("**Find:** Power Factor, Reactive Power (kVAr), and Phase Angle")

    col1, col2 = st.columns(2)
    with col1:
        kw_input_pf = st.number_input(
            "Real Power (kW)",
            min_value=0.0,
            value=270.0,
            step=10.0,
            help="Active power doing actual work",
            key="pf_kw"
        )
    with col2:
        kva_input_pf = st.number_input(
            "Apparent Power (kVA)",
            min_value=0.0,
            value=300.0,
            step=10.0,
            help="Total power supplied by the system",
            key="pf_kva"
        )

    # Validate kW <= kVA
    if kw_input_pf > kva_input_pf:
        st.error("❌ Error: Real Power (kW) cannot exceed Apparent Power (kVA)")
        st.stop()

    # Calculate
    pf_calc = calculate_pf_from_kw_kva(kw_input_pf, kva_input_pf)
    kvar_calc = calculate_kvar_from_kw_kva(kw_input_pf, kva_input_pf)
    angle_calc = calculate_power_angle(pf_calc)

    # Display results
    st.markdown("### Results")
    res_col1, res_col2, res_col3 = st.columns(3)
    with res_col1:
        st.metric("Power Factor", f"{pf_calc:.3f}")
    with res_col2:
        st.metric("Reactive Power (kVAr)", f"{kvar_calc:.2f}")
    with res_col3:
        st.metric("Phase Angle", f"{angle_calc:.1f}°")

    # Power factor quality status
    if pf_calc >= 0.95:
        st.success(f"✅ Excellent power factor ({pf_calc:.3f})")
    elif pf_calc >= 0.90:
        st.info(f"ℹ️ Good power factor ({pf_calc:.3f}) - meets typical utility requirements")
    elif pf_calc >= 0.80:
        st.warning(f"⚠️ Fair power factor ({pf_calc:.3f}) - may incur penalties")
    else:
        st.error(f"❌ Poor power factor ({pf_calc:.3f}) - corrective action recommended")

    # Show calculation details
    with st.expander("📐 Calculation Details"):
        st.code(
            f"""
PF = kW / kVA
PF = {kw_input_pf} / {kva_input_pf}
PF = {pf_calc:.3f}

kVAr = √(kVA² - kW²)
kVAr = √({kva_input_pf}² - {kw_input_pf}²)
kVAr = √({kva_input_pf**2:.2f} - {kw_input_pf**2:.2f})
kVAr = √{kva_input_pf**2 - kw_input_pf**2:.2f}
kVAr = {kvar_calc:.2f}

Phase Angle θ = arccos(PF)
θ = arccos({pf_calc:.3f})
θ = {angle_calc:.1f}°
            """,
            language="text"
        )

# Tab 3: Calculate kVAr from kW and kVA
with calc_tabs[2]:
    st.subheader("Calculate Reactive Power (kVAr)")
    st.markdown("Choose a calculation method based on available data:")

    calc_method = st.radio(
        "Calculation Method",
        ["From kW and kVA", "From kW and Power Factor"],
        help="Select which parameters you have available"
    )

    if calc_method == "From kW and kVA":
        st.markdown("**Given:** Real Power (kW) and Apparent Power (kVA)")
        st.markdown("**Find:** Reactive Power (kVAr)")

        col1, col2 = st.columns(2)
        with col1:
            kw_kvar1 = st.number_input(
                "Real Power (kW)",
                min_value=0.0,
                value=270.0,
                step=10.0,
                key="kvar1_kw"
            )
        with col2:
            kva_kvar1 = st.number_input(
                "Apparent Power (kVA)",
                min_value=0.0,
                value=300.0,
                step=10.0,
                key="kvar1_kva"
            )

        # Validate kW <= kVA
        if kw_kvar1 > kva_kvar1:
            st.error("❌ Error: Real Power (kW) cannot exceed Apparent Power (kVA)")
            st.stop()

        # Calculate
        kvar_result1 = calculate_kvar_from_kw_kva(kw_kvar1, kva_kvar1)
        pf_result1 = calculate_pf_from_kw_kva(kw_kvar1, kva_kvar1)
        angle_result1 = calculate_power_angle(pf_result1)

        # Display results
        st.markdown("### Results")
        res_col1, res_col2, res_col3 = st.columns(3)
        with res_col1:
            st.metric("Reactive Power (kVAr)", f"{kvar_result1:.2f}")
        with res_col2:
            st.metric("Power Factor", f"{pf_result1:.3f}")
        with res_col3:
            st.metric("Phase Angle", f"{angle_result1:.1f}°")

        # Show calculation
        with st.expander("📐 Calculation Details"):
            st.code(
                f"""
kVAr = √(kVA² - kW²)
kVAr = √({kva_kvar1}² - {kw_kvar1}²)
kVAr = √({kva_kvar1**2:.2f} - {kw_kvar1**2:.2f})
kVAr = √{kva_kvar1**2 - kw_kvar1**2:.2f}
kVAr = {kvar_result1:.2f}

Also calculated:
PF = {kw_kvar1} / {kva_kvar1} = {pf_result1:.3f}
θ = arccos({pf_result1:.3f}) = {angle_result1:.1f}°
                """,
                language="text"
            )

    else:  # From kW and Power Factor
        st.markdown("**Given:** Real Power (kW) and Power Factor")
        st.markdown("**Find:** Reactive Power (kVAr)")

        col1, col2 = st.columns(2)
        with col1:
            kw_kvar2 = st.number_input(
                "Real Power (kW)",
                min_value=0.0,
                value=300.0,
                step=10.0,
                key="kvar2_kw"
            )
        with col2:
            pf_kvar2 = st.number_input(
                "Power Factor",
                min_value=0.0,
                max_value=1.0,
                value=0.90,
                step=0.01,
                format="%.3f",
                key="kvar2_pf"
            )

        if pf_kvar2 == 0:
            st.error("❌ Error: Power Factor cannot be zero")
            st.stop()

        # Calculate
        kvar_result2 = calculate_kvar_from_kw_pf(kw_kvar2, pf_kvar2)
        kva_result2 = calculate_kva_from_kw_kvar(kw_kvar2, kvar_result2)
        angle_result2 = calculate_power_angle(pf_kvar2)

        # Display results
        st.markdown("### Results")
        res_col1, res_col2, res_col3 = st.columns(3)
        with res_col1:
            st.metric("Reactive Power (kVAr)", f"{kvar_result2:.2f}")
        with res_col2:
            st.metric("Apparent Power (kVA)", f"{kva_result2:.2f}")
        with res_col3:
            st.metric("Phase Angle", f"{angle_result2:.1f}°")

        # Show calculation
        with st.expander("📐 Calculation Details"):
            st.code(
                f"""
θ = arccos(PF)
θ = arccos({pf_kvar2:.3f})
θ = {angle_result2:.1f}°

kVAr = kW × tan(θ)
kVAr = {kw_kvar2} × tan({angle_result2:.1f}°)
kVAr = {kvar_result2:.2f}

Also calculated:
kVA = √(kW² + kVAr²)
kVA = √({kw_kvar2}² + {kvar_result2:.2f}²)
kVA = {kva_result2:.2f}
                """,
                language="text"
            )

# Tab 4: Calculate kW from kVA and PF
with calc_tabs[3]:
    st.subheader("Calculate Real Power (kW) from kVA and Power Factor")
    st.markdown("**Given:** Apparent Power (kVA) and Power Factor")
    st.markdown("**Find:** Real Power (kW), Reactive Power (kVAr), and Phase Angle")

    col1, col2 = st.columns(2)
    with col1:
        kva_input_kw = st.number_input(
            "Apparent Power (kVA)",
            min_value=0.0,
            value=300.0,
            step=10.0,
            help="Total power supplied by the system",
            key="kw_kva"
        )
    with col2:
        pf_input_kw = st.number_input(
            "Power Factor",
            min_value=0.0,
            max_value=1.0,
            value=0.90,
            step=0.01,
            format="%.3f",
            help="Ratio of real to apparent power (0-1)",
            key="kw_pf"
        )

    # Calculate
    kw_calc = calculate_kw_from_kva_pf(kva_input_kw, pf_input_kw)
    kvar_calc_kw = calculate_kvar_from_kw_pf(kw_calc, pf_input_kw)
    angle_calc_kw = calculate_power_angle(pf_input_kw)

    # Display results
    st.markdown("### Results")
    res_col1, res_col2, res_col3 = st.columns(3)
    with res_col1:
        st.metric("Real Power (kW)", f"{kw_calc:.2f}")
    with res_col2:
        st.metric("Reactive Power (kVAr)", f"{kvar_calc_kw:.2f}")
    with res_col3:
        st.metric("Phase Angle", f"{angle_calc_kw:.1f}°")

    # Verification calculation
    kva_verify = calculate_kva_from_kw_kvar(kw_calc, kvar_calc_kw)
    st.info(f"✅ Verification: kVA = √(kW² + kVAr²) = √({kw_calc:.2f}² + {kvar_calc_kw:.2f}²) = {kva_verify:.2f} kVA")

    # Show calculation details
    with st.expander("📐 Calculation Details"):
        st.code(
            f"""
kW = kVA × PF
kW = {kva_input_kw} × {pf_input_kw:.3f}
kW = {kw_calc:.2f}

θ = arccos(PF)
θ = arccos({pf_input_kw:.3f})
θ = {angle_calc_kw:.1f}°

kVAr = kW × tan(θ)
kVAr = {kw_calc:.2f} × tan({angle_calc_kw:.1f}°)
kVAr = {kvar_calc_kw:.2f}

Verification:
kVA = √(kW² + kVAr²)
kVA = √({kw_calc:.2f}² + {kvar_calc_kw:.2f}²)
kVA = {kva_verify:.2f} (matches input: {kva_input_kw})
            """,
            language="text"
        )

st.markdown("---")

# ── Section 2: Verify Current Dataset ─────────────────────────────────────────
st.markdown("---")
st.subheader("📊 Verify Current Dataset")

if not data_available:
    st.info("📋 Load energy data from the main page to verify meter readings.")
else:
    st.markdown(
        """
    Verify that your meter readings satisfy the power triangle relationship.
    Deviations may indicate meter calibration issues or data quality problems.
    """
    )

    # Tolerance slider
    tolerance = st.slider(
        "Tolerance (%)",
        min_value=0.5,
        max_value=5.0,
        value=2.0,
        step=0.1,
        help="Acceptable deviation percentage (typical meter accuracy: 0.5-2%)",
    ) / 100

    # Verify button
    if st.button("🔍 Verify Data", type="primary", width='stretch'):
        with st.spinner(f"Analyzing {len(df)} readings..."):
            # Check for required columns
            required_cols = ["Total kW", "Total kVAr", "Total kVA", "Average PF"]
            missing = [col for col in required_cols if col not in df.columns]

            if missing:
                st.error(f"❌ Missing required columns: {', '.join(missing)}")
                st.info(
                    "Required columns: Total kW, Total kVAr, Total kVA, Average PF. "
                    "Check that your data includes power factor measurements."
                )
            else:
                # Run verification
                verified_df = verify_power_readings_df(df, tolerance=tolerance)

                # Cache results
                st.session_state.verification_results = verified_df

                # Calculate summary statistics
                total_readings = len(verified_df)
                valid_readings = verified_df["is_valid"].sum()
                invalid_readings = total_readings - valid_readings
                valid_pct = (valid_readings / total_readings * 100) if total_readings > 0 else 0

                avg_kva_dev = verified_df["kva_deviation_pct"].mean()
                avg_pf_dev = verified_df["pf_deviation_pct"].mean()

                # Display summary
                st.markdown("### 📈 Verification Summary")

                col1, col2, col3, col4 = st.columns(4)

                with col1:
                    st.metric("Total Readings", f"{total_readings:,}")

                with col2:
                    st.metric(
                        "Valid Readings",
                        f"{valid_readings:,}",
                        delta=f"{valid_pct:.1f}%",
                        delta_color="normal",
                    )

                with col3:
                    invalid_pct = 100 - valid_pct
                    st.metric(
                        "Invalid Readings",
                        f"{invalid_readings:,}",
                        delta=f"{invalid_pct:.1f}%",
                        delta_color="inverse",
                    )

                with col4:
                    st.metric("Avg Deviation", f"{avg_kva_dev:.2f}%")

                # Status message
                if invalid_pct > 5:
                    st.error(
                        f"🚨 {invalid_pct:.1f}% of readings failed verification. "
                        "Investigate meter calibration or data quality issues."
                    )
                elif invalid_pct > 1:
                    st.warning(
                        f"⚠️ {invalid_pct:.1f}% of readings have discrepancies. "
                        "Minor deviations detected - monitor for trends."
                    )
                else:
                    st.success(f"✅ {valid_pct:.1f}% of readings are valid. Data quality is excellent!")

    # Display cached results if available
    if "verification_results" in st.session_state:
        verified_df = st.session_state.verification_results

        st.markdown("---")
        st.markdown("### 📋 Detailed Results")

        # Filter toggle
        show_invalid_only = st.checkbox("Show only invalid readings", value=False)

        if show_invalid_only:
            display_df = verified_df[~verified_df["is_valid"]].copy()
        else:
            display_df = verified_df.copy()

        # Format for display
        if len(display_df) > 0:
            # Select columns to display
            display_cols = [
                "timestamp",
                "Total kW",
                "Total kVA",
                "calculated_kva",
                "kva_deviation_pct",
                "Average PF",
                "calculated_pf",
                "pf_deviation_pct",
                "is_valid",
            ]

            # Filter to existing columns
            display_cols = [col for col in display_cols if col in display_df.columns]

            st.dataframe(
                display_df[display_cols].style.format(
                    {
                        "Total kW": "{:.2f}",
                        "Total kVA": "{:.2f}",
                        "calculated_kva": "{:.2f}",
                        "kva_deviation_pct": "{:.2f}%",
                        "Average PF": "{:.3f}",
                        "calculated_pf": "{:.3f}",
                        "pf_deviation_pct": "{:.2f}%",
                    }
                ).applymap(
                    lambda x: "background-color: #ffcccc" if x == False else "",
                    subset=["is_valid"] if "is_valid" in display_df.columns else [],
                ),
                width='stretch',
                height=400,
            )

            st.markdown(f"Showing {len(display_df):,} of {len(verified_df):,} readings")

            # Download button
            csv = display_df.to_csv(index=False)
            st.download_button(
                label="📥 Download Verification Report (CSV)",
                data=csv,
                file_name=f"power_verification_{st.session_state.start_date}_{st.session_state.end_date}.csv",
                mime="text/csv",
                width='stretch',
            )
        else:
            st.info("No invalid readings found!" if show_invalid_only else "No data to display")

# ── Section 3: Power Triangle Visualization ───────────────────────────────────
st.markdown("---")
st.subheader("📐 Power Triangle Visualization")

st.markdown(
    """
Visual representation of the power triangle relationship.
The right triangle shows how real power (kW), reactive power (kVAr),
and apparent power (kVA) relate geometrically.
"""
)

# Use values from Tab 1 calculator or dataset average
if data_available and len(df) > 0:
    use_data = st.radio(
        "Visualization source:",
        ["Calculator values (Tab 1)", "Dataset average"],
        key="viz_source",
        horizontal=True,
    )

    if use_data == "Dataset average":
        viz_kw = df["Total kW"].mean()
        viz_kvar = df["Total kVAr"].mean()
        viz_kva = df["Total kVA"].mean()
        viz_pf = df["Average PF"].mean()
    else:
        # Use Tab 1 values
        viz_kw = kw_input
        viz_kvar = kvar_input
        viz_kva = kva_result if kva_result else 0
        viz_pf = pf_result if pf_result else 0
else:
    # Use Tab 1 values
    viz_kw = kw_input
    viz_kvar = kvar_input
    viz_kva = kva_result if kva_result else 0
    viz_pf = pf_result if pf_result else 0

# Calculate angle
viz_angle = calculate_power_angle(viz_pf) if viz_pf and viz_pf > 0 else 0

# Create power triangle visualization
fig_triangle = go.Figure()

# Add triangle shape (right triangle)
fig_triangle.add_trace(
    go.Scatter(
        x=[0, viz_kw, viz_kw, 0],
        y=[0, 0, viz_kvar, 0],
        fill="toself",
        fillcolor="rgba(59, 130, 246, 0.15)",
        line={"color": "rgba(59, 130, 246, 0)", "width": 0},
        showlegend=False,
        hoverinfo="skip",
    )
)

# Add kW line (horizontal - blue)
fig_triangle.add_trace(
    go.Scatter(
        x=[0, viz_kw],
        y=[0, 0],
        mode="lines+text",
        line={"color": "#3B82F6", "width": 6},
        text=["", f"kW = {viz_kw:.1f}"],
        textposition="bottom center",
        textfont={"size": 16, "color": "#3B82F6", "family": "Arial Black"},
        name="Real Power (kW)",
        showlegend=True,
    )
)

# Add kVAr line (vertical - red)
fig_triangle.add_trace(
    go.Scatter(
        x=[viz_kw, viz_kw],
        y=[0, viz_kvar],
        mode="lines+text",
        line={"color": "#EF4444", "width": 6},
        text=["", f"kVAr = {viz_kvar:.1f}"],
        textposition="middle right",
        textfont={"size": 16, "color": "#EF4444", "family": "Arial Black"},
        name="Reactive Power (kVAr)",
        showlegend=True,
    )
)

# Add kVA line (hypotenuse - green)
fig_triangle.add_trace(
    go.Scatter(
        x=[0, viz_kw],
        y=[0, viz_kvar],
        mode="lines+text",
        line={"color": "#10B981", "width": 6},
        text=["", f"kVA = {viz_kva:.1f}"],
        textposition="top center",
        textfont={"size": 16, "color": "#10B981", "family": "Arial Black"},
        name="Apparent Power (kVA)",
        showlegend=True,
    )
)

# Add angle arc annotation
if viz_angle > 0:
    # Create arc for angle
    arc_radius = min(viz_kw, viz_kvar) * 0.2
    arc_angles = np.linspace(0, math.radians(viz_angle), 30)
    arc_x = arc_radius * np.cos(arc_angles)
    arc_y = arc_radius * np.sin(arc_angles)

    fig_triangle.add_trace(
        go.Scatter(
            x=arc_x,
            y=arc_y,
            mode="lines",
            line={"color": "#F59E0B", "width": 3, "dash": "dot"},
            showlegend=False,
            hoverinfo="skip",
        )
    )

    # Add angle label
    label_angle = math.radians(viz_angle / 2)
    label_x = arc_radius * 1.5 * math.cos(label_angle)
    label_y = arc_radius * 1.5 * math.sin(label_angle)

    fig_triangle.add_annotation(
        x=label_x,
        y=label_y,
        text=f"θ = {viz_angle:.1f}°",
        showarrow=False,
        font={"size": 14, "color": "#F59E0B", "family": "Arial Black"},
    )

# Update layout - use larger margins and height for better visibility
max_val = max(viz_kw, viz_kvar, viz_kva)
margin = max_val * 0.2 if max_val > 0 else 10

# Ensure minimum range for very small values
range_max = max(max_val + margin, 50)

fig_triangle.update_layout(
    xaxis={
        "title": "Real Power (kW)",
        "range": [-margin * 0.5, range_max],
        "showgrid": True,
        "gridcolor": "lightgray",
    },
    yaxis={
        "title": "Reactive Power (kVAr)",
        "range": [-margin * 0.5, range_max],
        "showgrid": True,
        "gridcolor": "lightgray",
        "scaleanchor": "x",
        "scaleratio": 1,
    },
    height=600,
    hovermode="closest",
    legend={
        "orientation": "h",
        "yanchor": "bottom",
        "y": -0.2,
        "xanchor": "center",
        "x": 0.5,
    },
)

st.plotly_chart(fig_triangle, width='stretch')

# Display values
col1, col2, col3, col4 = st.columns(4)
col1.metric("kW", f"{viz_kw:.2f}")
col2.metric("kVAr", f"{viz_kvar:.2f}")
col3.metric("kVA", f"{viz_kva:.2f}")
col4.metric("PF", f"{viz_pf:.3f}")

# ── Section 3B: Time-Based Power Triangle ─────────────────────────────────────
if data_available and len(df) > 0:
    st.markdown("---")
    st.subheader("⏱️ Power Triangle Over Time")

    st.markdown(
        """
    Explore how the power triangle changes over time. Use the slider to navigate through your dataset
    and see real-time variations in power factor, reactive power, and load conditions.
    """
    )

    # Prepare data
    df_sorted = df.sort_values("timestamp").reset_index(drop=True)

    # Create a more user-friendly time selector
    # Add formatted timestamp column for display
    df_sorted["timestamp_str"] = df_sorted["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")

    # Initialize target index in session state if not present
    if "target_time_index" not in st.session_state:
        st.session_state.target_time_index = len(df_sorted) - 1

    # Controls row
    col_nav, col_zoom = st.columns([2, 1])

    with col_nav:
        # Navigation mode selector
        nav_mode = st.radio(
            "Navigation mode:",
            ["Slider (fast)", "Pick specific time"],
            horizontal=True,
            key="nav_mode",
        )

    with col_zoom:
        # Zoom mode toggle
        auto_zoom = st.toggle(
            "Auto-zoom to current triangle",
            value=True,
            help="ON: Zoom to current values (makes small triangles appear large). OFF: Fixed scale showing relative sizes.",
        )

    if nav_mode == "Slider (fast)":
        # Time slider - shows position in dataset
        col_slider, col_display = st.columns([3, 1])

        with col_slider:
            slider_index = st.slider(
                "Drag to navigate through dataset:",
                min_value=0,
                max_value=len(df_sorted) - 1,
                value=st.session_state.target_time_index,
                key="time_slider",
                help=f"Explore {len(df_sorted)} readings from {df_sorted['timestamp'].min()} to {df_sorted['timestamp'].max()}"
            )
            # Update target to match slider
            st.session_state.target_time_index = slider_index

        with col_display:
            st.metric("Reading", f"{slider_index + 1} / {len(df_sorted)}")
    else:
        # Dropdown selector for specific times
        selected_timestamp = st.selectbox(
            "Select specific timestamp:",
            options=df_sorted["timestamp"],
            format_func=lambda x: x.strftime("%Y-%m-%d %H:%M:%S"),
            index=st.session_state.target_time_index,
            key="time_select",
        )
        # Find index of selected timestamp
        slider_index = df_sorted[df_sorted["timestamp"] == selected_timestamp].index[0]
        st.session_state.target_time_index = slider_index

    # Calculate dataset averages (used for comparisons)
    avg_kw = df_sorted["Total kW"].mean()
    avg_kvar = df_sorted["Total kVAr"].mean()
    avg_kva = df_sorted["Total kVA"].mean()
    avg_pf = df_sorted["Average PF"].mean()

    # Get selected row
    selected_row = df_sorted.iloc[slider_index]

    # Extract values
    time_kw = selected_row["Total kW"]
    time_kvar = selected_row["Total kVAr"]
    time_kva = selected_row["Total kVA"]
    time_pf = selected_row["Average PF"]
    timestamp = selected_row["timestamp"]

    # Calculate angle
    time_angle = calculate_power_angle(time_pf) if time_pf and time_pf > 0 else 0

    # Display current timestamp prominently
    st.markdown(f"### 📅 {timestamp.strftime('%Y-%m-%d %H:%M:%S')}")

    # Show basic stats for context
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        pf_delta = time_pf - avg_pf
        col1.metric("Power Factor", f"{time_pf:.3f}", delta=f"{pf_delta:+.3f}")

    with col2:
        kw_pct = (time_kw / avg_kw - 1) * 100 if avg_kw > 0 else 0
        col2.metric("Load", f"{time_kw:.1f} kW", delta=f"{kw_pct:+.1f}%")

    with col3:
        # Show time of day
        hour = timestamp.hour
        if 0 <= hour < 6:
            period = "Night"
        elif 6 <= hour < 12:
            period = "Morning"
        elif 12 <= hour < 18:
            period = "Afternoon"
        else:
            period = "Evening"
        col3.metric("Time Period", period)

    with col4:
        # Show zoom mode indicator
        zoom_status = "🔍 Zoomed" if auto_zoom else "📏 Fixed Scale"
        col4.metric("View Mode", zoom_status)

    # Create time-based power triangle visualization
    fig_time = go.Figure()

    # Add triangle shape (right triangle)
    fig_time.add_trace(
        go.Scatter(
            x=[0, time_kw, time_kw, 0],
            y=[0, 0, time_kvar, 0],
            fill="toself",
            fillcolor="rgba(59, 130, 246, 0.15)",
            line={"color": "rgba(59, 130, 246, 0)", "width": 0},
            showlegend=False,
            hoverinfo="skip",
        )
    )

    # Add kW line (horizontal - blue)
    fig_time.add_trace(
        go.Scatter(
            x=[0, time_kw],
            y=[0, 0],
            mode="lines+text",
            line={"color": "#3B82F6", "width": 6},
            text=["", f"kW = {time_kw:.1f}"],
            textposition="bottom center",
            textfont={"size": 16, "color": "#3B82F6", "family": "Arial Black"},
            name="Real Power (kW)",
            showlegend=True,
        )
    )

    # Add kVAr line (vertical - red)
    fig_time.add_trace(
        go.Scatter(
            x=[time_kw, time_kw],
            y=[0, time_kvar],
            mode="lines+text",
            line={"color": "#EF4444", "width": 6},
            text=["", f"kVAr = {time_kvar:.1f}"],
            textposition="middle right",
            textfont={"size": 16, "color": "#EF4444", "family": "Arial Black"},
            name="Reactive Power (kVAr)",
            showlegend=True,
        )
    )

    # Add kVA line (hypotenuse - green)
    fig_time.add_trace(
        go.Scatter(
            x=[0, time_kw],
            y=[0, time_kvar],
            mode="lines+text",
            line={"color": "#10B981", "width": 6},
            text=["", f"kVA = {time_kva:.1f}"],
            textposition="top center",
            textfont={"size": 16, "color": "#10B981", "family": "Arial Black"},
            name="Apparent Power (kVA)",
            showlegend=True,
        )
    )

    # Add angle arc annotation
    if time_angle > 0:
        # Create arc for angle
        arc_radius = min(time_kw, time_kvar) * 0.2 if time_kw > 0 and time_kvar > 0 else 10
        arc_angles = np.linspace(0, math.radians(time_angle), 30)
        arc_x = arc_radius * np.cos(arc_angles)
        arc_y = arc_radius * np.sin(arc_angles)

        fig_time.add_trace(
            go.Scatter(
                x=arc_x,
                y=arc_y,
                mode="lines",
                line={"color": "#F59E0B", "width": 3, "dash": "dot"},
                showlegend=False,
                hoverinfo="skip",
            )
        )

        # Add angle label
        label_angle = math.radians(time_angle / 2)
        label_x = arc_radius * 1.5 * math.cos(label_angle)
        label_y = arc_radius * 1.5 * math.sin(label_angle)

        fig_time.add_annotation(
            x=label_x,
            y=label_y,
            text=f"θ = {time_angle:.1f}°",
            showarrow=False,
            font={"size": 14, "color": "#F59E0B", "family": "Arial Black"},
        )

    # Add dataset average reference lines (dotted)
    fig_time.add_trace(
        go.Scatter(
            x=[0, avg_kw],
            y=[0, avg_kvar],
            mode="lines",
            line={"color": "#9CA3AF", "width": 2, "dash": "dash"},
            name="Dataset Average",
            showlegend=True,
            opacity=0.5,
        )
    )

    # Update layout - scaling based on zoom mode
    if auto_zoom:
        # AUTO-ZOOM: Scale to current triangle (makes small values appear large)
        current_max = max(time_kw, time_kvar, time_kva)
        margin = current_max * 0.3 if current_max > 0 else 10
        range_max = max(current_max + margin, 20)

        # Ensure average reference is visible if it's larger
        avg_max = max(avg_kw, avg_kvar, avg_kva)
        if avg_max > range_max:
            range_max = avg_max + margin * 0.5
    else:
        # FIXED SCALE: Use dataset range (shows relative sizes)
        max_kw = df_sorted["Total kW"].max()
        max_kvar = df_sorted["Total kVAr"].max()
        max_kva = df_sorted["Total kVA"].max()
        max_val = max(max_kw, max_kvar, max_kva)
        margin = max_val * 0.1
        range_max = max_val + margin

    fig_time.update_layout(
        xaxis={
            "title": "Real Power (kW)",
            "range": [-margin * 0.3, range_max],
            "showgrid": True,
            "gridcolor": "lightgray",
        },
        yaxis={
            "title": "Reactive Power (kVAr)",
            "range": [-margin * 0.3, range_max],
            "showgrid": True,
            "gridcolor": "lightgray",
            "scaleanchor": "x",
            "scaleratio": 1,
        },
        height=600,
        hovermode="closest",
        legend={
            "orientation": "h",
            "yanchor": "bottom",
            "y": -0.2,
            "xanchor": "center",
            "x": 0.5,
        },
    )

    st.plotly_chart(fig_time, width='stretch')

    # Show scale context
    if not auto_zoom:
        max_kw_dataset = df_sorted["Total kW"].max()
        min_kw_dataset = df_sorted["Total kW"].min()
        st.info(
            f"📏 **Fixed scale mode**: Chart shows entire dataset range "
            f"(kW: {min_kw_dataset:.1f} - {max_kw_dataset:.1f}, kVA: {df_sorted['Total kVA'].min():.1f} - {df_sorted['Total kVA'].max():.1f}). "
            f"Toggle auto-zoom to focus on current triangle."
        )

    # Display values with comparison to average
    st.markdown("### 📊 Current vs Average")
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        kw_delta = time_kw - avg_kw
        col1.metric("Real Power (kW)", f"{time_kw:.2f}", delta=f"{kw_delta:+.2f}")

    with col2:
        kvar_delta = time_kvar - avg_kvar
        col2.metric("Reactive Power (kVAr)", f"{time_kvar:.2f}", delta=f"{kvar_delta:+.2f}")

    with col3:
        kva_delta = time_kva - avg_kva
        col3.metric("Apparent Power (kVA)", f"{time_kva:.2f}", delta=f"{kva_delta:+.2f}")

    with col4:
        # Power factor delta (inverse color - higher is better)
        pf_delta_display = time_pf - avg_pf
        col4.metric(
            "Power Factor",
            f"{time_pf:.3f}",
            delta=f"{pf_delta_display:+.3f}",
            delta_color="normal" if pf_delta_display >= 0 else "inverse",
        )

    # Add quick navigation buttons
    st.markdown("### ⚡ Quick Navigation")
    nav_col1, nav_col2, nav_col3, nav_col4 = st.columns(4)

    with nav_col1:
        if st.button("⏮️ First", width='stretch'):
            st.session_state.target_time_index = 0
            st.rerun()

    with nav_col2:
        # Find lowest PF
        min_pf_idx = df_sorted["Average PF"].idxmin()
        if st.button("📉 Lowest PF", width='stretch'):
            st.session_state.target_time_index = min_pf_idx
            st.rerun()

    with nav_col3:
        # Find highest load
        max_kw_idx = df_sorted["Total kW"].idxmax()
        if st.button("📈 Peak Load", width='stretch'):
            st.session_state.target_time_index = max_kw_idx
            st.rerun()

    with nav_col4:
        if st.button("⏭️ Latest", width='stretch'):
            st.session_state.target_time_index = len(df_sorted) - 1
            st.rerun()

# ── Section 4: Educational Content ────────────────────────────────────────────
st.markdown("---")

with st.expander("ℹ️ Understanding the Power Triangle", expanded=False):
    st.markdown(
        """
    ## What is the Power Triangle?

    The **power triangle** is a visual representation of the relationship between three types of electrical power
    in AC (alternating current) systems:

    - **Real Power (kW)** - Power that performs actual work (runs motors, lights, computers)
    - **Reactive Power (kVAr)** - Power that oscillates between source and load, required for magnetic fields
    - **Apparent Power (kVA)** - Total power supplied by the utility (combination of real and reactive)

    ### The Mathematical Relationship

    These three quantities form a right triangle, following the Pythagorean theorem:

    ```
    kVA² = kW² + kVAr²
    ```

    This means:
    - **kVA** is the hypotenuse (longest side)
    - **kW** is the adjacent side (horizontal)
    - **kVAr** is the opposite side (vertical)
    - **Power Angle (θ)** is the angle between kW and kVA

    ### Power Factor

    **Power Factor (PF)** is the ratio of real power to apparent power:

    ```
    PF = kW / kVA = cos(θ)
    ```

    - **PF = 1.0** (100%) - Perfect efficiency, no reactive power (kVAr = 0)
    - **PF = 0.9** (90%) - Good industrial standard
    - **PF < 0.9** - May incur utility penalties in many tariffs

    ### Why Power Factor Matters

    **Financial Impact:**
    - Many utilities charge penalties for low power factor (<0.9)
    - Industrial LEU tariff includes capacity charges based on kVA, not kW
    - Improving PF from 0.7 to 0.95 can save 10-20% on electricity bills

    **Operational Impact:**
    - Low PF means higher current for the same real power
    - Higher current causes more heating in cables and transformers
    - Equipment must be oversized to handle apparent power (kVA) rather than real power (kW)
    - Reduced system capacity and efficiency

    ### Real-World Analogy: The Beer Mug

    Imagine ordering a beer:
    - **kW (Real Power)** = Actual beer (what you want)
    - **kVAr (Reactive Power)** = Foam on top (necessary but not useful)
    - **kVA (Apparent Power)** = Total mug contents (what you pay for)
    - **Power Factor** = Beer / (Beer + Foam)

    A perfect pour (PF = 1.0) gives you all beer, no foam.
    A poor pour (PF = 0.6) means 40% of your mug is foam!

    ### Common Causes of Low Power Factor

    **Inductive Loads (Lagging PF):**
    - Electric motors (especially when lightly loaded)
    - Transformers
    - Fluorescent lighting with magnetic ballasts
    - Welding equipment
    - Induction furnaces

    **How to Improve Power Factor:**
    - Install power factor correction capacitors
    - Replace oversized motors with properly sized ones
    - Use variable frequency drives (VFDs) on motors
    - Avoid running motors at no-load or light-load
    - Replace old magnetic ballasts with electronic ones

    ### Understanding Deviations in Verification

    When verifying meter readings, small deviations are normal:

    **Acceptable Deviations (< 2%):**
    - Meter accuracy class (typically 0.5% to 2% for industrial meters)
    - Rounding differences in calculations
    - Time synchronization between measurements
    - Floating-point precision in calculations

    **Investigate if Deviation > 2%:**
    - Meter calibration issues
    - Faulty current transformers (CTs) or voltage transformers (VTs)
    - Data transmission errors
    - Meter settings or configuration problems

    ### Lagging vs Leading Power Factor

    **Lagging Power Factor (Most Common):**
    - Caused by inductive loads (motors, transformers)
    - Current lags behind voltage
    - Positive kVAr
    - Most industrial facilities have lagging PF

    **Leading Power Factor (Less Common):**
    - Caused by capacitive loads (over-corrected systems, long cables)
    - Current leads voltage
    - Can be represented as negative kVAr
    - Usually indicates too much power factor correction

    ### Example Calculations

    **Example 1: Typical Industrial Load**
    ```
    Given: kW = 270, kVAr = 130

    Calculate kVA:
      kVA = √(270² + 130²)
      kVA = √(72,900 + 16,900)
      kVA = √89,800
      kVA ≈ 299.7

    Calculate PF:
      PF = 270 / 299.7
      PF ≈ 0.901 (90.1%)

    Calculate Power Angle:
      θ = arccos(0.901)
      θ ≈ 25.6°
    ```

    **Example 2: Verifying Meter Readings**
    ```
    Meter Readings:
      - kW = 245
      - kVAr = 115
      - kVA = 270 (from meter)
      - PF = 0.91 (from meter)

    Calculated Values:
      - kVA = √(245² + 115²) = 270.6
      - PF = 245 / 270 = 0.907

    Deviations:
      - kVA: |270.6 - 270| / 270 × 100 = 0.22% ✅ Valid
      - PF: |0.907 - 0.91| / 0.91 × 100 = 0.33% ✅ Valid

    Conclusion: Readings are consistent within tolerance.
    ```

    ### Key Takeaways

    1. ✅ **Power triangle relationship**: kVA² = kW² + kVAr²
    2. ✅ **Power factor**: PF = kW / kVA (aim for ≥0.9)
    3. ✅ **Low PF costs money**: Higher kVA charges, equipment oversizing
    4. ✅ **Verification tolerance**: ±2% is typical for industrial meters
    5. ✅ **Improve PF**: Capacitors, VFDs, proper motor sizing

    ---

    **📚 Further Reading:**
    - Industrial tariffs often include kVA-based charges
    - Check your utility contract for power factor penalty clauses
    - Power factor correction can provide 1-3 year payback period
    """
    )

st.markdown("---")
st.success("✅ Power Triangle Calculator & Verification - Complete")
