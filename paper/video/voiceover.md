# 90-second voiceover

Does better uncertainty calibration actually make a mobile robot safer? We tested that
question in a frozen ROS 2 and Gazebo study.

Our pipeline turns RGB-D semantic probabilities and five-model disagreement into Nav2
cost. LiDAR obstacles remain authoritative, and simulator ground truth is used only for
evaluation.

Four systems compare treatments: classical LiDAR Nav2, uncalibrated semantic risk,
temperature-scaled confidence, and a calibrated ensemble with disagreement cost.

The confirmatory manifest contains six thousand eight hundred and forty paired episodes:
eighteen routes, nineteen clean and shifted conditions, five seeds, and four systems.

Calibration clearly improved across seventeen point seven billion pixels. Clean navigation
median efficiency met its unadjusted interval margin; the secondary FDR claim is withdrawn.

But the safety hypothesis did not pass. The standardized S3 versus S1 collision-risk
difference was minus zero point zero eight percentage points, with an interval spanning no
difference. The predicted improvement with severity also did not appear.

Matched cases show why aggregate analysis matters: S3 uniquely succeeds in one cell, fails
where simpler systems succeed in another, and often agrees with every system.

The conclusion is deliberately direct: better component calibration did not establish
safer navigation in this stack. The protocol, code, manifest-scoped analysis, integrity
audit, figures, and tiered data release are available for reproduction and extension.
