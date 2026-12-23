# Audit at the start of the campaign

On 23 December 2026 the clean local and remote main branch pointed to
[4c44a23](https://github.com/ReloadLightly/divide-and-rule/tree/4c44a23d34fe84768e21f3c9dea85df39cd0706b).
There was one branch, five annotated tags, and existing [M3](https://github.com/ReloadLightly/divide-and-rule/releases/tag/m3-v1.0)
and [M3b](https://github.com/ReloadLightly/divide-and-rule/releases/tag/m3b-v1.0) releases.
The six commits after the supplied starting reference added the M3 retrospective and
an entire prospective study of repeated exposure. We retained them. No historical
lock or archive needed repair. The repository uses WSL Ubuntu 22.04, CPython
3.10.12 in the existing virtual environment, Node 24.20.0 and pinned NumPy 1.26.4.
Four physical cores, eight logical CPUs, 3.7 GiB memory and 869 GiB free disk
favored bounded workers and streaming archives. Remote access required network
permission. TeX was absent, so Ubuntu TeX Live packages were extracted locally.

## Replication record

All the following commands exited successfully on the starting numerical files.

```bash
make test verify h3-verify m3-verify m3-check-viewer
make m3b-verify m3b-audit m3b-check-viewer WORKERS=3
.venv/bin/python scripts/lab_baseline.py
```

* 84 pre-existing tests passed. Node reproduced the reference outputs byte for byte. Python matched all 22 historical aggregate cells. The M1 hashes passed. M1 compares whole trios and shows that fresh suppliers can discover weaknesses in frozen pairs.
* M2 checked 43 release hashes, 800 paired blocks, 511 series and 56 direct bootstrap intervals. Standard rotation reduced held-out refusal by 4.8965 points. High exploration changed all three agents, so attenuation cannot be assigned to buyer exploration alone.
* M3 checked 63 hashes, 800 blocks, 1,674 series and 75 intervals. The JavaScript reconstruction matched 102.4 million offers and the terminal Q values and decisions. The extra [integer recount](../../scripts/lab_baseline.py) checks every panel cell against the menu and each of the 15 offer rows. Fixed live, rotating live, fixed replay and rotating replay had 33,850, 31,311, 31,549 and 31,282 refusals per 51,200. The live and replay contrasts are −4.9590 and −0.5215 points. Their difference is −4.4375 points. The live advantage is +4.4941 under fixed assignment and +0.0566 under rotation. The interaction contributions in counts are −72 at 650/650, −884 at 650/800 and −807 at 800/650. Rare panel selection masks large changes at 650/650. This arithmetic does not allocate causes.
* M3b's deep Python audit and table checks passed, as did the bytewise reconstruction of 6,400 pairs, 38,400 schedule digests and 115,200 branches. The primary change is 1,153/4,401, or 26.20 points. Moving the added encounters earlier at equal exposure gave +24.36 points. With a constant exploration probability the matched histories were exactly invariant at equal counts.

## Question left by the audit

M3b starts with buyers who already prefer to sign and removes the supplier's response.
It cannot show what crediting a supplier for successful transactions does during
formation. A trial at the very first offer has no prior preference or endogenous
selection into a particular supplier history. This also costs external validity.
The initial tie and zero supplier table are distinctive experimental conditions.
A later-state experiment should follow if that distinction is consequential.
