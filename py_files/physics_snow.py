import math


def max_snow_grade_pct(frictional_force, normal_force):
    """
    Calculate the maximum grade a car can hold on snow.

    The result is symmetric for uphill and downhill movement because the
    same traction-limited slope determines whether gravity can be resisted.

    Parameters:
    - frictional_force: Available friction force (in newtons).
    - normal_force: Normal force (in newtons).

    Returns:
    - A tuple containing (grade percent, grade angle in degrees).
    """
    if normal_force <= 0:
        raise ValueError("normal_force must be greater than zero")

    effective_mu = max(0.0, frictional_force / normal_force)
    max_grade_angle = math.atan(effective_mu)
    max_grade_pct = math.tan(max_grade_angle) * 100.0

    return max_grade_pct, math.degrees(max_grade_angle)


def physics_snow(threshold, snow_depth, curb_weight, drivetrain, tire_pressure):
    """
    Calculate the physics of a car driving through snow.

    Parameters:
    - threshold: The threshold for snow depth (in meters).
    - snow_depth: The actual snow depth (in meters).
    - curb_weight: The curb weight of the car (in kilograms).
    - drivetrain: The drivetrain type of the car ('FWD', 'RWD', 'AWD').
    - tire_pressure: The tire pressure of the car (in psi).

    Returns:
    - A dictionary containing the calculated physics parameters, including
      symmetric maximum uphill/downhill grades in percent.
    """
    # Constants
    g = 9.81  # Acceleration due to gravity (m/s^2)
    mu_snow = 0.1  # Coefficient of friction for snow (approximate)

    # Calculate the normal force
    normal_force = curb_weight * g

    # Calculate the frictional force
    frictional_force = mu_snow * normal_force

    # Adjust friction based on drivetrain
    if drivetrain == 'FWD':
        frictional_force *= 0.9  # Front-wheel drive may have less traction in snow
    elif drivetrain == 'RWD':
        frictional_force *= 0.8  # Rear-wheel drive may have even less traction in snow
    elif drivetrain == 'AWD':
        frictional_force *= 1.1  # All-wheel drive may have better traction in snow

    # Adjust friction based on tire pressure
    if tire_pressure < 30:
        frictional_force *= 1.05  # Lower tire pressure can increase traction slightly
    elif tire_pressure > 35:
        frictional_force *= 0.95  # Higher tire pressure can decrease traction slightly

    # Determine if the car can move through the snow
    can_move = snow_depth <= threshold and frictional_force > (curb_weight * g * 0.05)

    max_grade_pct, max_grade_angle_deg = max_snow_grade_pct(
        frictional_force,
        normal_force,
    )
    if not can_move:
        max_grade_pct = 0.0
        max_grade_angle_deg = 0.0

    return {
        "normal_force": normal_force,
        "frictional_force": frictional_force,
        "can_move": can_move,
        "effective_mu": frictional_force / normal_force,
        "max_grade_pct": max_grade_pct,
        "max_grade_angle_deg": max_grade_angle_deg,
        "max_grade_up_pct": max_grade_pct,
        "max_grade_down_pct": max_grade_pct,
        "snow_depth": snow_depth,
        "threshold": threshold,
        "curb_weight": curb_weight,
        "drivetrain": drivetrain,
        "tire_pressure": tire_pressure,
    }