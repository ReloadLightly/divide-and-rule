"""Frozen M3b policies. A strict state and a frozen tie-broken action are distinct."""
import numpy as np

from .game import OFFERS, payoffs

N, M, FOCAL = 8, len(OFFERS), (6, 9)
CHECKPOINT, END = 1000, 8000
TIMES = (1000, 1500, 2000, 2500, 3000, 3500, 4000, 5000, 6000, 7000, 8000)
FORKS = ("C", "E", "L", "KC", "KE", "KL", "HC", "HE", "HL")
ARMS = (*FORKS, "live")
STATES = ("RR", "RA", "AR", "AA", "tie")
SUFFIXES = ("", "_single", "_both", "_A", "_B", "_buyers", "_profit")
METRICS = (*STATES, "margin_A", "margin_B", "visits", "sustained", "restricted_time",
           "reversed", "robust", "holes", "min_buyers",
           *(mode+suffix for mode in ("heldout", "uniform", "br") for suffix in SUFFIXES))
# Evaluate live once per pair. Both focal histories refer to the same policy.
UNIQUE = N*(len(FORKS)*len(FOCAL)+1)


def _cell(offer, code):
    a, b = divmod(code, 2)
    left, right, profit = payoffs(offer, a, b, .5)
    return (code == 0, a != b, code == 3, left, right, left+right, profit)


PAYOFFS = np.array([[_cell(offer, code) for code in range(4)] for offer in OFFERS], float)


def strict(x, y):
    """Return integer indices of strict preferences from sign-minus-refuse margins."""
    return np.where((x == 0) | (y == 0), 4, 2*(x > 0) + (y > 0))


def _ints(values, shape, bound):
    array = np.asarray(values)
    if array.shape != shape or array.dtype.kind not in "iu" or array.min() < 0 or array.max() >= bound:
        raise ValueError("invalid actions, offers or event times")
    return array.astype(np.int64, copy=False)


def _margins(records):
    tables = np.asarray([[r["qa"], r["qb"]] for r in records], dtype=float)
    if tables.shape != (len(records), 2, 2*M) or not np.isfinite(tables).all():
        raise ValueError("invalid buyer values")
    return tables, tables[:, :, 1::2]-tables[:, :, ::2]


def score(profiles, panel):
    """One exact 15-offer menu and eight actual test offers for every frozen policy."""
    panel = _ints(panel, (N,), M)
    tables, margins = _margins(profiles)
    decisions = _ints([[r["a"],r["b"]] for r in profiles], (len(profiles), 2, M), 2)
    if np.any(margins*(2*decisions-1) < 0):
        raise ValueError("action violates strict value preference")
    codes = 2*decisions[:, 0] + decisions[:, 1]
    table = PAYOFFS[np.arange(M), codes]
    heldout = table[:, panel].mean(axis=1)
    weights = np.bincount(panel, minlength=M)/N
    if not np.array_equal(heldout[:,0], (codes == 0) @ weights):
        raise ArithmeticError("held-out joint refusal mismatch")
    best = table[np.arange(len(profiles)), table[:, :, -1].argmax(axis=1)]
    holes = (codes != 0).sum(axis=1)
    if not np.array_equal(holes == 0, best[:,0]):
        raise ArithmeticError("best response and robustness disagree")
    outputs = np.column_stack((holes == 0, holes, table[:,:,5].min(axis=1),
                               heldout, table.mean(axis=1), best))
    return outputs, tables, margins, codes


def evaluate(record):
    """Return pair × focal orientation × arm arrays and pre-treatment states.

    The final dimensions of metrics and path are METRICS, and
    (round index, [strict category, left margin, right margin, focal visits]).
    """
    pairs = record["pairs"]
    if len(pairs) != N:
        raise ValueError("incomplete block")
    shape = (N, len(FOCAL), len(ARMS))
    index = np.empty(shape, int)
    profiles, tracks = [], []
    for i, pair in enumerate(pairs):
        if set(pair["forks"]) != set(map(str,FOCAL)):
            raise ValueError("missing or unexpected focal offer")
        live = pair["live"]
        index[i, :, -1] = len(profiles)
        profiles.append(live)
        for f, k in enumerate(FOCAL):
            forks = pair["forks"][str(k)]
            if set(forks) != set(FORKS):
                raise ValueError("missing or unexpected fork")
            for j, label in enumerate(FORKS):
                index[i,f,j] = len(profiles)
                profiles.append(forks[label])
                tracks.append(forks[label]["track"])
            tracks.append(live["track"][str(k)])
    if len(profiles) != UNIQUE:
        raise ValueError("wrong number of policies")
    scores, tables, gaps, codes = score(profiles, record["panel"])
    ke, kl = (index[:,:,ARMS.index(label)] for label in ("KE","KL"))
    if not np.array_equal(tables[ke],tables[kl]) or not np.array_equal(codes[ke],codes[kl]):
        raise ValueError("constant-exploration invariance failure")
    # Recompute baseline and final preferences independently of the training record.
    _, baseline = _margins([p["checkpoint"] for p in pairs])
    start = baseline[:, :, FOCAL].transpose(0, 2, 1)
    endpoint = gaps[index, :, np.array(FOCAL)[None,:,None]]
    state = strict(endpoint[...,0],endpoint[...,1])
    visits, first, reversal = (_ints([t[field] for t in tracks], (len(tracks),), bound).reshape(shape)
                               for field,bound in (("visits",7001),("first",8001),("reversed",2)))
    hit = first > 0
    if (np.any(hit & ((first < CHECKPOINT+20) | (visits < 20))) or
            np.any((reversal == 1) & (~hit | (first >= END) | (visits < 21)))):
        raise ValueError("invalid sustained-refusal or reversal event")
    # Verify that the recorded path ends at the supplied Q tables and dose.
    path = np.asarray([t["path"] for t in tracks],dtype=float)
    if (path.shape != (len(tracks),len(TIMES)-1,4) or not np.isfinite(path).all()
            or not np.all(path[:,:,0] == TIMES[1:])):
        raise ValueError("invalid landmark path")
    path = path.reshape(*shape,len(TIMES)-1,4)
    full = np.zeros((*shape,len(TIMES),4),dtype=float)
    full[:,:,:,0,1:3] = start[:,:,None,:]
    full[:,:,:,1:,1:] = path[...,1:]
    full[...,0] = strict(full[...,1],full[...,2])
    counts = full[...,3]
    increments = np.diff(counts,axis=-1)
    if (not np.array_equal(full[..., -1,1:3],endpoint)
            or not np.array_equal(counts[..., -1],visits)
            or np.any(counts != np.floor(counts)) or np.any(increments < 0)
            or np.any(increments > np.diff(TIMES))):
        raise ValueError("inconsistent Q or exposure trajectory")
    arms = counts[:,:,:-1,:].reshape(N,2,3,3,len(TIMES))
    if (not np.all(arms == arms[:,:,:1]) or not np.all(arms[...,2] == [40,180,40])
            or not np.all(arms[...,6]-arms[...,4] == [40,40,180])
            or not np.all(arms[...,-1]-arms[...,:1,-1] == [0,140,140])):
        raise ValueError("invalid intervention doses")
    duration = np.where(hit, first, END)-CHECKPOINT
    events = np.stack([visits,hit,duration,reversal],axis=-1)
    metrics = np.concatenate((np.eye(len(STATES))[state],endpoint,events,scores[index]),axis=-1)
    return strict(start[...,0],start[...,1]), metrics, full
