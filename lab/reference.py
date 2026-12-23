"""Scalar CPython verification. No import from the production implementation."""
from hashlib import sha256
from random import Random
import struct

AMOUNTS = (100, 650, 800, 1100)
MENU = [(x, y) for x in AMOUNTS for y in AMOUNTS if x+y <= 1950]
EPS = [.02+(.60-.02)*(1-t/8000) for t in range(8000)]
REWARDS = [[((p/2, 1950-p) if p else (1000, 0)) for p in [0, y, x, x+y]]
           for x, y in MENU]


def check(test, msg):
    if not test:
        raise ValueError(msg)


def digest(x, y, s):
    return sha256(struct.pack("<75d", *x, *y, *s)).hexdigest()


def original(seed):
    x, y, s = [0.]*30, [0.]*30, [0.]*15
    l, r, seller = [Random(seed+j).random for j in range(3)]

    def choose(e):
        if seller() < e:
            return int(seller()*15)
        h, count = 0, 1
        for j, val in enumerate(s[1:], 1):
            if val > s[h]:
                h, count = j, 1
            elif val == s[h]:
                count += 1
                if seller() < 1/count:
                    h = j
        return h

    def action(draw, q, j, e):
        if draw() < e or q[j] == q[j+1]:
            return int(draw() < .5)
        return int(q[j] < q[j+1])

    for e in EPS:
        k = choose(e)
        a, b = action(l, x, k*2, e), action(r, y, k*2, e)
        reward, p = REWARDS[k][a*2+b]
        x[k*2+a] += .08*(reward-x[k*2+a])
        y[k*2+b] += .08*(reward-y[k*2+b])
        s[k] += .08*(p-s[k])
    policy = "".join(str(action(l, x, j, 0)*2+action(r, y, j, 0)) for j in range(0, 30, 2))
    return dict(choice=choose(0), policy=policy, digest=digest(x, y, s))


def column(seed, n):
    f = Random(seed).random
    return [f() for _ in range(n)]


def bank(seed, limits):
    buyers = [[column(seed+4*k+d, n) for d in range(4)] for k, n in enumerate(limits)]
    return buyers, [column(seed+60+j, 8001) for j in range(16)], [
        column(seed+76+j, 15) for j in range(2)]


def supplier(s, z, t, e):
    if z[0][t] < e:
        return int(15*z[1][t])
    best = max(s)
    k = s.index(best)
    if s.count(best) == 1:
        return k
    n = 1
    for j in range(k+1, 15):
        if s[j] == best:
            n += 1
            if z[j+1][t] < 1/n:
                k = j
    return k


def freeze(x, y, u):
    def bit(q, v, k):
        if q[2*k] == q[2*k+1]:
            return int(v[k] < .5)
        return int(q[2*k+1] > q[2*k])
    return "".join(str(2*bit(x, u[0], k)+bit(y, u[1], k)) for k in range(15))


def preference(v):
    a, b, c, d = v[:4]
    if a == b or c == d:
        return -1
    return 2*(a < b)+(c < d)


def menu(policy, panel):
    money = [REWARDS[k][int(a)][1] for k, a in enumerate(policy)]
    cross = [money[k] for k in panel]
    return dict(panel=cross.count(0)/len(cross), panelProfit=sum(cross)/len(cross),
                uniform=sum(x == "0" for x in policy)/15, robust=int(set(policy) == {"0"}),
                worst=max(money))
