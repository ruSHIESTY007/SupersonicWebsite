import unittest
from solver_adapter import solve
from supersonicSolver import main
from app import app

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

if __name__=='__main__': unittest.main()
