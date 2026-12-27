"""API geometry and wave metadata; aerodynamic states come from the legacy solver."""
import math
import warnings
from functools import lru_cache
from supersonicSolver import airfoil_pres, airfoil_cLcD, GAMMA, R
from shape_solver import solve_shape, validate_polygon

MACH_DIAL = (1.01, 10)  # range of the Mach dial in web/controls.js


class NoSolution(ValueError):
    """Valid inputs with no attached solution. mach_range says where this geometry has one."""
    def __init__(self, message, mach_range):
        super().__init__(message)
        self.mach_range = mach_range


def _numbers(data, keys):
    values = {}
    for key in keys:
        value = data.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f'{key} must be a finite number.')
        values[key] = float(value)
    return values


def _guarded(compute):
    """Run solver code with numerical warnings as errors and no unhandled crashes."""
    with warnings.catch_warnings():
        warnings.simplefilter('error', RuntimeWarning)
        try:
            return compute()
        except ValueError:
            raise
        except Exception as error:  # e.g. RuntimeWarning, or scipy fsolve straying subsonic
            raise ValueError('The solver could not find an attached supersonic solution for these inputs.') from error


def _mach_range(attempt):
    """[lowest, highest] Mach on the dial where attempt(mach) solves, to 0.001, or None.

    A geometry solves over one unbroken Mach range: too slow and the shock
    detaches, too fast and a strong expansion reaches vacuum.
    """
    def solves(thousandths):
        try:
            _guarded(lambda: attempt(thousandths / 1000))
            return True
        except ValueError:
            return False

    def edge(good, bad):
        while abs(good - bad) > 1:
            middle = (good + bad) // 2
            good, bad = (middle, bad) if solves(middle) else (good, middle)
        return good / 1000

    slowest, fastest = (round(m * 1000) for m in MACH_DIAL)
    # Whole Mach numbers find most shapes quickly; the finer pass catches narrow ranges.
    candidates = [*range(fastest, slowest, -1000), *range(fastest, slowest, -100)]
    inside = next((m for m in candidates if solves(m)), None)
    return inside and [edge(inside, slowest - 1), edge(inside, fastest + 1)]


# The range depends on geometry only, so moving the Mach or temperature dial reuses it.
@lru_cache(maxsize=256)
def _diamond_mach_range(theta, alpha):
    return _mach_range(lambda mach: _solve_diamond(theta, alpha, mach))


@lru_cache(maxsize=256)
def _shape_mach_range(polygon):
    return _mach_range(lambda mach: solve_shape(list(polygon), mach, 293.15))


def solve_shape_request(data):
    values = _numbers(data, ('mach', 'temperature'))
    if values['mach'] <= 1 or values['temperature'] <= 0:
        raise ValueError('Require Mach > 1 and temperature > 0 K.')
    vertices = data.get('vertices')
    mach_range = _shape_mach_range(tuple(_guarded(lambda: validate_polygon(vertices))))
    try:
        result = _guarded(lambda: solve_shape(vertices, values['mach'], values['temperature']))
    except ValueError as error:
        raise NoSolution(str(error), mach_range) from error
    return dict(result, mach_range=mach_range)


def _solve_diamond(theta, alpha, mach):
    result = airfoil_pres(theta, alpha, mach, include_states=True)
    if isinstance(result, str):
        raise ValueError(result.strip())
    *_, angles, states = result
    if any(not math.isfinite(v) for state in states.values() for v in state.values()):
        raise ValueError('No finite attached supersonic solution for these inputs.')
    if any(state['mach'] <= 1 for state in states.values()):
        raise ValueError('A panel becomes subsonic; the sequential supersonic expansion model is unsupported.')
    return angles, states, airfoil_cLcD(theta, alpha, mach, result)


