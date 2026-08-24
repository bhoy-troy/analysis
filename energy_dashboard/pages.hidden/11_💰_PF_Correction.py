"""
Power Factor Correction Calculator

Interactive tools for calculating capacitor sizing, cost savings,
and optimal power factor targets for industrial facilities.
"""

import math
import sys
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from utils.calculations import (
    calculate_annual_capacity_savings,
    calculate_capacitor_kvar_required,
    calculate_kva_reduction,
    calculate_monthly_capacity_savings,
    calculate_optimal_pf_target,
    calculate_pf_correction_savings_df,
)
from utils.tariffs import INDUSTRIAL_LEU_TARIFF

st.set_page_config(page_title="PF Correction", page_icon="💰", layout="wide")

# ── Session State Validation ──────────────────────────────────────────────────
if "data_loaded" not in st.session_state or not st.session_state.data_loaded:
    st.warning("⚠️ No data loaded. Calculator is available, but facility analysis requires loaded data.")
    st.info("👉 Return to the main page to load energy data for facility analysis.")
    data_available = False
else:
    data_available = True
    df = st.session_state.df

# ── Page Header ───────────────────────────────────────────────────────────────
st.title("💰 Power Factor Correction Calculator")
st.markdown("""
Improve your facility's power factor to reduce capacity charges and improve electrical system efficiency.
This calculator helps you:
- Size capacitor banks for PF improvement
- Calculate financial savings from reduced kVA demand
- Find the optimal target power factor for best ROI
""")

st.markdown("---")

# ── Section 1: Quick Calculator ──────────────────────────────────────────────
st.header("🧮 Quick Calculator")
st.markdown("Calculate capacitor requirements and savings for a single scenario.")

col1, col2 = st.columns(2)

with col1:
    kw_input = st.number_input(
        "Real Power (kW)",
        min_value=0.0,
        value=300.0,
        step=10.0,
        help="Current average real power consumption",
    )
    pf_current_input = st.number_input(
        "Current Power Factor",
        min_value=0.01,
        max_value=1.0,
        value=0.70,
        step=0.01,
        help="Current facility power factor (0 to 1)",
    )

with col2:
    pf_target_input = st.number_input(
        "Target Power Factor",
        min_value=0.01,
        max_value=1.0,
        value=0.95,
        step=0.01,
        help="Desired power factor (typically 0.90-0.95)",
    )

