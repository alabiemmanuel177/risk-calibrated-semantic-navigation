Anonymous Peer Review

Manuscript: Better Calibration Without Demonstrated Safety Gains: Risk-Calibrated Semantic Navigation Under Distribution Shift
Recommendation: Minor Revision
Review date: 9 September 2026

Summary

This manuscript examines whether improvements in semantic perception calibration, together with an explicit penalty for predictive disagreement, translate into measurable improvements in closed-loop navigation safety under distribution shift.

The question is important. A substantial amount of work in uncertainty-aware perception implicitly assumes that improvements in calibration or uncertainty estimation should improve downstream decision making. That implication is plausible but not automatic, particularly in robotics, where perception outputs interact with costmap construction, planning, control, obstacle inflation, and other components of the navigation stack.

The manuscript provides a useful counterexample to this assumption.

At the perception level, temperature scaling improves calibration. ECE decreases from 0.269 to 0.206, with an estimated difference of 0.0636 (95% bootstrap CI [0.0608, 0.0661]), while NLL also improves substantially. Clean-condition path efficiency is essentially preserved.

These component-level improvements, however, do not translate into a detectable safety improvement in the original closed-loop experiment. In the confirmatory study, involving 6,820 analyzed episodes, the standardized shifted collision-risk difference between S3 and S1 is approximately -0.08 percentage points. The uncertainty intervals are wide relative to the preregistered minimum practically important collision-risk reduction of 5 percentage points. The severity interaction is similarly unsupported.

The prospective follow-up is particularly useful because it addresses an important confound in the original comparison. By holding the ensemble, calibration, and navigation stack fixed while varying the disagreement penalty, the experiment more directly isolates the effect of uncertainty-cost injection.

Across 864 matched scenarios on 48 newly generated maps, collisions increase from 179/864 (20.72%) without the disagreement penalty to 194/864 (22.45%) with the penalty. The corresponding equal-map paired risk difference is +1.736 percentage points, with a reported 95% Student-t working interval of approximately [+0.002, +3.470] percentage points. A generic-cost control performs still worse, producing 215/864 collisions (24.88%).

The follow-up therefore provides no evidence for the proposed safety benefit. Within this benchmark, the observed direction is adverse.

The paper is also unusually transparent about analyses that did not survive further scrutiny. In particular, the withdrawal of the earlier Benjamini-Hochberg/FDR interpretation and the proxy-based power claim is appropriate. The discussion of the limitations of mean-field variational inference, the subsequent NUTS analyses, and the use of Pólya-Gamma augmentation is valuable. These corrections strengthen the paper rather than weaken it.

I recommend minor revision. The central conclusions are adequately supported, but several points concerning inference and the robotics mechanism should be addressed before publication.

⸻

Major Comments

1. The prospective result needs a distribution-free sensitivity analysis

The primary prospective analysis uses the mean paired collision-risk difference across 48 maps and a Student-t working interval.

This is a reasonable cluster-level analysis, but the particular dataset warrants an additional check. Each map contains only 18 matched scenarios, so map-level differences are discrete, and a large fraction of maps have exactly zero difference between the two principal arms. More importantly, the lower confidence bound is extremely close to zero.

The manuscript is already appropriately cautious about this result and does not claim that the experiment establishes a general harmful effect. Nevertheless, because the sign of the lower confidence bound may attract attention, the conclusion should not depend solely on a parametric t approximation.

I recommend adding a paired permutation/randomization analysis and, preferably, a cluster bootstrap over maps. The resulting p-value and bootstrap confidence interval should be reported alongside the Student-t interval.

This would make the inferential status of the prospective result considerably clearer: the important finding is the absence of the preregistered safety benefit and the adverse observed direction, not whether a confidence bound happens to lie a very small distance above zero.

2. The mechanism connecting uncertainty cost to navigation behavior should be developed further

The prospective experiment is stronger than the original study in mechanistic terms because the comparison between the zero-weight and nonzero-weight uncertainty conditions holds the ensemble and most of the remaining stack fixed.

The resulting telemetry is informative. Adding the uncertainty term produces more collision worsenings than improvements, slightly decreases commanded speed, and, importantly, decreases rather than increases clearance from the staged hazards. The generic-cost condition performs worse again.

At present, however, the Discussion does not make enough use of these observations.

The authors should explain more explicitly how the uncertainty layer interacts with the Nav2 cost representation, inflation, global planning, and local trajectory selection. Adding positive cost to otherwise traversable cells does not necessarily create a useful repulsive safety field. Depending on its spatial distribution and interaction with existing obstacle costs, it may alter relative path costs in ways that reduce useful clearance or produce less stable trajectories.

