"""Unit tests use synthetic records and aggregate data only."""

import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import ndtr
from scipy.sparse import csr_matrix

from src.inputs import COLUMNS, DATA, LANDS, STAGES, read_blocks, ranks, write
from src.analysis import pair_sample, difference, cluster
from src.posterior import Design, Posterior, LAND_BASIS
from src.validate import SOURCE, replay, checks
from generate_demo import synthetic


class Processing(unittest.TestCase):
    def test_demo_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "generated.csv"
            write(synthetic(), path)
            a = pd.read_csv(path)
            b = pd.read_csv(DATA / "synthetic.csv")
            pd.testing.assert_frame_equal(a, b, rtol=1e-12, atol=1e-12)
            self.assertEqual(len(a), 408)
            self.assertEqual(set(a.columns), set(COLUMNS))

    def test_fields_and_threshold(self):
        d = read_blocks(DATA / "synthetic.csv")
        self.assertEqual((int(d.labels.ge(1).sum()), int(d.labels.ge(2).sum())), (264, 72))
        for tag, source in zip("KSRA", ["知识", "服务", "产业", "应用"]):
            self.assertTrue((d[tag] == d[source + "热点"].ge(2)).all())
        self.assertEqual(d.far.isna().sum(), 12)
        self.assertEqual(d["mix"].min(), 0)
        self.assertAlmostEqual(d.firm.iloc[0], d.QYSL.iloc[0] * 1e6 / d.JFMJ.iloc[0])
        self.assertAlmostEqual(d.dist.iloc[1], d["距离公共中心距离"].iloc[1] / 1000)

    def test_midrank_ties_missing_and_constant_metro(self):
        d = pd.DataFrame(dict(city=list("AAAABB"), metro=[0.0, 1.0, 1.0, np.nan, 0.0, 0.0]))
        y = ranks(d, "metro")
        np.testing.assert_allclose(
            y, [100 / 6, 200 / 3, 200 / 3, np.nan, np.nan, np.nan], equal_nan=True
        )
        np.testing.assert_allclose(ndtr(ranks(d, "metro", normal=True)), y / 100, equal_nan=True)

    def test_common_support_boundary_and_other_labels(self):
        d = pd.DataFrame(
            dict(
                cell=["yes"] * 8 + ["no"] * 5,
                K=[1, 1, 1, 0, 0, 0, 1, 0] + [1, 1, 0, 0, 0],
                S=[0, 0, 0, 1, 1, 1, 1, 0] + [0, 0, 1, 1, 1],
                R=[1] * 13,
            )
        )
        x = pair_sample(d, "K", "S")
        self.assertEqual(x.index.tolist(), list(range(6)))
        self.assertEqual(int(x.R.sum()), 6)

    def test_reject_duplicate_wrong_source_and_bad_grade(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "input.csv"
            d = pd.read_csv(DATA / "synthetic.csv").head(12)
            write(pd.concat([d, d]), path)
            with self.assertRaisesRegex(ValueError, "unique"):
                read_blocks(path)
            with self.assertRaisesRegex(ValueError, "Different input"):
                read_blocks(path, verify_source=True)
            d.loc[0, "知识热点"] = 9
            write(d, path)
            with self.assertRaisesRegex(ValueError, "grades"):
                read_blocks(path)


class BayesianModel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d = read_blocks(DATA / "synthetic.csv")
        cls.d = d[d.labels.gt(0) & d.land.isin(LANDS)]
        cls.z = ranks(d, "firm", normal=True).loc[cls.d.index].to_numpy()
        cls.design = Design(cls.d)
        cls.x = cls.design.matrix(cls.d)

    def test_centering_rotation_and_land_basis(self):
        np.testing.assert_allclose(LAND_BASIS.T @ LAND_BASIS, np.eye(2), atol=1e-14)
        np.testing.assert_allclose(LAND_BASIS.sum(axis=0), 0, atol=1e-14)
        n = len(self.design.cells)
        np.testing.assert_allclose(self.x[:, :n].T @ self.x[:, n:], 0, atol=1e-12)
        tags = self.d[list(STAGES)]
        raw = (tags - tags.groupby(self.d.cell).transform("mean")).to_numpy()
        rotated = self.x[:, n : n + 4]
        np.testing.assert_allclose(raw @ raw.T, rotated @ rotated.T, atol=1e-12)
        switched = self.design.matrix(self.d.assign(K=1, S=0))
        np.testing.assert_allclose(self.x[:, n + 4], switched[:, n + 4])
        self.assertTrue(np.any(np.abs(switched[:, n + 2] - self.x[:, n + 2]) > 0.5))

    def test_conjugate_moments_against_direct_solve(self):
        p = Posterior(self.x, self.z, self.design)
        self.assertEqual(len(p.grid), 80)
        self.assertAlmostEqual(p.weights.sum(), 1.0, places=12)
        self.assertTrue((p.weights >= 0).all() and p.grid.min() > 0 and p.grid.max() < 4.0)
        c = p.components[np.argmax(p.weights)]
        scales = self.design.scales.copy()
        scales[-self.design.random :] = c.tau
        v = self.x.T @ self.x + np.diag(1 / scales**2)
        b = np.linalg.solve(v, self.x.T @ self.z)
        np.testing.assert_allclose(b, c.mean, atol=1e-11)
        self.assertAlmostEqual(
            c.rate, 1 + 0.5 * (np.sum((self.z - self.x @ b) ** 2) + np.sum((b / scales) ** 2))
        )
        samples = p.sample(128, np.random.default_rng(991))
        self.assertTrue((samples[1] > 0).all())
        for x, y in zip(samples, p.sample(128, np.random.default_rng(991))):
            np.testing.assert_array_equal(x, y)

    def test_equations_7_and_8_sign_and_weight(self):
        a, b = csr_matrix([[1.0, 0.0], [0.0, 1.0], [0.0, 1.0]]), csr_matrix(np.zeros((3, 2)))
        draws = np.array([[1.0, 2.0], [-1.0, -2.0]]), np.ones(2), np.ones(2)
        x = difference(a, b, draws)
        expected = 100 * (ndtr(np.array([1.0, 2.0, 2.0]) / np.sqrt(2)).mean() - 0.5)
        np.testing.assert_allclose(x, [expected, -expected])
        np.testing.assert_allclose(difference(b, a, draws), -x)
        np.testing.assert_allclose(difference(a, b, draws, True), x, atol=3e-6)


class PublishedTables(unittest.TestCase):
    def test_rmsd_and_linkage(self):
        e = pd.read_csv(SOURCE / "fig4_contrasts.csv")
        d, t = cluster(e.sample(frac=1, random_state=3))
        v = d.set_index("pair").rmsd
        self.assertAlmostEqual(
            v["R-A"], np.linalg.norm(e.loc[e.pair.eq("R-A"), "median"]) / np.sqrt(6)
        )
        np.testing.assert_allclose(
            t.distance, [v["R-A"], (v["S-R"] + v["S-A"]) / 2, (v["K-S"] + v["K-R"] + v["K-A"]) / 3]
        )
        self.assertEqual(t.distance.round(2).tolist(), [5.33, 6.36, 7.89])
        with self.assertRaises((ValueError, KeyError)):
            cluster(e.iloc[:-1])

    def test_replay_and_detect_changed_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            replay(path)
            r = checks(path, "replay")
            self.assertEqual(len(r["reference_comparisons"]), 19)
            e = pd.read_csv(path / "fig4_contrasts.csv")
            e.loc[0, "median"] += 0.025
            write(e, path / "fig4_contrasts.csv")
            with self.assertRaises(AssertionError):
                checks(path, "replay")


if __name__ == "__main__":
    unittest.main()
