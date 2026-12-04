"""API geometry and wave metadata; aerodynamic states come from the legacy solver."""
import math
import warnings
from supersonicSolver import airfoil_pres, airfoil_cLcD, GAMMA, R


def solve(data):
    values = {}
    for key in ('mach', 'temperature', 'included_angle', 'alpha'):
        value = data.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f'{key} must be a finite number.')
        values[key] = float(value)
    m, t, theta, alpha = (values[k] for k in ('mach', 'temperature', 'included_angle', 'alpha'))
    if m <= 1 or t <= 0 or not 0 < theta < 90 or abs(alpha) >= 90:
        raise ValueError('Require Mach > 1, temperature > 0 K, 0 < included angle < 90°, and |α| < 90°.')
    with warnings.catch_warnings():
        warnings.simplefilter('error', RuntimeWarning)
        result = airfoil_pres(theta, alpha, m, include_states=True)
        if isinstance(result, str):
            raise ValueError(result.strip())
        *_, angles, states = result
        if any(not math.isfinite(v) for state in states.values() for v in state.values()):
            raise ValueError('No finite attached supersonic solution for these inputs.')
        if any(state['mach'] <= 1 for state in states.values()):
            raise ValueError('A panel becomes subsonic; the sequential supersonic expansion model is unsupported.')
        cl, cd = airfoil_cLcD(theta, alpha, m, result)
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
        waves.append({'panel': name, 'type': kind, 'origin': state['start'], 'directions': directions,
                      'turn': -marker if marker < 0 else None, 'beta': marker if marker > 0 else None})
    return {'schema_version': 1, 'mode': 'parametric', 'inputs': values,
            'geometry': {'vertices': vertices, 'chord': 1, 'units': 'x/c, y/c'},
            'panels': panels, 'waves': waves,
            'results': {'CL': cl, 'CD': cd, 'speed_of_sound': math.sqrt(GAMMA * R * t)},
            'conventions': {'gamma': GAMMA, 'axes': 'x downstream, y upward', 'chord_rotation': '-alpha',
                            'pressure': 'p/p∞; no dimensional pressure supplied',
                            'forces': 'legacy solver coefficient normalization preserved'}}
