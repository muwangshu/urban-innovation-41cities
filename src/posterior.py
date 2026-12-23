"""Gaussian hierarchical regression on within-city normal scores, by quadrature."""

from dataclasses import dataclass

import numpy as np
from scipy.linalg import cho_factor, cho_solve, solve_triangular
from scipy.special import logsumexp, roots_legendre
from .inputs import LANDS


LAND_BASIS = np.array(
    [
        [1 / np.sqrt(2), 1 / np.sqrt(6)],
        [-1 / np.sqrt(2), 1 / np.sqrt(6)],
        [0, -2 / np.sqrt(6)],
    ]
)
FOUR_TERMS = ["KRdiff", "KRtotal", "S", "A"]


def base_values(frame, terms):
    # Orthogonal K/R rotation preserves the isotropic slope priors. Center within cell below.
    rotated = frame.assign(
        KRdiff=(frame.K - frame.R) / np.sqrt(2),
        KRtotal=(frame.K + frame.R - 1) / np.sqrt(2),
    )
    return rotated[terms + ["log_area"]]


class Design:
    def __init__(self, frame, land_scale=0.5):
        self.terms = self.vary = FOUR_TERMS
        self.cells = sorted(frame.cell.unique())
        self.cities = sorted(frame.city.unique())
        self.cell_map = {x: i for i, x in enumerate(self.cells)}
        self.city_map = {x: i for i, x in enumerate(self.cities)}
        base = base_values(frame, self.terms)
        self.centers = base.groupby(frame.cell).mean().loc[self.cells].to_numpy()
        self.features = list(base.columns)
        self.names = (
            ["intercept/" + x for x in self.cells]
            + self.features
            + [f"land{j + 1}/{t}" for t in self.vary for j in range(2)]
            + [f"city/{t}/{c}" for t in self.vary for c in self.cities]
        )
        self.random = len(self.vary) * len(self.cities)
        # Prior SD multipliers relative to residual SD. City slopes use tau.
        self.scales = np.r_[
            np.full(len(self.cells), 3.0),
            np.ones(len(self.features)),
            np.full(2 * len(self.vary), land_scale),
            np.ones(self.random),
        ]

    def matrix(self, frame):
        """Keep the original fitting-sample centers, including for both counterfactuals."""
        g = frame.cell.map(self.cell_map).to_numpy(dtype=int)
        c = frame.city.map(self.city_map).to_numpy(dtype=int)
        land = frame.land.map({x: i for i, x in enumerate(LANDS)}).to_numpy(dtype=int)
        n = len(frame)
        row = np.arange(n)
        baseline = np.zeros((n, len(self.cells)))
        baseline[row, g] = 1
        values = base_values(frame, self.terms).to_numpy() - self.centers[g]
        parts = [baseline, values]
        city_parts = []
        for term in self.vary:
            x = values[:, self.features.index(term)]
            parts.append(LAND_BASIS[land] * x[:, None])
            city = np.zeros((n, len(self.cities)))
            city[row, c] = x
            city_parts.append(city)
        return np.asfortranarray(np.column_stack(parts + city_parts))


@dataclass
class Component:
    tau: float
    chol: np.ndarray
    mean: np.ndarray
    rate: float


class Posterior:
    """IG(2,1) on residual variance; integrate the Gaussian and IG blocks exactly."""

    def __init__(self, X, z, design, tau_scale=0.5, nodes=80):
        if not np.isfinite(X).all() or not np.isfinite(z).all():
            raise ValueError("Non-finite model input")
        self.XtX = X.T @ X
        self.Xtz = X.T @ z
        self.ztz = float(z @ z)
        self.n = len(z)
        self.shape = 2 + len(z) / 2
        self.design = design
        self.tau_scale = tau_scale
        self._integrate(nodes)

    def _integrate(self, nodes):
        tau_scale = self.tau_scale
        design = self.design
        pts, weights = roots_legendre(nodes)
        # Half-normal mass above 8 scale units is less than 1.3e-15.
        self.grid = (pts + 1) * 4 * tau_scale
        log_weights = np.log(weights * 4 * tau_scale) - 0.5 * (self.grid / tau_scale) ** 2
        log_weights += np.log(np.sqrt(2 / np.pi) / tau_scale)
        self.components = []
        for i, tau in enumerate(self.grid):
            sd = design.scales.copy()
            sd[-design.random :] = tau
            precision = self.XtX.copy()
            precision.flat[:: len(sd) + 1] += 1 / sd**2
            chol, _ = cho_factor(precision, lower=True, check_finite=False)
            mean = cho_solve((chol, True), self.Xtz, check_finite=False)
            rate = 1 + 0.5 * (self.ztz - self.Xtz @ mean)
            log_weights[i] -= (
                np.log(sd).sum() + np.log(chol.diagonal()).sum() + self.shape * np.log(rate)
            )
            self.components.append(Component(tau, chol, mean, float(rate)))
        # Normalizing terms constant across tau cancel from the mixture weights.
        self.lognorm = logsumexp(log_weights)
        self.weights = np.exp(log_weights - self.lognorm)

    def sample(self, size, rng):
        """Draw quadrature node, residual variance and conditional coefficients in order."""
        indices = rng.choice(len(self.grid), size=size, p=self.weights)
        beta = np.zeros((size, len(self.Xtz)))
        sigma2 = np.empty(size)
        for i in np.unique(indices):
            where = np.flatnonzero(indices == i)
            part = self.components[i]
            sig = part.rate / rng.gamma(self.shape, 1, len(where))
            noise = rng.standard_normal((len(self.Xtz), len(where)))
            noise = solve_triangular(part.chol.T, noise, lower=False, check_finite=False)
            beta[where] = part.mean + noise.T * np.sqrt(sig)[:, None]
            sigma2[where] = sig
        return beta, sigma2, self.grid[indices]
