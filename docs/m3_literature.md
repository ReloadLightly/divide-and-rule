# M3 · What does replay isolate?

## An economic precedent for replaying offers

The closest precedent is in the original exclusion experiment itself. In [Landeo and Spier (2009)](https://doi.org/10.1257/aer.99.5.1850), a computer seller in an exogenous session followed offers from an earlier session with human sellers. The [Penn working manuscript, p. 13, footnote 40](https://www.law.upenn.edu/live/files/1149-spierpdf#page=13) describes matching at the individual buyer level, including the order of offers and rematching of buyers. Participants were told about the computer seller. The [original source audit](source_audit.md) documents the game and differences among versions.

M3 takes the **matched offer path** from that design. Buyer partnerships stay intact, suppliers may rotate and equal sharing is binding. The learners cannot observe the source of an offer. The outcome is the frozen pair's performance against independent suppliers after training. These changes make M3 a computational study of how feedback affects learning. Its estimates cannot establish how people respond to a human or computer seller.

## Why yoke the histories?

In a [yoked control design described by Church](https://www.taylorfrancis.com/chapters/edit/10.4324/9781315808154-29/yoked-control-design-description-yoked-control-design-russell-church), a consequence depends on one participant's response and its timing is copied for a second participant whose response cannot affect it. Here the yoked variable is the **future offer schedule**. Each replay pair still decides simultaneously, earns its own rewards and updates its own values. The two buyers can still affect one another. A recorded sequence retains the effects of all earlier learning by the donor population.

Matching the input cannot ensure equal learning. [Church (1964)](https://doi.org/10.1037/h0042733) raised this concern for heterogeneous subjects. [Kimmel and Terrant](https://link.springer.com/content/pdf/10.3758/BF03209860.pdf) examined when such differences could bias a comparison. Here the algorithms are identical, yet early random choices can yield different propensities to sign. The live schedule can become especially well matched to those early choices. Under rotation it can also reflect other pairs' choices. Keeping a complete donor population and its replay recipients together in the analysis preserves those dependencies.

### A precise distinction between exposure and feedback

Let $U$ contain all buyer random streams in a block and $V$ the supplier and assignment streams. Under matching regime $g$, the realized matrix of chronological offers is $X_g=G_g(U,V)$. For an independent frozen test panel $P$, write $F(X,U,P)$ for the resulting joint rejection rate. Given the offers, the buyers can be simulated without the suppliers. For each round the same offer, buyer tables and random states give the same actions, rewards and next tables. Induction through freezing proves the self-replay identity.

For replay, draw an independent copy $U'$ from the same distribution as $U$. The live-minus-replay difference in regime $g$ targets

$$
L_g = \mathbb{E}\!\left[F(X_g,U,P)-F(X_g,U',P)\right].
$$

The live term uses the joint distribution of the history and its own buyers' randomness. Replay preserves each marginal distribution while breaking their dependence. H4 compares $L_{\mathrm{rotating}}-L_{\mathrm{fixed}}$. The replay rotation effect instead compares the two distributions of histories on the same fresh buyers. It combines timing, frequency, order and any other differences in realized exposure.

This interpretation needs exchangeable buyer streams across live and replay, independence of the test panel, identical dynamics given a path and no hidden inputs. It allows interference among pairs inside a block. It does **not** hold a particular buyer's entire random trajectory and offers fixed while measuring a direct effect of supplier presence. That comparison is mechanically zero under these observations. Even a precise interaction cannot say which buyer changed a later offer, assign intent to a supplier or isolate a single cause of signing. A zero interaction could also mask two similar, nonzero $L_g$ values.

## What the agents can learn

[Claus and Boutilier (1998)](https://cdn.aaai.org/AAAI/1998/AAAI98-106.pdf) distinguish independent estimates from learning values of joint actions and study equilibrium selection under exploration. In the [equal-sharing subgames](game_theory.md) joint refusal and joint signing are both strict equilibria. A buyer that expects its partner to sign gains half its own offer by also signing, even though both would prefer joint refusal. Independent value estimates can sustain either outcome.

For the $n$th update of one action at one offer, zero initialization gives

$$
Q_n=0.08\sum_{j=1}^n 0.92^{n-j}r_j.
$$

Recent rewards on **that action** have more weight. Simultaneously, the probability of exploration depends on the agent's overall round. Two schedules with identical offer counts can therefore give different learning opportunities. Partners keep adapting under replay, so the reward distribution conditional on a buyer action can keep changing. [Foerster et al. (2017)](https://proceedings.mlr.press/v70/foerster17b.html) analyze nonstationarity when independent learners resample old transitions. M3 processes each recorded offer once in order. It never trains from saved donor rewards or a buffer of past transitions.

In [Li et al. (2012), algorithms 1–2](https://proceedings.mlr.press/v26/li12a/li12a.pdf#page=4), evaluating a new bandit policy from uniformly randomized logs can require retaining only events with matching actions because the other rewards are unobserved. Here the simulator specifies every payoff, so every offer is used even when actions differ. The simulator does **not** reveal how a live supplier would have responded to a replay buyer. Treating its historical path as fixed defines the intervention.

## Co-adaptation and opponent shaping

| Research | Mechanism and relevance |
|---|---|
| [Foerster et al. (2018), LOLA, §§4.2–4.4](https://arxiv.org/pdf/1709.04326#page=3) | The learner differentiates through an anticipated opponent update. An opponent model can supply estimated parameters. M3 suppliers see only their own realized reward when updating their chosen offer. |
| [Letcher et al. (2019), Stable Opponent Shaping, §§2.3–3.2](https://www.cs.ox.ac.uk/people/shimon.whiteson/pubs/letchericlr19.pdf#page=3) | In differentiable games a shaping term can displace a fixed point. Their method interpolates between LookAhead and LOLA. Their stability analysis cannot establish convergence of a finite tabular trajectory. |
| [Zhao et al. (2022), Proximal Learning With Opponent-Learning Awareness](https://proceedings.neurips.cc/paper_files/paper/2022/hash/a882dab38011264d2ca8dba3cca9faf1-Abstract.html) | Equivalent opponent behavior can yield different updates under different parameterizations. Their proximal formulation addresses that sensitivity. M3 compares realized offers under one fixed learning rule. |
| [Lu et al. (2022), Model-Free Opponent Shaping, algorithm 1](https://proceedings.mlr.press/v162/lu22d/lu22d.pdf#page=3) | An outer learner can optimize across an opponent's learning history without differentiating through it. M3 lacks both an outer optimization and a forward-looking value target. Feedback can arise through ordinary action selection and reward updates alone. |

**Static implementation checks.** The authors' LOLA release computes [cross-policy gradients and second-order corrections](https://github.com/alshedivat/lola/blob/0e8b13e480d6483007549ddf1f660c2f45460fda/lola/corrections.py#L76-L113). In the M-FOS matrix-game example, [the environment updates the opponent](https://github.com/luchris429/model-free-opponent-shaping/blob/3efb169c39ece7acdaa3f742c5618b7bb11e93d6/src/environments.py#L197-L215) and [the outer PPO loop accumulates rewards across those steps](https://github.com/luchris429/model-free-opponent-shaping/blob/3efb169c39ece7acdaa3f742c5618b7bb11e93d6/src/main_mfos_ppo.py#L67-L87). Our [tabular functions](../divide_rule/learning.py#L25-L53) only select actions and move the visited estimate toward its terminal return. Neither external codebase was run or imported.

## Why test separate opponents?

[Lanctot et al. (2017)](https://proceedings.neurips.cc/paper_files/paper/2017/file/3323fe11e9595c09af38fe67567a9394-Paper.pdf) measure dependence on a specific training partner through cross-play. [Hu et al. (2020)](https://proceedings.mlr.press/v119/hu20a.html) study whether cooperative conventions carry over to new partners. In M3 the two buyers retain each other and face an unfamiliar **adversary**. [Vinitsky et al. (2020)](https://arxiv.org/abs/2008.01825) train robust controllers against a sampled adversary population. Our balanced rotation changes supplier experience too. The [H3 study](h3_report.md) found that several suppliers often finished with the same greedy action. Retaining repeated held-out offers measures performance under the actual supplier distribution. Uniform weighting and a pair-specific best response answer separate questions about the breadth and severity of vulnerabilities.