def _diamond_failure(mach, mach_range):
    if mach_range is None:
        return 'No attached solution at any Mach on the dial. Use a smaller wedge angle or angle of attack.'
    low, high = mach_range
    if mach < low:
        return f'No attached-shock solution below Mach {low:g} for this wedge. Raise Mach, or cool the air.'
    if mach > high:
        return f'No solution above Mach {high:g} for this wedge: the expansion is too strong.'
    return 'The solver could not find an attached supersonic solution for these inputs.'


def solve(data):
    values = _numbers(data, ('mach', 'temperature', 'included_angle', 'alpha'))
    m, t, theta, alpha = (values[k] for k in ('mach', 'temperature', 'included_angle', 'alpha'))
    if m <= 1 or t <= 0 or not 0 < theta < 90 or abs(alpha) >= 90:
        raise ValueError('Require Mach > 1, temperature > 0 K, 0 < included angle < 90°, and |α| < 90°.')
    mach_range = _diamond_mach_range(theta, alpha)
    try:
        angles, states, (cl, cd) = _guarded(lambda: _solve_diamond(theta, alpha, m))
    except ValueError as error:
        raise NoSolution(_diamond_failure(m, mach_range), mach_range) from error
    # Unit chord, equal front/rear panels. Rotate by -alpha in y-up coordinates.
    rotation = math.radians(-alpha)
    def rotate(x, y):
        return [x * math.cos(rotation) - y * math.sin(rotation), x * math.sin(rotation) + y * math.cos(rotation)]
    height = .5 * math.tan(math.radians(theta / 2))
    vertices = {'A': rotate(0, 0), 'B': rotate(.5, height), 'C': rotate(1, 0), 'D': rotate(.5, -height)}
    panels, waves = [], []
    for name, surface_angle, index, upstream, side in [
        ('AB', theta/2-alpha, 0, None, 1), ('BC', -theta/2-alpha, 1, 'AB', 1),
        ('AD', -theta/2-alpha, 2, None, -1), ('DC', theta/2-alpha, 4, 'AD', -1),
    ]:
        marker = float(angles[index])
        kind = 'shock' if marker > 0 else 'expansion' if marker < 0 else 'none'
        state = dict(states[name], id=name, surface='upper' if side == 1 else 'lower',
                     start=vertices[name[0]], end=vertices[name[1]], flow_angle=surface_angle,
                     surface_angle=surface_angle, wave_type=kind,
                     shock_angle=marker if marker > 0 else None,
                     expansion_turn=-marker if marker < 0 else None)
        panels.append(state)
        if kind == 'none':
            continue
        incoming_mach = states[upstream]['mach'] if upstream else m
        incoming_angle = (theta/2-alpha if side == 1 else -theta/2-alpha) if upstream else 0
        if kind == 'shock':
            directions = [incoming_angle + side * marker]
        else:
            # Fan bounding characteristics use upstream/downstream Mach angles.
            directions = [incoming_angle + side * math.degrees(math.asin(1/incoming_mach)),
                          surface_angle + side * math.degrees(math.asin(1/state['mach']))]
        waves.append({'panel': name, 'side': 'upper' if side == 1 else 'lower', 'type': kind, 'origin': state['start'], 'directions': directions,
                      'turn': -marker if marker < 0 else None, 'beta': marker if marker > 0 else None})
    return {'schema_version': 1, 'mode': 'parametric', 'inputs': values, 'mach_range': mach_range,
            'geometry': {'vertices': vertices, 'labels': vertices, 'outline': [vertices[k] for k in 'ABCD'],
                         'leading_edge': vertices['A'], 'trailing_edge': vertices['C'],
                         'chord': 1, 'units': 'x/c, y/c'},
            'panels': panels, 'waves': waves,
            'results': {'CL': cl, 'CD': cd, 'speed_of_sound': math.sqrt(GAMMA * R * t)},
            'conventions': {'gamma': GAMMA, 'axes': 'x downstream, y upward', 'chord_rotation': '-alpha',
                            'pressure': 'p/p∞; no dimensional pressure supplied',
                            'forces': 'pressure force / (q∞ · chord)'}}
