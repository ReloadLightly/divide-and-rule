"""One market. No learning, randomness or dependencies outside the standard library."""

from collections.abc import Mapping
from numbers import Integral

BUDGET = 1950
OUTSIDE = 1000
AMOUNTS = (100, 650, 800, 1100)
OFFERS = tuple((x, y) for x in AMOUNTS for y in AMOUNTS if x + y <= BUDGET)
BUYERS = ("buyer_0", "buyer_1")
SUPPLIER = "supplier_0"
AGENTS = (*BUYERS, SUPPLIER)
STAGES = ("agreement", "offer", "acceptance", "terminal")


def payoffs(offer, a, b, share):
    """Return (buyer_0, buyer_1, supplier_0) at the *effective* transfer rate.

    Use Fraction for exact analysis, float for the JavaScript arithmetic order.
    """
    if offer not in OFFERS or a not in (0, 1) or b not in (0, 1):
        raise ValueError("invalid deal or acceptance decision")
    if not 0 <= share <= 0.5:
        raise ValueError("share must be in [0, 0.5]")
    if not (a or b):
        return OUTSIDE, OUTSIDE, 0
    x, y = offer
    paid_a, paid_b = x * a, y * b
    return (
        (1 - share) * paid_a + share * paid_b,
        (1 - share) * paid_b + share * paid_a,
        BUDGET - paid_a - paid_b,
    )


class Game:
    """Pass all current actors' decisions together to step, once per stage.

    An agreement can be active at zero transfers. At the agreement stage
    neither its outcome nor an offer has been observed yet.
    """

    def __init__(self, share=0, regime="required"):
        if regime not in ("none", "required", "optional"):
            raise ValueError("unknown sharing regime")
        if not 0 <= share <= 0.5 or (regime == "none" and share != 0):
            raise ValueError("incompatible transfer rate")
        self.share = share
        self.regime = regime
        self.stage = "agreement" if regime == "optional" else "offer"
        self.active = None if regime == "optional" else regime == "required"
        self.offer = None
        self.rewards = dict.fromkeys(AGENTS, 0)

    @property
    def actors(self):
        if self.stage == "terminal":
            return ()
        return (SUPPLIER,) if self.stage == "offer" else BUYERS

    def observe(self):
        """Public information in addition to the fixed game configuration."""
        return self.stage, self.active, self.offer

    def step(self, actions: Mapping[str, int]):
        """Advance one stage. Buyers use 0/1, the supplier indexes OFFERS."""
        if not self.actors:
            raise RuntimeError("market already closed")
        if set(actions) != set(self.actors):
            raise ValueError(f"expected decisions from {self.actors}")
        limit = len(OFFERS) if self.stage == "offer" else 2
        if any(not isinstance(v, Integral) or not 0 <= v < limit for v in actions.values()):
            raise ValueError("action out of range")
        if self.stage == "offer":
            self.offer = OFFERS[actions[SUPPLIER]]
            self.stage = "acceptance"
        elif self.stage == "agreement":
            self.active = all(actions.values())
            self.stage = "offer"
        else:
            a, b = (int(actions[buyer]) for buyer in BUYERS)
            outcome = payoffs(self.offer, a, b, self.share if self.active else 0)
            self.rewards = dict(zip(AGENTS, outcome))
            self.stage = "terminal"
