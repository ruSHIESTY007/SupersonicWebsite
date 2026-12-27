import math
import unittest
from solver_adapter import solve
from supersonicSolver import main
from app import app
from shape_solver import solve_shape

class SolverIntegration(unittest.TestCase):
    def inputs(self, alpha=3):
        return dict(mach=2, temperature=293.15, included_angle=12, alpha=alpha)

    def test_legacy_result_and_pressure_consistency(self):
        result = solve(self.inputs())
        legacy = main(2,293.15,12,3)
        self.assertAlmostEqual(result['results']['CL'], legacy['CL'], places=6)
        self.assertAlmostEqual(result['results']['CD'], legacy['CD'], places=6)
        for panel in result['panels']:
            self.assertAlmostEqual(panel['cp'], legacy['Cp_'+panel['id']], places=6)
            self.assertAlmostEqual(panel['cp'], 2/(1.4*4)*(panel['pressure_ratio']-1))
        self.assertEqual(len(result['waves']),4)
        self.assertTrue(all(w['origin'] != result['geometry']['vertices']['C'] for w in result['waves']))

    def test_incidence_mirror_and_zero(self):
        for alpha in (3,6,8):
            pos,neg=solve(self.inputs(alpha)),solve(self.inputs(-alpha))
            self.assertAlmostEqual(pos['results']['CL'],-neg['results']['CL'])
            self.assertAlmostEqual(pos['results']['CD'],neg['results']['CD'])
            self.assertAlmostEqual(pos['panels'][0]['mach'],neg['panels'][2]['mach'])
        self.assertAlmostEqual(solve(self.inputs(0))['results']['CL'],0)
        self.assertEqual(len(solve(self.inputs(6))['waves']),3)

    def test_alpha_near_half_angle_uses_single_shock_case(self):
        exact = solve(self.inputs(6))
        for alpha in (6 + 1e-12, 6 - 1e-12, 6 + 1e-6, 6 - 1e-6, 0.1 * 60):
            for sign in (1, -1):
                result = solve(self.inputs(sign * alpha))
                self.assertEqual(len(result['waves']), 3)
                self.assertAlmostEqual(result['results']['CL'], sign * exact['results']['CL'], places=6)
                self.assertAlmostEqual(result['results']['CD'], exact['results']['CD'], places=6)

    def test_api_and_invalid_cases(self):
        client=app.test_client()
        with client.get('/') as page:
            self.assertEqual(page.status_code,200)
        self.assertEqual(client.post('/api/solve',json=self.inputs()).status_code,200)
        for data in ({},dict(self.inputs(),mach=1),dict(self.inputs(),mach=True),dict(self.inputs(),alpha=40)):
            response=client.post('/api/solve',json=data)
            self.assertEqual(response.status_code,422)
            self.assertIn('error',response.json)
        self.assertEqual(client.post('/api/solve',json=[]).status_code,400)

    def test_temperature_reaches_solver_but_not_coefficients(self):
        # At fixed Mach, CL/CD are independent of temperature; speed of sound is not.
        cold, hot = (solve(dict(self.inputs(), temperature=t))['results'] for t in (200, 800))
        self.assertAlmostEqual(hot['speed_of_sound'] / cold['speed_of_sound'], 2)
        self.assertGreater(cold['CL'], 0)
        for key in ('CL', 'CD'):
            self.assertAlmostEqual(hot[key], cold[key])

    def test_mach_range_marks_exactly_where_the_solver_works(self):
        client = app.test_client()
        for theta, alpha in ((12, 3), (12, -3), (4, 0), (45, 10), (12, 25)):
            for url, shape in (('/api/solve', dict(included_angle=theta, alpha=alpha)),
                               ('/api/solve-shape', dict(vertices=diamond(theta, alpha)))):
                post = lambda mach: client.post(url, json=dict(shape, mach=mach, temperature=293.15))
                low, high = post(4).json['mach_range']
                self.assertEqual([post(low).status_code, post(high).status_code], [200, 200])
                below = post(round(low - .001, 3))
                self.assertEqual((below.status_code, below.json['mach_range']), (422, [low, high]))
                if high < 10:
                    self.assertEqual(post(round(high + .001, 3)).status_code, 422)
        blunt = client.post('/api/solve', json=dict(self.inputs(25), included_angle=45))
        self.assertEqual((blunt.status_code, blunt.json['mach_range']), (422, None))

    def test_solver_crash_becomes_clean_error(self):
        # fsolve inside expansion_fan_M2 strays subsonic here; must be a 422, not a 500
        response = app.test_client().post('/api/solve', json=dict(self.inputs(6), mach=1.5))
        self.assertEqual(response.status_code, 422)
        self.assertIn('error', response.json)