if st.button("Calculate", type="primary"):
    # Calculate all metrics
    kvar_req = calculate_capacitor_kvar_required(kw_input, pf_current_input, pf_target_input)
    kva_reduction = calculate_kva_reduction(kw_input, pf_current_input, pf_target_input)

    kva_before = kw_input / pf_current_input
    kva_after = kw_input / pf_target_input

    monthly_savings = calculate_monthly_capacity_savings(kva_before, kva_after, INDUSTRIAL_LEU_TARIFF)
    annual_savings = calculate_annual_capacity_savings(kva_before, kva_after, INDUSTRIAL_LEU_TARIFF)

    if kvar_req is not None and monthly_savings is not None:
        st.markdown("### Results")

        # Metrics
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Capacitor Size", f"{kvar_req:.1f} kVAr")
        with col2:
            st.metric("kVA Reduction", f"{kva_reduction:.1f} kVA")
        with col3:
            st.metric("Monthly Savings", f"€{monthly_savings:.2f}")
        with col4:
            st.metric("Annual Savings", f"€{annual_savings:,.2f}")

        # Visualization
        fig = go.Figure()

        categories = ["Before\nCorrection", "After\nCorrection"]
        kw_values = [kw_input, kw_input]
        kvar_before = kw_input * math.tan(math.acos(pf_current_input))
        kvar_after = kw_input * math.tan(math.acos(pf_target_input))

        fig.add_trace(
            go.Bar(
                x=categories,
                y=kw_values,
                name="Real Power (kW)",
                marker_color="#3B82F6",
            )
        )

        fig.add_trace(
            go.Bar(
                x=categories,
                y=[kvar_before, kvar_after],
                name="Reactive Power (kVAr)",
                marker_color="#EF4444",
            )
        )

        fig.update_layout(
            barmode="stack", yaxis={"title": "Power (kW/kVAr)"}, height=400, title="Power Triangle Comparison"
        )

        st.plotly_chart(fig, use_container_width=True)

        # Savings breakdown
        with st.expander("💰 Savings Breakdown"):
            st.markdown(f"""
            **Current Situation:**
            - Real Power: {kw_input:.1f} kW
            - Power Factor: {pf_current_input:.3f}
            - Apparent Power: {kva_before:.1f} kVA
            - Capacity Charge: €{kva_before * INDUSTRIAL_LEU_TARIFF["duos_capacity_charge_per_kva"]:.2f}/month

            **After Correction:**
            - Real Power: {kw_input:.1f} kW (unchanged)
            - Power Factor: {pf_target_input:.3f}
            - Apparent Power: {kva_after:.1f} kVA
            - Capacity Charge: €{kva_after * INDUSTRIAL_LEU_TARIFF["duos_capacity_charge_per_kva"]:.2f}/month

            **Savings:**
            - kVA Reduction: {kva_reduction:.1f} kVA
            - Monthly Savings: €{monthly_savings:.2f}
            - Annual Savings: €{annual_savings:,.2f}
            - Savings Rate: €{INDUSTRIAL_LEU_TARIFF["duos_capacity_charge_per_kva"]:.4f} per kVA per month
            """)
    else:
        st.error("Invalid inputs. Check that target PF > current PF and all values are in valid ranges.")

st.markdown("---")

# ── Section 2: Optimal PF Finder ─────────────────────────────────────────────
st.header("🎯 Optimal Power Factor Finder")
st.markdown("Find the power factor target that maximizes savings per kVAr invested.")

col1, col2 = st.columns(2)

with col1:
    opt_kw = st.number_input("Real Power (kW)", min_value=0.0, value=300.0, step=10.0, key="opt_kw")
    opt_pf_current = st.number_input(
        "Current Power Factor", min_value=0.01, max_value=1.0, value=0.70, step=0.01, key="opt_pf"
    )

with col2:
    min_pf = st.slider("Min Target PF", 0.85, 0.99, 0.90, 0.01)
    max_pf = st.slider("Max Target PF", min_pf, 1.0, 0.99, 0.01)

if st.button("Find Optimal PF", type="primary"):
    result = calculate_optimal_pf_target(opt_kw, opt_pf_current, INDUSTRIAL_LEU_TARIFF, min_pf, max_pf)

    if result:
        st.success(f"✅ Optimal Power Factor: **{result['optimal_pf']:.2f}**")

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Capacitor Size", f"{result['kvar_required']:.1f} kVAr")
        with col2:
            st.metric("Annual Savings", f"€{result['annual_savings']:,.2f}")
        with col3:
            st.metric("ROI Ratio", f"€{result['savings_per_kvar']:.2f}/kVAr/year")

        st.info(f"""
        The optimal target of **{result["optimal_pf"]:.2f}** provides the best return on investment,
        delivering **€{result["savings_per_kvar"]:.2f}** in annual savings per kVAr of capacitor installed.
        """)
    else:
        st.error("Could not find optimal PF. Check inputs.")

st.markdown("---")

