"""Shock-expansion analysis of a user-drawn convex polygon (the "Interactive" tab).

All compressible-flow relations come from supersonicSolver.py: oblique_shock(),
expansion_fan_M2() and nu(). This module only does geometry and bookkeeping:
it validates the polygon, splits it into upper and lower surfaces at the
leading/trailing edges, and marches those relations panel by panel from the
leading edge, exactly as airfoil_pres() does for the diamond.

Why convex only: walking from the leading edge along a convex surface, the
surface only ever turns *away* from the flow after the first panel. So the
only possible compression is at the leading edge and every later corner is a
simple Prandtl-Meyer expansion. A concave corner would create a second shock
that intersects the expansion waves, which shock-expansion theory cannot
represent.

Coefficients here use the standard normalization: integrated pressure force
divided by (q_inf * chord), where chord = |trailing edge - leading edge|.
"""
import math
import warnings

from supersonicSolver import ANGLE_TOLERANCE, GAMMA, R, expansion_fan_M2, nu, oblique_shock

MAX_VERTICES = 40
NU_MAX = (math.sqrt((GAMMA + 1) / (GAMMA - 1)) - 1) * math.pi / 2  # max Prandtl-Meyer angle [rad]
LABELS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'


def _cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def validate_polygon(points):
    """Return the polygon as a counter-clockwise list of (x, y), or raise ValueError.

    Duplicate and collinear vertices are dropped. The polygon must be convex
    and simple: every corner turns the same way, and the turns add up to one
    full revolution (a star such as a pentagram turns the same way at every
    corner but goes around twice).
    """
    if not isinstance(points, list) or not 3 <= len(points) <= MAX_VERTICES:
        raise ValueError(f'Provide between 3 and {MAX_VERTICES} vertices.')
    poly = []
    for point in points:
        if (not isinstance(point, (list, tuple)) or len(point) != 2
                or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in point)):
            raise ValueError('Each vertex must be a pair of finite numbers [x, y].')
        poly.append((float(point[0]), float(point[1])))

    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    scale = max(max(xs) - min(xs), max(ys) - min(ys))
    if scale == 0:
        raise ValueError('The shape has no size.')

    # Drop repeated points, then collinear points, until nothing changes.
    changed = True
    while changed and len(poly) >= 3:
        changed = False
        for i in range(len(poly)):
            a, b, c = poly[i - 1], poly[i], poly[(i + 1) % len(poly)]
            edge = math.dist(a, b) * math.dist(b, c)
            if math.dist(a, b) <= 1e-9 * scale or abs(_cross(a, b, c)) <= 1e-9 * edge:
                del poly[i]
                changed = True
                break
    if len(poly) < 3:
        raise ValueError('The shape needs at least 3 corners that are not in a straight line.')

    n = len(poly)
    turns = []
    for i in range(n):
        a, b, c = poly[i - 1], poly[i], poly[(i + 1) % n]
        heading_in = math.atan2(b[1] - a[1], b[0] - a[0])
        heading_out = math.atan2(c[1] - b[1], c[0] - b[0])
        turns.append((heading_out - heading_in + math.pi) % (2 * math.pi) - math.pi)
    signs = {math.copysign(1, t) for t in turns}
    if len(signs) > 1:
        bad = next(i for i, t in enumerate(turns) if math.copysign(1, t) != math.copysign(1, sum(turns)))
        raise ValueError(f'The shape is concave at corner {bad + 1}. Only convex shapes are supported.')
    if abs(abs(sum(turns)) - 2 * math.pi) > 1e-6:
        raise ValueError('The outline crosses itself. Draw a simple convex shape.')

    if sum(turns) < 0:  # clockwise -> make counter-clockwise
        poly.reverse()
    return poly


def _march(chain, side, mach_inf):
    """March shock/expansion relations along one surface (side +1 upper, -1 lower)."""
    mach, pressure, flow = mach_inf, 1.0, 0.0
    results = []
    for k, (start, end) in enumerate(zip(chain, chain[1:])):
        phi = math.degrees(math.atan2(end[1] - start[1], end[0] - start[0]))
        turn = side * (phi - flow)  # > 0 compresses the flow, < 0 expands it
        wave = {'type': 'none', 'origin': list(start)}
        corner = 'the leading edge' if k == 0 else f'corner {k + 1} of the {"upper" if side > 0 else "lower"} surface'
        if turn > ANGLE_TOLERANCE:
            try:
                shock = oblique_shock(turn, mach)
            except RuntimeWarning:  # arccos/sqrt out of range right at detachment
                shock = 'detached'
            if isinstance(shock, str):
                raise ValueError(f'The shock detaches at {corner} ({turn:.2f}° turn at M {mach:.2f}). '
                                 'Make it sharper or increase Mach.')
            mach_2, beta, pressure_ratio = shock[0], shock[1], shock[2]
            if mach_2 <= 1:
                raise ValueError(f'The flow becomes subsonic behind the shock at {corner}.')
            wave.update(type='shock', beta=beta, directions=[flow + side * beta])
        elif turn < -ANGLE_TOLERANCE:
            expansion = -turn
            nu_2 = nu(mach) + math.radians(expansion)
            if nu_2 >= NU_MAX:
                raise ValueError(f'The expansion at {corner} ({expansion:.1f}°) exceeds the maximum '
                                 'Prandtl-Meyer turn; the flow would expand to vacuum.')
            try:
                mach_2, pressure_ratio = expansion_fan_M2(expansion, mach)[:2]
            except Exception:  # fsolve can step below Mach 1, where nu() is complex
                mach_2 = math.nan
            if not math.isfinite(mach_2) or abs(nu(mach_2) - nu_2) > 1e-6:
                raise ValueError(f'The Prandtl-Meyer solution did not converge at {corner}.')
            wave.update(type='expansion', turn=expansion, directions=[
                flow + side * math.degrees(math.asin(1 / mach)),
                phi + side * math.degrees(math.asin(1 / mach_2)),
            ])
        else:
            mach_2, pressure_ratio = mach, 1.0
        mach, pressure, flow = mach_2, pressure * pressure_ratio, phi
        results.append((start, end, phi, mach, pressure, wave))
    return results