def diamond(theta, alpha):
    h, r = .5 * math.tan(math.radians(theta / 2)), math.radians(-alpha)
    rot = lambda x, y: [x * math.cos(r) - y * math.sin(r), x * math.sin(r) + y * math.cos(r)]
    return [rot(0, 0), rot(.5, -h), rot(1, 0), rot(.5, h)]


class ShapeSolver(unittest.TestCase):
    def test_drawn_diamond_matches_parametric_solver(self):
        for mach, theta, alpha in [(2, 12, 3), (3, 8, -5), (1.6, 6, 0), (2, 12, 6), (2.5, 10, 9)]:
            ref = solve(dict(mach=mach, temperature=293.15, included_angle=theta, alpha=alpha))
            shape = solve_shape(diamond(theta, alpha), mach, 293.15)
            panels = {p['id']: p for p in shape['panels']}
            for p in ref['panels']:
                for key in ('mach', 'pressure_ratio', 'cp'):
                    self.assertAlmostEqual(p[key], panels[p['id']][key], places=10)
            self.assertEqual(len(shape['waves']), len(ref['waves']))
            self.assertAlmostEqual(shape['results']['incidence'], alpha)
            # Both modes use pressure force / (q * chord).
            self.assertAlmostEqual(shape['results']['CL'], ref['results']['CL'], places=10)
            self.assertAlmostEqual(shape['results']['CD'], ref['results']['CD'], places=10)

    def test_orientation_and_redundant_points_do_not_matter(self):
        base = solve_shape(diamond(12, 3), 2, 293.15)['results']
        messy = diamond(12, 3)[::-1]
        messy.insert(1, list(messy[0]))                                        # duplicate corner
        messy.insert(3, [(messy[2][0] + messy[3][0]) / 2, (messy[2][1] + messy[3][1]) / 2])  # collinear
        for key in ('CL', 'CD'):
            self.assertAlmostEqual(solve_shape(messy, 2, 293.15)['results'][key], base[key])

    def test_wedge_with_flat_base(self):
        result = solve_shape([[0, 0], [1, .105], [1, -.105]], 2, 293.15)
        self.assertEqual([p['surface'] for p in result['panels']], ['upper', 'lower', 'base'])
        self.assertAlmostEqual(result['results']['CL'], 0)
        self.assertGreater(result['results']['CD'], 0)

    def test_invalid_shapes_are_rejected(self):
        star = [[math.cos(math.radians(90 + 144 * k)), math.sin(math.radians(90 + 144 * k))] for k in range(5)]
        cases = {
            'concave': [[0, 0], [.5, .2], [.4, 0], [1, 0], [.5, -.2]],
            'crosses itself': star,
            'perpendicular': [[0, 0], [0, .1], [1, 0]],
            'detaches': [[0, 0], [.5, .6], [1, 0], [.5, -.6]],
            'straight line': [[0, 0], [.5, 0], [1, 0]],
            'pair of finite': [[0, 0], [1, 'x'], [2, 0]],
        }
        for message, points in cases.items():
            with self.assertRaises(ValueError) as caught:
                solve_shape(points, 2, 293.15)
            self.assertIn(message, str(caught.exception))

    def test_shape_api(self):
        client = app.test_client()
        ok = client.post('/api/solve-shape', json=dict(mach=2, temperature=293.15, vertices=diamond(12, 0)))
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.json['mode'], 'shape')
        for data in (dict(mach=2, temperature=293.15), dict(mach=0.8, temperature=293.15, vertices=diamond(12, 0)),
                     dict(mach=2, temperature=293.15, vertices='nope')):
            self.assertEqual(client.post('/api/solve-shape', json=data).status_code, 422)


if __name__=='__main__': unittest.main()