The generic-cost control is particularly important here. Its poorer performance suggests that the effect cannot simply be interpreted as “more caution.” Elevating traversable-space costs can itself alter planner behavior adversely.

I would avoid making stronger claims about oscillation, corner-hugging, or specific controller dynamics unless these are directly supported by recorded trajectory/controller diagnostics. Where such mechanisms are proposed rather than demonstrated, they should be labelled explicitly as hypotheses.

3. Include a sensitivity analysis for non-collision terminal failures

The primary endpoint treats collision as the event and all other terminal states as non-collisions. This is defensible for a prespecified collision endpoint, but it creates an interpretive issue.

A planner could, for example, avoid a collision by failing to plan, timing out, or terminating incorrectly. Such an outcome should not necessarily be interpreted as an improvement in system-level safety or performance.

The available terminal-state counts appear to make this relatively easy to address. Using an aggregate failure endpoint consisting of collision, planner failure, false arrival, and timeout, the total number of failures is reported as:

* S3, uncertainty weight 0: 235/864 (27.20%)
* S3, uncertainty weight 0.25: 247/864 (28.59%)
* Generic-cost control: 267/864 (30.90%)

The ordering is therefore unchanged.

I recommend including this analysis as a secondary sensitivity check. It does not need to replace the preregistered collision endpoint. Rather, it would show that the main interpretation is not an artefact of counting timeouts or other unsuccessful terminations as non-collisions.

⸻

Statistical Methodology

The manuscript handles the distinction between the different hypotheses and stages of analysis well.

The component-level calibration hypothesis is supported. The clean-condition SPL result is appropriately described as an unadjusted noninferiority result rather than generalized into a claim of equivalent navigation performance. The original collision-reduction and severity-interaction hypotheses are reported as unsupported.

Most importantly, the prospective follow-up is not presented as proof that uncertainty penalties are universally harmful. Given the very small positive lower boundary of the working interval and the limited scope of the experimental environment, the current language—no demonstrated benefit, with an adverse direction in this benchmark—is the appropriate interpretation.

The withdrawal of the earlier BH/FDR analysis is also correct. Bootstrap tail fractions and Bayesian posterior tail probabilities should not simply be treated as conventional null-uniform p-values and passed into a Benjamini-Hochberg procedure.

Similarly, removing the earlier power statement was necessary because the calculation did not correspond to the actual composite decision procedure used by the study.

The Bayesian computational work is generally strong. The manuscript does a good job distinguishing convergence diagnostics from inferential validity. This is especially important given the separation present in the original experiment.

The paper should explicitly use the term quasi-complete separation when discussing the original shifted conditions. With five of six shift families producing no collisions, instability in conventional logistic estimation is unsurprising. This also helps explain the sensitivity of hierarchical Bayesian estimates to prior scale.

The Pólya-Gamma analysis is a useful contribution to the robustness work, although I would resist describing any sampler as having “resolved” the underlying inferential difficulty. It resolves an important computational problem. It does not remove limited information in separated cells or eliminate prior dependence.

The simulation coverage experiment should likewise remain modestly interpreted. Ten simulated datasets are enough to identify a potential concern but not enough to estimate coverage accurately. The observed 7/10 coverage and estimation bias are worth reporting, but they should be framed as diagnostic evidence rather than a definitive characterization of the estimator’s repeated-sampling properties.

⸻

Experimental Design

The prospective follow-up substantially improves the evidential value of the paper.

Moving from three maps to 48 independently generated maps addresses one of the clearest limitations of the original experiment. The introduction of physical obstacles across conditions also creates a more informative collision regime instead of concentrating essentially all collision events in one novelty condition.

The matched comparison between the uncertainty-weight conditions is particularly important. Holding the ensemble checkpoint, calibration parameters, and navigation configuration constant makes the interpretation considerably cleaner than the earlier S2/S3 comparison.

The manuscript also documents the geometry amendments, feasibility checks, randomized arm order, and separation between evaluation-only ground truth and planner inputs.

I did not identify an obvious indication, from the reported protocol and supplied documentation, that outcomes were used to selectively alter the prospective design after data collection. The manuscript should nevertheless preserve the exact chronology of protocol freezing, geometry amendments, and outcome access because this chronology is central to the credibility of the follow-up.

⸻

Perception Model and Generalizability

The largest limitation of the paper is also clearly acknowledged by the authors: the perception system is deliberately lightweight.