def solve_shape(points, mach_inf, temperature):
    """Analyze a convex polygon in a freestream moving in +x. Returns API-ready dict."""
    poly = validate_polygon(points)
    n = len(poly)
    xs = [p[0] for p in poly]
    span = max(xs) - min(xs)
    tolerance = 1e-9 * span
    leading = [i for i in range(n) if xs[i] - min(xs) <= tolerance]
    trailing = [i for i in range(n) if max(xs) - xs[i] <= tolerance]
    if len(leading) > 1:
        raise ValueError('The front face is perpendicular to the flow, so the shock would detach. '
                         'Give the shape a pointed leading edge.')
    le = leading[0]

    # Counter-clockwise from the leading edge runs along the LOWER surface.
    lower, upper = [le], [le]
    i = le
    while i not in trailing:
        i = (i + 1) % n
        lower.append(i)
    i = le
    while i not in trailing:
        i = (i - 1) % n
        upper.append(i)

    # Letters: A at the leading edge, around the upper surface, back along the lower.
    order = upper + [j for j in reversed(lower) if j not in upper]
    label = {j: LABELS[k] for k, j in enumerate(order)}

    q_cp = 2 / (GAMMA * mach_inf ** 2)
    panels, waves = [], []
    with warnings.catch_warnings():
        warnings.simplefilter('error', RuntimeWarning)
        for chain, side, surface in ((upper, 1, 'upper'), (lower, -1, 'lower')):
            for (start, end, phi, mach, pressure, wave), (a, b) in zip(
                    _march([poly[j] for j in chain], side, mach_inf), zip(chain, chain[1:])):
                name = label[a] + label[b]
                panels.append({
                    'id': name, 'surface': surface, 'start': list(start), 'end': list(end),
                    'mach': mach, 'pressure_ratio': pressure, 'cp': q_cp * (pressure - 1),
                    'flow_angle': phi, 'surface_angle': phi, 'wave_type': wave['type'],
                    'shock_angle': wave.get('beta'), 'expansion_turn': wave.get('turn'),
                })
                if wave['type'] != 'none':
                    waves.append(dict(wave, panel=name, side=surface,
                                      beta=wave.get('beta'), turn=wave.get('turn')))
    if len(trailing) == 2:
        a, b = upper[-1], lower[-1]
        panels.append({
            'id': label[a] + label[b], 'surface': 'base', 'start': list(poly[a]), 'end': list(poly[b]),
            'mach': None, 'pressure_ratio': 1.0, 'cp': 0.0, 'flow_angle': None, 'surface_angle': 90.0,
            'wave_type': 'base', 'shock_angle': None, 'expansion_turn': None,
        })

    leading_edge = poly[le]
    trailing_edge = (poly[upper[-1]] if len(trailing) == 1 else
                     tuple((poly[upper[-1]][k] + poly[lower[-1]][k]) / 2 for k in range(2)))
    chord = math.dist(leading_edge, trailing_edge)

    # Pressure force: F = -sum(Cp * outward_normal * length) / chord. For a CCW
    # polygon the outward normal times length of edge (x1,y1)->(x2,y2) is (dy, -dx).
    by_edge = {(tuple(p['start']), tuple(p['end'])): p['cp'] for p in panels}
    force_x = force_y = 0.0
    for j in range(n):
        p1, p2 = poly[j], poly[(j + 1) % n]
        cp = by_edge.get((p1, p2), by_edge.get((p2, p1), 0.0))
        force_x -= cp * (p2[1] - p1[1])
        force_y -= cp * -(p2[0] - p1[0])

    return {
        'schema_version': 1, 'mode': 'shape',
        'inputs': {'mach': mach_inf, 'temperature': temperature, 'vertices': [list(p) for p in poly]},
        'geometry': {
            'outline': [list(p) for p in poly], 'labels': {label[j]: list(poly[j]) for j in range(n)},
            'leading_edge': list(leading_edge), 'trailing_edge': list(trailing_edge),
            'chord': chord, 'units': 'drawing units (x downstream, y upward)',
        },
        'panels': panels, 'waves': waves,
        'results': {
            'CL': force_y / chord, 'CD': force_x / chord,
            'incidence': -math.degrees(math.atan2(trailing_edge[1] - leading_edge[1],
                                                  trailing_edge[0] - leading_edge[0])),
            'speed_of_sound': math.sqrt(GAMMA * R * temperature),
        },
        'conventions': {
            'gamma': GAMMA, 'axes': 'x downstream, y upward',
            'pressure': 'p/p∞', 'forces': 'pressure force / (q∞ · chord); chord = |TE − LE|',
            'base': 'a flat rear face is given freestream pressure (base flow is not modeled)',
        },
    }
