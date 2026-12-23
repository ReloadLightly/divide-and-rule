# M3b · When can the timing of a repeated offer matter?

A supplier who observes a sale may return with the same deal. A later sale might reflect a vulnerability that was already there. Alternatively, repeated offers give both buyers opportunities to change which action they prefer. M3b fixes their learned state, then varies the schedule of offers independently of subsequent sales. Its main question concerns buyers **already inclined to sign**.

## Two distinct clocks

In the [equal-sharing game](game_theory.md), both buyers receive 1,000 for joint refusal and 725 for joint signing at either focal orientation of 650/800. If one signs, both receive half the signer's offer. A buyer facing a certain refusal wants to refuse. A buyer facing a certain signature wants to sign. Joint signing (AA) and joint refusal (RR) are both strict equilibria, with RR better for each buyer and risk dominant. During learning, AA and RR label the buyers' **strict greedy preferences**, which exploratory actions can contradict. An asymmetric preference or a tied value can occur between the two equilibria.

The [buyer update](../divide_rule/learning.py#L25-L46) uses the reward from the completed market. For buyer $i$, ordered offer $k$, and action $a$ selected on that visit, it is

$$
Q_i(k,a)\leftarrow Q_i(k,a)+0.08\,[r_i-Q_i(k,a)].
$$

All other entries stay unchanged. After $m$ updates of this particular entry following the checkpoint, the exact-arithmetic identity is

$$
Q_m=0.92^m Q_0+0.08\sum_{j=1}^m 0.92^{m-j}r_j .
$$

Here $Q_0$ is the checkpoint value. The initial weight halves after about 8.31 **updates of the same action at the same offer**. A thousand markets at other offers leave that weight unchanged. By contrast, exploration falls with **all** markets. For one-based round $t$ the original schedule is

$$
\epsilon_t=0.02+(0.60-0.02)\left(1-\frac{t-1}{8000}\right).
$$

Thus two equally frequent deals may provide very different opportunities to try the less favored action.

### Why can a pair leave AA?

Suppose both buyers currently prefer signing. Each refuses with probability $e=\epsilon_t/2$ through exploration, so the probability of observing joint refusal on this visit is $e^2$. At rounds 1,001 and 3,001 it is about 6.96% and 3.66%, respectively, **conditional on both still preferring to sign**. This probability concerns a single experience. It is not a probability of permanent escape.

For a buyer offered $x$ whose partner receives offer $y$, the expected reward conditional on each chosen action at this instant is

$$
\mu_A=x/2+(1-e)y/2,\qquad \mu_R=1000e+(1-e)y/2.
$$

The immediate advantage of signing, $x/2-1000e$, is positive for either focal buyer throughout the standard schedule while the partner strictly prefers signing. Yet the expected change in the estimated margin $M=Q(A)-Q(R)$ at a visit in strict AA is

$$
\mathbb E[\Delta M\mid Q,k,t]
=0.08\left[(1-e)(\mu_A-Q(A))-e(\mu_R-Q(R))\right].
$$

This drift depends on both current estimates. A joint refusal can raise both refusal values. A unilateral signature can depress the signer's estimate if it had anticipated joint signing. Repeated joint signing can instead reinforce signing. Once a buyer switches preference, the partner's reward distribution changes too. The payoff advantage in one visit therefore leaves the sign of the finite-horizon repetition effect open.

## Why the constant-exploration control must match exactly

**Claim.** Start two branches from the same pair of tables. Use exogenous offer histories with identical numbers of presentations of each ordered offer, a common constant exploration probability after the fork, constant gain, identical reward and update rules, and matched draws for each buyer at each within-offer visit. The entire terminal buyer Q tables agree even if the histories order the offers differently.

**Proof.** Fix one offer $k$. Let $S_k(n)$ contain both buyers' two action values after its $n$th presentation since the fork. Let $U_{k,n}$ contain the two buyers' independent random inputs for that visit, indexed by block, pair, buyer, ordered offer, within-offer visit and draw purpose. Both branches use the same keys. Variables associated with exploration and a random action or tie are indexed explicitly so skipping a draw cannot shift the inputs on another visit.

1. $S_k(0)$ agrees by construction. Markets at other offers never modify these four entries.
2. If the entries agree before visit $n$, the same constant exploration threshold and the same draws yield the same two simultaneous actions. Both rewards are deterministic given those actions and the offer.
3. Both branches apply exactly the same arithmetic to the selected entries. Hence $S_k(n)$ agrees. Induction gives agreement at every common visit index.

Identical counts put both branches at the same last index for every $k$. This proves the claim for all 15 rows. Under identical floating-point operations the equality is bitwise. Strict preferences and ties agree. A randomly tie-broken frozen policy also requires identical tie draws. The undiscounted totals of buyer rewards and implied supplier profit also match because the ordered action pairs agree visit by visit within each offer. Calendar-round trajectories, partial sums and times of switches can differ. In particular, a visit with a given within-offer index can occur at different calendar rounds.

The proof also works for exploration indexed purely by that offer's visit number. It would fail with shared value parameters, forgetting between visits, a global learning-rate schedule, opponent identity as an input, or an ordinary stream that assigns new draws to the same offer following a reordering. Matching seeds alone does not enforce this invariant. Exact equality checks implementation integrity. It implies nothing about the size of a timing effect in other learning models.

### A counterexample with declining exploration

Take a row for 650/800 with $Q(A)=58$ and $Q(R)=0$ for both buyers. One previous joint signature from zero gives these values, since $0.08\times725=58$. Consider schedules differing only in the position of its next visit, swapped with another offer. Use exploration-gate draws near 0.45 for each buyer and random-action draws above 0.5, which select refusal under the binary rule.

| Next visit | Exploration probability | Realized response | Updated values for each buyer | Strict preference |
|---|---:|---|---|---|
| Round 1,001 | 0.5275 | RR | $Q(R)=80,\ Q(A)=58$ | Refuse |
| Round 3,001 | 0.3825 | AA | $Q(R)=0,\ Q(A)=111.36$ | Sign |

Both branches have the same number of visits. With no further visits to this offer the discrepancy persists through freezing. This is a constructed example showing possibility, independent of study outcomes. A reverse construction starts both buyers at $Q(R)=80$, $Q(A)=0$ after a single joint refusal. On two successive visits, use gates near 0.45 and random choices favoring signing. Early visits at rounds 1,001 and 1,002 raise the signing estimates to 111.36. Late visits at 3,001 and 3,002 instead reinforce refusal.

## What the intervention can identify

* **Discovery** means a supplier locates an already exploitable response. A successful sale alone gives little information about how that response arose. The [foundational study](../README.md#foundational-study) tested discovery against frozen buyers.
* **Persistence** means the same vulnerability remains at the endpoint. AA at two checkpoints can conceal intermediate switches.
* **Reversal** in H5 means an initially strict AA row becomes strict RR at the endpoint. A single exploratory refusal cannot establish a change in preferences. Sustained behavior and renewed signing require separate trajectory measurements.
* **Creation** in the RR stratum means an initially strict RR row becomes strict AA. Asymmetric responses, ties and any profitable signature are separate classifications.

The early-versus-control contrast adds 140 presentations in the first window at the expense of presentations of other offers. Under keyed draws and exogenous future inputs, the identities of those displaced offers cannot alter the focal row directly. They can affect full-menu resistance, welfare and performance on the test panel. Early versus late holds the complete count vector fixed. In this model the global exploration clock is the route by which presentation timing can change final rows. A common continuation can still reinforce or undo a difference that arose earlier.

These comparisons concern specified schedules applied to the same checkpoint population. In live learning, prior success can attract further offers and other pairs can influence a rotating supplier. Neither the [M3 replay study](m3_report.md) nor a correlation between visit counts and final refusal identifies the effect of adding presentations. The forks isolate that intervention in the simulator, leaving open whether a supplier would choose those schedules or anticipate the resulting adaptation.

## Primary research and scope

| Research | Connection and boundary |
|---|---|
| H. P. Young (1993), [The Evolution of Conventions](https://ora.ox.ac.uk/objects/uuid%3A61f174fe-a28c-4d33-a8c1-7092887a3ac6), *Econometrica* 61, 57–84 | Best responses to sampled history and occasional mistakes can select conventions over long horizons. M3b uses permanent pairs, recency-weighted individual payoffs and a finite endpoint. A persistent window does not establish stochastic stability. |
| C. Claus and C. Boutilier (1998), [The Dynamics of Reinforcement Learning in Cooperative Multiagent Systems](https://cdn.aaai.org/AAAI/1998/AAAI98-106.pdf), *AAAI* | Their independent and joint-action learners illustrate how exploration and game structure shape coordination. Each buyer here stores only its own two values per deal. |
| L. Panait, K. Tuyls and S. Luke (2008), [Theoretical Advantages of Lenient Learners](https://www.jmlr.org/papers/v9/panait08a.html), *JMLR* 9, 423–457 | Their coordination models connect poor returns after mismatches to attraction toward suboptimal joint behavior. Our update retains all such returns with the same gain. |
| S. Singh et al. (2000), [Convergence Results for Single-Step On-Policy Reinforcement-Learning Algorithms](https://doi.org/10.1023/A:1007678930559), *Machine Learning* 38, 287–308, appendix B.2 | State-visit schedules provide a useful comparison for the two clocks above. A finite horizon, positive exploration floor, fixed gain and adapting partner preclude simply applying their convergence results here. |
| S. Leonardos and G. Piliouras (2022), [Exploration-exploitation in multi-agent learning](https://doi.org/10.1016/j.artint.2021.103653), *Artificial Intelligence*, [author manuscript](https://arxiv.org/abs/2012.03083) | Changing exploration can affect equilibrium selection under smooth Q-learning. Their smooth dynamics differ from our discontinuous greedy rule. The invariance proof above follows from our own row updates. |
| J. N. Foerster et al. (2018), [Learning with Opponent-Learning Awareness](https://arxiv.org/abs/1709.04326), *AAMAS*, and C. Lu et al. (2022), [Model-Free Opponent Shaping](https://proceedings.mlr.press/v162/lu22d.html), *ICML* | One method anticipates opponent parameter updates, the other trains a policy across an opponent's learning history. Here a supplier estimates its own current profits and the intervention schedules cannot react to recipients. A measured response cannot demonstrate deliberate shaping. |
| E. Vinitsky et al. (2020), [Robust Reinforcement Learning using Adversarial Populations](https://arxiv.org/abs/2008.01825), arXiv:2008.01825 | Sampling adversaries varies a controller's training environment. [H3](h3_report.md) changed who learned with whom. M3b varies presentations of two particular deals while keeping each buyer partnership intact. |
| Y. Bengio et al. (2009), [Curriculum Learning](https://icml.cc/2009/papers/119.pdf), *ICML*, and A. Graves et al. (2017), [Automated Curriculum Learning for Neural Networks](https://proceedings.mlr.press/v70/graves17a.html), *ICML* | These studies motivate separating example order from selection frequency. The M3b schedules manipulate when experiences arrive without a difficulty ranking, trained teacher or representation transfer between deals. |
| W. Fedus et al. (2020), [Revisiting Fundamentals of Experience Replay](https://proceedings.mlr.press/v119/fedus20a.html), *ICML* | Replaying saved transitions changes the reuse of prior experience. Every additional M3b presentation instead elicits fresh simultaneous actions and a newly computed payoff. |
| P. Glasserman and D. D. Yao (1992), [Some Guidelines and Guarantees for Common Random Numbers](https://business.columbia.edu/sites/default/files-efs/pubfiles/4261/glasserman_yao_guidelines.pdf), *Management Science* 38, 884–908 | Coupling matched simulations requires careful synchronization. Here common draws give a pathwise control. Their use alone does not guarantee lower variance, so uncertainty is estimated over independent blocks. |