The five-member diagonal-Gaussian pixel classifier is adequate for studying the experimental pipeline and testing the proposed uncertainty-to-costmap mechanism, but it should not be treated as representative of contemporary semantic perception generally.

This distinction matters because spatial properties of uncertainty are likely to affect downstream planning.

A pixel-level classifier can produce a very different uncertainty field from a modern segmentation architecture with stronger spatial representations. Consequently, the present experiments support the narrower conclusion that better calibration did not automatically produce safer navigation in the tested perception-planning architecture.

They do not establish that uncertainty-aware planning is ineffective in general.

The Discussion should make this boundary especially explicit. Architectures based on modern segmentation backbones, spatially regularized uncertainty fields, conformal sets, or other structured uncertainty representations may interact with planning differently.

This does not diminish the contribution. In fact, it reinforces what I regard as the paper’s main message: component-level uncertainty metrics cannot substitute for closed-loop evaluation.

⸻

Reproducibility

The reproducibility package is considerably more complete than is typical for simulation-based robotics work.

The manuscript provides the experimental protocols, amendments, analysis outputs, episode-level prospective data, verification tooling, and integrity manifests. This makes the principal prospective calculation independently checkable from the released material.

One small practical issue concerns the verification script. If verify_human_review_package.py imports SciPy solely to obtain the Student-t critical value, then either SciPy should be declared explicitly as a dependency or the verification package should provide a dependency-light alternative.

I would favor the former if SciPy is already part of the documented analysis environment. Hard-coding a single critical value merely to claim “zero dependencies” is not necessarily an improvement in reproducibility. The important requirement is that dependencies and versions be explicit and installation be straightforward.

⸻

Minor Comments

1. Standardize confidence/credible interval formatting throughout the manuscript. Several negative-valued intervals are visually difficult to parse. A consistent form such as [-0.0101, +0.0095] would help.
2. Explicitly identify quasi-complete separation in the original confirmatory analysis and connect it to the failure or instability of conventional logistic estimators.
3. Distinguish computational convergence from statistical calibration when discussing the Pólya-Gamma results.
4. The 7/10 simulation-coverage result should be described as a small diagnostic experiment rather than a reliable estimate of nominal coverage.
5. Where mechanisms such as controller oscillation, trajectory twitching, or corner-hugging have not been measured directly, present them as plausible explanations requiring further investigation.
6. Consider reporting the 29 worsening versus 14 improvement matched transitions near the main prospective results. This is intuitively useful alongside the aggregate risk difference.
7. The generic-cost control deserves greater prominence. It is one of the more informative parts of the follow-up because it demonstrates that adding cost to the planning representation is not equivalent to introducing useful risk information.

⸻

Novelty and Significance

The novelty claim should remain narrow.

Neither calibration, ensemble disagreement, semantic costmaps, nor uncertainty-aware planning is itself novel. The contribution lies in experimentally tracing the relationship between these stages and asking whether a measurable improvement in the upstream quantity survives integration into a closed-loop navigation system.

That is worthwhile.

Negative findings of this type are particularly useful when they identify an implicit assumption that is common in system design. The experiments demonstrate that a better calibrated perception component and an apparently reasonable uncertainty penalty can coexist with unchanged—or, in the prospective benchmark, somewhat worse—closed-loop collision outcomes.

The manuscript is strongest when it treats this as a systems result rather than an indictment of uncertainty estimation itself.

⸻

Recommendation

Minor Revision

I find the principal scientific conclusion supported:

Improving calibration at the perception level did not produce the preregistered improvement in closed-loop navigation safety, and the prospectively isolated uncertainty-cost intervention showed an adverse rather than beneficial direction in the tested benchmark.

The prospective follow-up substantially strengthens the paper, particularly because it isolates the uncertainty penalty and evaluates it over a much larger set of independently generated maps.

Before acceptance, I recommend that the authors:

1. add a paired permutation/randomization analysis and preferably a map-level bootstrap for the primary prospective comparison;
2. expand the discussion of how the injected cost interacts with Nav2 planning and costmap structure while distinguishing observed mechanisms from hypotheses;
3. report the aggregate system-failure sensitivity analysis alongside the collision-specific endpoint; and
4. make the verification environment and its dependencies fully explicit.

I would also encourage the authors to retain the current restraint concerning generalization. The results do not establish that calibrated uncertainty or uncertainty-aware navigation is broadly ineffective. They establish something narrower and, in my view, more useful: improvement in an upstream uncertainty metric is not evidence of downstream safety improvement unless that improvement survives closed-loop evaluation.

Subject to the revisions above, I would support publication.
