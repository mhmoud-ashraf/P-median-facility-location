# From facility decisions to Benders cuts

[Return to the benchmark](README.md) · [Direct model](GurobiSolver.py) · [Decomposition](Benders.py)

## Decisions and costs

Choose sites and install capacity before demand is known. Once scenario $k$ occurs, each customer can split its demand across the open facilities. Every customer can reach every site.

| Symbol | Meaning |
| --- | --- |
| $i \in I$, $j \in J$, $k \in \Omega$ | Customer, candidate site, demand scenario |
| $P$, $C$ | Maximum number of sites and capacity per site |
| $f_j$, $g_j$ | Opening cost and cost per unit of capacity |
| $\ell_{ij}$ | Service cost per unit delivered to customer $i$ from site $j$ |
| $d_{ik}$, $p_k$ | Positive demand and scenario probability |
| $y_j$, $w_j$ | Binary opening decision and installed capacity |
| $x_{ijk}$ | Fraction of demand served by site $j$ in scenario $k$ |

## Direct formulation

The objective combines the first-stage investment and probability-weighted service cost.

$$
\min \quad \sum_j (f_j y_j + g_j w_j)
+ \sum_k p_k \sum_{i,j} \ell_{ij} d_{ik} x_{ijk}
$$

$$
\begin{aligned}
\sum_j y_j &\le P & &\\
0 \le w_j &\le C y_j & &\forall j\\
\sum_j x_{ijk} &= 1 & &\forall i,k\\
\sum_i d_{ik} x_{ijk} &\le w_j & &\forall j,k\\
0 \le x_{ijk} &\le y_j & &\forall i,j,k\\
y_j &\in \{0,1\} & &\forall j
\end{aligned}
$$

The facility limit permits fewer than $P$ sites. Capacity must cover each possible scenario separately because the scenarios are mutually exclusive.

## Why the master can guarantee feasibility

The master retains the site and capacity decisions and imposes

$$
\sum_j w_j \ge \max_{k \in \Omega}\sum_i d_{ik}.
$$

To see why this works, let $W=\sum_j w_j$. Route the fraction $w_j/W$ of every customer's demand to site $j$. These fractions sum to one, closed sites receive zero, and the load at each site is at most its capacity. This construction needs both splittable demand and unrestricted customer-to-site connections. With forbidden routes or indivisible assignments, total capacity alone may be insufficient.

## Scenario LP and its dual

For a fixed capacity vector $\bar w$, define the delivered quantity $z_{ij}=d_{ik}x_{ijk}$. The scenario index is suppressed on the flows. The implementation stores these variables as **flow** in units of demand.

$$
\begin{aligned}
Q_k(\bar w) = \min_{z \ge 0} \quad &\sum_{i,j}\ell_{ij}z_{ij}\\
\text{subject to}\quad &\sum_j z_{ij}=d_{ik} &&\forall i\\
&\sum_i z_{ij}\le \bar w_j &&\forall j
\end{aligned}
$$

Closed sites have zero capacity. Since demand is positive, each assignment fraction can be recovered by dividing flow by demand. The LP reuses its constraint matrix and updates only the capacity right-hand sides between iterations.

Let $\alpha_{ik}$ be the unrestricted dual of a demand equality and $\beta_{jk}\le 0$ the dual of a capacity inequality. Dual feasibility requires $\alpha_{ik}+\beta_{jk}\le\ell_{ij}$. An optimal dual solution at iteration $t$ defines an affine lower bound

$$
L_k^t(w)=\sum_i d_{ik}\alpha_{ik}^t+\sum_j w_j\beta_{jk}^t \le Q_k(w).
$$

Strong duality gives equality at the generating capacity vector. The solver checks this equality before using the cut. A negative capacity multiplier indicates how additional capacity can lower service cost locally.

## Two master formulations

Both variants start with nonnegative service-cost estimates because all service costs are nonnegative.

| Strategy | Term added to the investment objective | Cut at iteration $t$ |
| --- | --- | --- |
| [Single-cut](SingleBenders.py) | $\eta$ | $\eta \ge \sum_k p_k L_k^t(w)$ |
| [Multi-cut](MultiBenders.py) | $\sum_k p_k \eta_k$ | $\eta_k \ge L_k^t(w)$ for each violated scenario |

The multi-cut master can use a strong cut from one iteration for one scenario and a different iteration for another. Single-cut stores only their weighted aggregate at each iteration. The extra flexibility can reduce iterations at the expense of more constraints.

## Bounds and stopping

Each iteration solves the master and evaluates every scenario at its proposed capacity vector. The best master bound gives a lower bound. The smallest investment plus actual expected service cost seen so far gives a feasible upper bound. The stopping test is

$$
UB-LB \le \max\{10^{-6},\,\tau |UB|\}.
$$

For example, on the 100-scenario course case, multi-cut reaches $LB=204.57$ and $UB=205.235$ at iteration 3. The gap is about 0.324%, which meets the course tolerance. One more iteration closes both bounds at 205.07.

The solver returns the best feasible plan, which can come from an earlier iteration. Use the returned upper bound for its cost and the recorded lower bound for the global certificate. The master objective alone may still underestimate actual service cost.
