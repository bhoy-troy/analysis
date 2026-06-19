import math


def calculate_single_phase_power(volts, i, pf):
    """
    Calculates power metrics for a single-phase system.

    Parameters:
    v  (float): RMS Voltage (Volts)
    i  (float): RMS Current (Amps)
    pf (float): Power Factor (0.0 to 1.0)

    Returns:
    dict: Active Power (kW), Reactive Power (kVAR), Apparent Power (kVA)
    """
    # Safeguard for PF bounds
    pf = max(0.0, min(1.0, pf))

    # Calculate components
    s_va = volts * i
    p_w = s_va * pf

    # Q = sqrt(S^2 - P^2)
    q_var = math.sqrt(max(0.0, (s_va**2) - (p_w**2)))

    return {"active_power_kw": p_w / 1000.0, "reactive_power_kvar": q_var / 1000.0, "apparent_power_kva": s_va / 1000.0}


def calculate_three_phase_power(volt_line, i_line, pf):
    """
    Calculates power metrics for a balanced three-phase system using line values.

    Parameters:
    v_line (float): Line-to-Line Voltage (Volts)
    i_line (float): Line Current (Amps)
    pf     (float): Power Factor (0.0 to 1.0)

    Returns:
    dict: Active Power (kW), Reactive Power (kVAR), Apparent Power (kVA)
    """
    pf = max(0.0, min(1.0, pf))
    sqrt_3 = math.sqrt(3)

    s_va = sqrt_3 * volt_line * i_line
    p_w = s_va * pf
    q_var = math.sqrt(max(0.0, (s_va**2) - (p_w**2)))

    return {"active_power_kw": p_w / 1000.0, "reactive_power_kvar": q_var / 1000.0, "apparent_power_kva": s_va / 1000.0}


def calculate_required_kvar(p_kw, pf_existing, pf_target=0.95):
    """
    Calculates the required capacitor bank size (kVAR) to improve power factor.

    Parameters:
    p_kw        (float): Existing Active Power (kW)
    pf_existing (float): Current Power Factor (0.0 to 1.0)
    pf_target   (float): Desired Power Factor (0.0 to 1.0, default 0.95)

    Returns:
    float: Required correction in kVAR
    """
    if pf_existing >= pf_target:
        return 0.0  # No correction needed

    # Calculate phase angles in radians
    theta_existing = math.acos(pf_existing)
    theta_target = math.acos(pf_target)

    # Q_req = P * (tan(theta_1) - tan(theta_2))
    kvar_required = p_kw * (math.tan(theta_existing) - math.tan(theta_target))

    return round(kvar_required, 2)


# --- EXAMPLE USAGE ---
if __name__ == "__main__":
    print("--- 3-Phase Factory Scenario ---")
    # A factory runs on a 415V 3-Phase supply, drawing 250A with a poor PF of 0.72
    v = 415
    i = 250
    pf_now = 0.72

    current_metrics = calculate_three_phase_power(v, i, pf_now)
    print(f"Current Active Power:   {current_metrics['active_power_kw']:.2f} kW")
    print(f"Current Reactive Power: {current_metrics['reactive_power_kvar']:.2f} kVAR")
    print(f"Current Apparent Power: {current_metrics['apparent_power_kva']:.2f} kVA")

    # Calculate compensation needed to hit a target PF of 0.96
    target_pf = 0.96
    needed_correction = calculate_required_kvar(
        p_kw=current_metrics["active_power_kw"], pf_existing=pf_now, pf_target=target_pf
    )

    print(f"\nCorrection Needed to reach {target_pf} PF: {needed_correction} kVAR")
