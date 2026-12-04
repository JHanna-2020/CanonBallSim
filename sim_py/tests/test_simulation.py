import math
import unittest
import random
from sim_cpp import sim_engine



class TestSimulation(unittest.TestCase):
    def test_ground_impact_termination(self):
        trajectory = sim_engine.run_simulation([50.0, math.radians(45.0), 0.0])
        self.assertGreater(len(trajectory), 1)
        self.assertEqual(trajectory[0][2], 0.0)
        self.assertLessEqual(trajectory[-1][2], 0.0)

    def test_vertical_shot(self):
        v0 = 30.0
        trajectory = sim_engine.run_simulation([v0, math.radians(90.0), 0.0])
        final_x, final_y = trajectory[-1][0], trajectory[-1][1]
        max_z = max(state[2] for state in trajectory)

        self.assertAlmostEqual(final_x, 0.0, places=4)
        self.assertAlmostEqual(final_y, 0.0, places=4)
        # Analytic peak height: v0^2 / (2 * g) ≈ 45.87 m
        self.assertAlmostEqual(max_z, (v0 ** 2) / (2 * 9.81), delta=0.5)

    def test_horizontal_range_45_deg(self):
        v0 = 50.0
        trajectory = sim_engine.run_simulation([v0, math.radians(45.0), 0.0])
        final_x = trajectory[-1][0]
        # Analytic range: v0^2 * sin(2*theta) / g ≈ 254.84 m
        self.assertAlmostEqual(final_x, (v0 ** 2) / 9.81, delta=2.0)

    def test_azimuth_90_deg_moves_along_y(self):
        trajectory = sim_engine.run_simulation([50.0, math.radians(45.0), math.radians(90.0)])
        final_x, final_y = trajectory[-1][0], trajectory[-1][1]
        self.assertAlmostEqual(final_x, 0.0, places=4)
        self.assertGreater(final_y, 200.0)
    def test_multiple_simulations_parallel(self):
        batch = [
            [50.0, math.radians(45.0), 0.0],
            [30.0, math.radians(60.0), math.radians(45.0)],
            [80.0, math.radians(30.0), math.radians(90.0)],
        ]
        results = sim_engine.run_multiple_simulations(batch)
        self.assertEqual(len(results), len(batch))

        for params, traj in zip(batch, results):
            single_traj = sim_engine.run_simulation(params)
            self.assertEqual(len(traj), len(single_traj))
            self.assertEqual(traj[-1], single_traj[-1])
    def test_random_initial_conditions(self):
        """Properties that must hold for any valid launch, not just hand-picked ones."""
        g, dt = 9.81, 0.01            # must match GRAVITY and dt in the C++ code
        rng = random.Random(1234)     # seeded -> same 200 balls every run

        batch = []
        for _ in range(200):
            v0 = rng.uniform(5.0, 150.0)
            theta_deg = rng.uniform(1.0, 85.0)    # avoid ~90°: horizontal direction is undefined
            phi_deg = rng.uniform(0.0, 360.0)
            batch.append([v0, math.radians(theta_deg), math.radians(phi_deg)])

        results = sim_engine.run_multiple_simulations(batch)
        self.assertEqual(len(results), len(batch))

        for i, ((v0, theta, phi), traj) in enumerate(zip(batch, results)):
            with self.subTest(ball=i, v0=v0, theta_deg=math.degrees(theta), phi_deg=math.degrees(phi)):
                first, before_last, last = traj[0], traj[-2], traj[-1]

                # 1. Launch from the origin
                self.assertEqual(first[:3], [0.0, 0.0, 0.0])

                # 2. Stops at the FIRST step at/below ground, not earlier or later
                self.assertGreater(before_last[2], 0.0)
                self.assertLessEqual(last[2], 0.0)

                # 3. Overshoot is at most one Euler step: z_last = z_prev + vz_prev*dt, z_prev > 0
                vz_prev = last[5] + g * dt
                self.assertGreaterEqual(last[2], vz_prev * dt - 1e-12)

                # 4. Lands along the azimuth (gravity has no x/y component)
                r = math.hypot(last[0], last[1])
                self.assertAlmostEqual(last[0] / r, math.cos(phi), places=9)
                self.assertAlmostEqual(last[1] / r, math.sin(phi), places=9)

                # 5. Flight time vs analytic 2*v0*sin(theta)/g: Euler takes 1–2 extra steps
                t_numeric = (len(traj) - 1) * dt
                t_analytic = 2 * v0 * math.sin(theta) / g
                self.assertGreater(t_numeric - t_analytic, 0.0)
                self.assertLessEqual(t_numeric - t_analytic, 2 * dt)

if __name__ == "__main__":
    unittest.main()