# ── Section 3: Educational Content ───────────────────────────────────────────
with st.expander("📚 Understanding Power Factor Correction"):
    st.markdown(
        """
    ### What is Power Factor?

    Power factor (PF) is the ratio of real power (kW) to apparent power (kVA):
    - **PF = kW / kVA**
    - Range: 0 to 1 (or 0% to 100%)
    - Ideal: 0.95 or higher

    ### Why Correct It?

    **Reduced Capacity Charges:**
    - Lower apparent power (kVA) = lower demand charges
    - Industrial LEU tariff: €{:.4f}/kVA/month
    - Significant savings on monthly bills

    **Improved System Efficiency:**
    - Reduced current in cables
    - Lower energy losses
    - Better voltage regulation
    - Increased system capacity

    ### How Capacitors Help

    Capacitor banks provide reactive power (kVAr) locally:
    - Offsets inductive loads (motors, transformers)
    - Reduces reactive power drawn from utility
    - Improves power factor without changing real power

    ### Typical Targets

    - **Minimum:** 0.90 (avoid penalties)
    - **Optimal:** 0.92-0.95 (best ROI)
    - **Maximum:** 0.99 (diminishing returns above this)

    Going above 0.95 provides minimal additional savings while requiring larger capacitors.
    """.format(INDUSTRIAL_LEU_TARIFF["duos_capacity_charge_per_kva"])
    )

# ── Section 4: Facility Analysis (if data loaded) ────────────────────────────
if data_available:
    st.markdown("---")
    st.header("📊 Facility Analysis")
    st.markdown("Analyze power factor correction potential using your loaded data.")

    # Calculate average kW and PF
    avg_kw = df["Total kW"].mean()
    avg_pf = df["Average PF"].mean() if "Average PF" in df.columns else 0.9

    st.markdown(f"**Facility Averages:** {avg_kw:.1f} kW @ {avg_pf:.3f} PF")

    target_pf = st.slider("Target PF for Analysis", 0.85, 0.99, 0.95, 0.01, key="facility_target")

    if st.button("Analyze Facility Data"):
        result = calculate_optimal_pf_target(avg_kw, avg_pf, INDUSTRIAL_LEU_TARIFF)

        if result:
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Recommended Target", f"{result['optimal_pf']:.2f}")
            with col2:
                st.metric("Required Capacitor", f"{result['kvar_required']:.1f} kVAr")
            with col3:
                st.metric("Est. Annual Savings", f"€{result['annual_savings']:,.2f}")

            st.markdown("---")
            st.subheader("Detailed Analysis by Time Period")

            # Calculate PF correction for all rows
            df_analysis = calculate_pf_correction_savings_df(df, INDUSTRIAL_LEU_TARIFF, target_pf)

            # Summary stats
            col1, col2, col3 = st.columns(3)
            with col1:
                avg_kvar = df_analysis["kvar_required"].mean()
                st.metric("Avg Capacitor Needed", f"{avg_kvar:.1f} kVAr")
            with col2:
                total_monthly = df_analysis["monthly_savings_eur"].mean()
                st.metric("Avg Monthly Savings", f"€{total_monthly:.2f}")
            with col3:
                total_annual = df_analysis["annual_savings_eur"].mean()
                st.metric("Est. Annual Savings", f"€{total_annual:,.2f}")

            # Visualization of savings over time
            st.markdown("### Potential Savings Timeline")

            fig = go.Figure()

            fig.add_trace(
                go.Scatter(
                    x=df_analysis["timestamp"],
                    y=df_analysis["monthly_savings_eur"],
                    mode="lines",
                    name="Monthly Savings",
                    line={"color": "#10B981"},
                )
            )

            fig.update_layout(
                xaxis_title="Date",
                yaxis_title="Monthly Savings (€)",
                height=400,
                title=f"Potential Monthly Savings with {target_pf:.2f} PF Target",
            )

            st.plotly_chart(fig, use_container_width=True)

            # Show data table
            with st.expander("📋 View Detailed Data"):
                display_cols = [
                    "timestamp",
                    "Total kW",
                    "Average PF",
                    "kvar_required",
                    "kva_reduction",
                    "monthly_savings_eur",
                    "annual_savings_eur",
                ]
                available_cols = [col for col in display_cols if col in df_analysis.columns]
                st.dataframe(
                    df_analysis[available_cols].sort_values("timestamp", ascending=False).head(100),
                    use_container_width=True,
                )
