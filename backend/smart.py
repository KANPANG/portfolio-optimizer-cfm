"""Monthly reviews with commission-aware, constrained partial trades."""

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp


def review(current, target, fee, q, symbols, sectors):
    nav = float(current.sum())
    old = current / nav
    n = len(old)
    groups = {
        s: np.array([sectors[t] == s for t in symbols], float)
        for s in sorted(set(sectors.values()))
    }

    def breaches(w):
        return [str(t) for t, v in zip(symbols, w) if v > q.max_weight + 1e-7] + [
            s for s, g in groups.items() if g @ w > q.max_sector_weight + 1e-7
        ]

    drift = float(abs(target - old).max())
    alerts = breaches(old)

    def skip(reason):
        return (
            current.copy(),
            np.zeros(n),
            0,
            dict(reason=reason, drift=drift, alerts=alerts, remaining=alerts),
        )

    if not alerts and (drift < q.drift_threshold or drift < 1e-9):
        return skip("Within the drift band and exposure caps.")
    if fee * 2 >= nav or q.min_trade > nav:
        return skip("Insufficient capital for a funded trade pair.")

    # Each variable is scaled by pre-trade NAV. Buy/sell flags incur one fee each.
    # Net capital is affine in the order count, so weights and turnover limits
    # can be imposed exactly without guessing the number of orders.
    x, buy, sell, held, error, move = np.split(np.eye(6 * n), 6)
    flags = buy + sell
    commission = fee / nav * flags.sum(axis=0)
    rows = []
    lower = []
    upper = []

    def constrain(row, lo=-np.inf, hi=np.inf):
        rows.append(row)
        lower.append(lo)
        upper.append(hi)

    constrain(x.sum(axis=0) + commission, 1, 1)
    constrain(commission, hi=1 - 1e-6)
    constrain(held.sum(axis=0), q.min_holdings, q.max_holdings)
    constrain(
        move.sum(axis=0) + 2 * q.turnover_limit * commission, hi=2 * q.turnover_limit
    )
    for group in groups.values():
        constrain(group @ x + q.max_sector_weight * commission, hi=q.max_sector_weight)
    minimum = max(q.min_trade, 0.01) / nav
    for i, (a, t) in enumerate(zip(old, target)):
        constrain(flags[i], hi=1)
        constrain(x[i] - buy[i] + minimum * sell[i], hi=a)
        constrain(x[i] + sell[i] - minimum * buy[i], lo=a)
        constrain(x[i] - held[i], hi=0)
        constrain(x[i] + q.max_weight * commission, hi=q.max_weight)
        constrain(x[i] + q.min_weight * commission - held[i], lo=q.min_weight - 1)
        for scale, aux in ((a, move), (t, error)):
            diff = x[i] + scale * commission
            constrain(diff - aux[i], hi=scale)
            constrain(diff + aux[i], lo=scale)
    objective = (
        error.sum(axis=0) / 2 + q.fee_penalty * commission + 1e-8 * flags.sum(axis=0)
    )
    result = milp(
        objective,
        integrality=np.repeat([0, 1, 1, 1, 0, 0], n),
        bounds=Bounds(0, 1),
        constraints=LinearConstraint(rows, lower, upper),
        options={"node_limit": 250, "mip_rel_gap": 0.0001},
    )
    if not result.success:
        return skip(
            "No feasible trade under the current limits."
            if result.status == 2
            else "Solver did not confirm an optimum. No orders placed."
        )
    after = result.x[:n] * nav
    traded = np.rint(flags @ result.x).astype(bool)
    after[~traded] = current[~traded]
    after[np.rint(held @ result.x) == 0] = 0
    if not traded.any():
        return skip("No trade improved the fee-adjusted objective.")
    cost = fee * int(traded.sum())
    if not np.any(after[traded] > 0):
        return skip("No funded purchase available.")
    # Reconcile solver tolerances on the largest traded position.
    after[np.argmax(after * traded)] += nav - cost - after.sum()
    delta = after - current
    new = after / (nav - cost)
    if (
        np.any(after < 0)
        or abs(after.sum() + cost - nav) > 1e-6
        or np.any(abs(delta[traded]) < max(q.min_trade, 0.01) - 1e-6)
        or np.any(abs(delta[~traded]) > 1e-7)
        or not q.min_holdings <= np.count_nonzero(after) <= q.max_holdings
        or np.any(new[new > 0] < q.min_weight - 1e-7)
        or breaches(new)
        or abs(new - old).sum() / 2 > q.turnover_limit + 1e-7
    ):
        return skip("Order verification failed. No orders placed.")
    return (
        after,
        delta,
        cost,
        dict(
            reason=(
                "Exposure cap exceeded."
                if alerts
                else "Target drift reached the threshold."
            ),
            drift=drift,
            alerts=alerts,
            remaining=[],
        ),
    )
