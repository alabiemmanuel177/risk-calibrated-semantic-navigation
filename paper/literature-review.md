# Literature review and novelty boundary

## Scope

This review asks a deliberately narrow question: what is new about evaluating calibrated
semantic risk inside a conventional ROS 2 navigation stack under controlled distribution
shift? It does not support a claim that semantic navigation, uncertainty estimation,
costmap learning, or risk-aware planning is itself new.

## Calibration and uncertainty under shift

Modern predictive models can be accurate yet overconfident. Guo et al. established
temperature scaling as a strong, simple post-hoc calibration baseline [1]. Deep ensembles
use independently trained members to improve predictive uncertainty without requiring a
Bayesian neural-network implementation [2]. Ovadia et al. then showed the central caveat
for deployed systems: calibration and uncertainty quality can degrade as dataset shift
increases, and post-hoc calibration alone does not solve that problem [3]. A comparison of modern segmentation architectures found that stronger robustness
did not consistently bring better uncertainty estimation, reinforcing the need to
evaluate calibration and other reliability measures separately [4].

This study uses those ideas as components, not as novel methods. Its five-member model is
a diagonal-Gaussian pixel classifier with bootstrap diversity. Calling it a deep ensemble
would overstate the model class. Temperature scaling and ensemble mutual information are
standard; the research question is whether their planner-facing use changes robot-level
outcomes.

## Semantic and risk-aware navigation

Prior navigation systems have learned traversability or cost representations from vision,
including risk-aware costmaps [5], learned speed distributions for off-road navigation [6],
terrain representations [7], and visual planning over semantic or geometric cues [8]. Most
directly, Weber et al. project RGB-D safety classes into semantic occupancy grids, merge
them with a conventional 2D costmap, and demonstrate risk-aware real-world navigation [9].
Recent work continues to combine semantic scene understanding, uncertainty, and guarded
planning [10,11]. These systems differ in sensing, environments, controllers, objectives,
and learning capacity, so they are not direct baselines for this controlled Nav2 ablation.
They do establish that neither learned semantic costs, RGB-D semantic costmap fusion, nor
risk-aware planning is a new category introduced here.

## Evaluation gap addressed here

The narrower gap is methodological. Component metrics such as mIoU, ECE, and NLL do not
by themselves establish safer closed-loop navigation. A reproducible evaluation needs:

- paired route, shift, severity, and seed conditions across system variants;
- a frozen distinction between raw confidence, calibrated confidence, and ensemble
  disagreement;
- navigation outcomes measured independently of planner inputs;
- manifest-scoped analysis that cannot silently pool pilot and confirmatory data; and
- disclosure of null results and execution deviations.

The contribution is therefore a reproducible ROS 2/Gazebo benchmark and a worked
confirmatory evaluation connecting calibrated pixel uncertainty to Nav2 cost under six
controlled shift families. The empirical finding is as important as the infrastructure:
better calibration did not establish the preregistered collision-risk reduction.

## Defensible novelty claim

> We contribute an open, manifest-scoped ROS 2/Gazebo evaluation framework that propagates
> calibrated semantic probabilities and ensemble disagreement into standard Nav2 costmaps,
> then tests component-level calibration and robot-level safety claims in paired,
> preregistered distribution-shift experiments.

The claim is about the combination of a frozen benchmark, component-to-system linkage,
and release integrity. It is not a “first” claim. Primary-source metadata and close related work were refreshed on 8 September 2026,
including conference proceedings, arXiv records and an author-institution repository.
This is a scoped literature assessment, not an exhaustive systematic review or proof
of priority. The source check and corrections are recorded in
`results/derived/limitations_resolution_2026_09_08/reference_check.json`.

## References

1. Guo, Pleiss, Sun, and Weinberger. “On Calibration of Modern Neural Networks.” ICML
   2017. <https://proceedings.mlr.press/v70/guo17a.html>
2. Lakshminarayanan, Pritzel, and Blundell. “Simple and Scalable Predictive Uncertainty
   Estimation using Deep Ensembles.” NeurIPS 2017.
   <https://papers.nips.cc/paper_files/paper/2017/hash/9ef2ed4b7fd2c810847ffa5fa85bce38-Abstract.html>
3. Ovadia et al. “Can You Trust Your Model's Uncertainty? Evaluating Predictive
   Uncertainty Under Dataset Shift.” NeurIPS 2019.
   <https://proceedings.neurips.cc/paper_files/paper/2019/hash/8558cb408c1d76621371888657d2eb1d-Abstract.html>
4. de Jorge et al. “Reliability in Semantic Segmentation: Are We on the Right Track?”
   CVPR 2023. <https://openaccess.thecvf.com/content/CVPR2023/html/de_Jorge_Reliability_in_Semantic_Segmentation_Are_We_on_the_Right_Track_CVPR_2023_paper.html>
5. Fan, Dey, Agha-mohammadi, and Theodorou. “Learning Risk-aware Costmaps for
   Traversability in Challenging Environments.” arXiv preprint, 2021 (revised 2022). <https://arxiv.org/abs/2107.11722>
6. Cai, Everett, Fink, and How. “Risk-Aware Off-Road Navigation via a Learned Speed
   Distribution Map.” arXiv preprint, 2022. <https://arxiv.org/abs/2203.13429>
7. Meng et al. “TerrainNet: Visual Modeling of Complex Terrain for High-speed, Off-road Navigation.”
   RSS 2023. <https://roboticsproceedings.org/rss19/p103.html>
8. Roth et al. “ViPlanner: Visual Semantic Imperative Learning for Local Navigation.”
   arXiv preprint, 2023 (revised 2024). <https://arxiv.org/abs/2310.00982>
9. Weber, Indermun, Fan, Wu, Schreve, and Rätsch. “Safety Classes Semantic Costmaps
   from RGBD Sensors for Risk-Aware Robot Navigation.” CoDIT 2024.
   <https://doi.org/10.1109/CoDIT62066.2024.10708523>
10. Zhang, Sikchi, Biswas, and Zhang. “CREStE: Scalable Mapless Navigation with Internet Scale Priors and Counterfactual
   Guidance.” RSS 2025. <https://www.roboticsproceedings.org/rss21/p136.html>
11. Liao et al. “G2-Nav: Grounded and Guarded Vision-Language Costmaps for Robot Social Navigation.”
    arXiv preprint, 2026; submitted, not presented here as an accepted conference paper.
    <https://arxiv.org/abs/2607.16956>
