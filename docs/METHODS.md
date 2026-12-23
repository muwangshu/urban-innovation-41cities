# Statistical implementation

This note links the code to Section 3.3 of the manuscript. The order of labels is K (knowledge production), S (business incubation), R (technological R&D) and A (industrial application). Each pair is stored once, as the left label minus the right label. Computations use double precision except for the three distance comparisons described below.

## Ranks and common support

`src/inputs.py` computes average ranks for ties across all valid blocks in a city before selecting hotspots or land uses. The transformation uses `q = (rank − 0.5) / n_valid`, percentile `100q` and normal score `Φ⁻¹(q)`. The percentile and normal-score calls retain the original order of floating-point operations. Distance ranks increase away from a public centre.

For each outcome, `src/analysis.py` starts with valid hotspots with positive area in the three selected land uses. For every pair a,b the code retains rows with exactly one of a and b, including those with other active labels. It then requires at least three such blocks per side in a city × predominant-land-use cell. The six eligible cell sets are combined. **All valid hotspots in the union** contribute to the fit. Only the pair's own eligible, exclusive blocks contribute to that pair's counterfactual mean. Row counts for the six comparisons can overlap.

## Model, priors and integration

`src/posterior.py` implements equations (1)–(6). Each row of the design matrix contains one cell intercept, the four cell-centred stage predictors, cell-centred natural log area, eight land-use contrast terms and four city slopes per fitted city. The design holds the means from the observed fit fixed during both counterfactuals.

To preserve the original random stream, the first two stage columns use `(K−R)/√2` and `(K+R−1)/√2`, followed by S and A. Cell centring cancels the constant. Orthogonality preserves the common spherical Gaussian slope priors. The two land-use contrast columns are `(1,−1,0)/√2` and `(1,1,−2)/√6` for residential, commercial-service and industrial land respectively. The columns are orthonormal and sum to zero.

For residual standard deviation σ, prior standard deviations are 3σ for cell intercepts, σ for the global stage and area coefficients, 0.5σ for land-use contrasts and τσ for city deviations. The residual variance has an inverse-gamma prior with shape 2 and scale 1. The prior for τ is half-normal with scale 0.5.

Let D be diagonal with the squared prior standard-deviation multipliers relative to σ. For each quadrature node τ, the conditional posterior uses

- `P = XᵀX + D⁻¹` and `m = P⁻¹Xᵀz`
- `a = 2 + n/2` and `b = 1 + (zᵀz − zᵀXm)/2`
- `σ² | z,τ ~ InvGamma(a,b)` and `θ | z,τ,σ² ~ N(m, σ²P⁻¹)`.

The marginal weight is proportional to the Gauss–Legendre integration weight multiplied by the half-normal prior density, `|D|⁻¹ᐟ² |P|⁻¹ᐟ² b⁻ᵃ`. A Cholesky factorization and log-sum-exp normalization stabilize the computation. The 80 nodes span [0,4], i.e. eight prior scales. The conditional Gaussian and inverse-gamma integrations are analytic. The marginal integral over τ uses numerical quadrature. Direct draws from the quadrature mixture retain finite sampling uncertainty, with no Markov chain or burn-in. `check_quadrature.py` compares the mean of τ at 80 and 160 nodes.

## Reproducible sampling

Each outcome starts an independent NumPy `default_rng` stream (PCG64 in the tested environment). Within a fit, pairs share an initial set of draws. Posterior draws are grouped by quadrature node when sampling the variance and coefficient vectors. Counterfactual matrix products are computed in batches of 256.

| Outcome key | Seed | Base draws | Extended contrast and final draws |
| --- | ---: | ---: | --- |
| firm | 251119 | 65,536 | — |
| far | 251219 | 65,536 | S−R, 262,144 |
| mix | 251319 | 65,536 | — |
| metro | 251419 | 65,536 | R−A, 262,144 |
| shops_div | 251519 | 65,536 | — |
| dist | 342117 | 32,768 | — |

Each extension adds six consecutive batches of 32,768 to the base draws in that outcome's random stream. The extension schedule is inherited from the original analysis. The distances S−R, S−A and R−A for the **distance-to-centre outcome** preserve the original float32 storage of block differences and draw-level results. Block means accumulate in float64. Demo uses 1,024 draws per outcome and six additional batches of 512 for each of the same extended contrasts (4,096 total each). Custom mode uses the full schedule.

## Contrasts and hierarchy

Equations (7) and (8) assign each eligible block the focal pair (1,0), then (0,1), keeping non-focal labels, cell and log area fixed. For each draw and each assignment, the expected percentile is `100 Φ(η/√(1+σ²))`. The mean of the left-minus-right differences gives one block-weighted draw. Report the 0.025, 0.5 and 0.975 quantiles using NumPy's default linear interpolation. Intervals are pointwise. A dot in Fig. 4 indicates a lower bound above zero or an upper bound below zero, assessed before rounding. In the transposed cell the interval is [−upper, −lower].

The clustering step computes each distance as the square root of the mean squared posterior median difference across the six indicators. The six unrounded distances in K−S, K−R, K−A, S−R, S−A, R−A order feed SciPy average linkage (UPGMA). The hierarchy is a summary of the six median comparisons per pair. Its branch heights are point estimates. Different contrasts can have different common-support sets.

## Graphical summaries

Fig. 2c pools blocks. Fig. 2d gives a city one vote and plots the median across eligible city-specific differences. Values within 10⁻⁹ percentile points of zero are counted as tied. The swarm displaces points vertically only. Fig. 3 uses a Gaussian kernel with a bandwidth factor of 0.18 times the sample standard deviation, evaluated at 100 equally spaced values between each group's observed minimum and maximum. Each violin is rescaled to its own maximum width. The white median and quartile bars come directly from the ranks. This provides display data for all 24 distributions.
