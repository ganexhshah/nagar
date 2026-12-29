# NAGAR-X — AI Research Plan

**Version:** 0.1  
**Research question:** Can a practical computer-vision system reliably identify selected road-surface damage in Nepal and create useful, location-aware observations?

## 1. Research objectives

1. Identify suitable road-damage classes and annotation rules.
2. Review available public datasets and their licensing conditions.
3. Establish a reproducible baseline detector.
4. Collect a locally representative dataset with appropriate permissions.
5. Measure generalization across roads, devices, lighting, and weather.
6. Evaluate whether detections can be converted into useful geolocated incidents.
7. Benchmark model size, speed, and power requirements for possible edge deployment.

## 2. Candidate classes

Start narrow. Proposed first classes:
- `pothole`
- `longitudinal_crack`
- `transverse_crack`
- `alligator_cracking` (only if annotators can label it consistently)

Potentially confusing objects to record as hard negatives:
- shadows;
- road patches and repairs;
- manhole covers;
- water or puddles;
- lane markings;
- gravel or loose material;
- construction cuts;
- stains and debris.

Do not expand the class list until annotation agreement and model performance are understood.

## 3. Dataset strategy

### Public data
Investigate established road-damage datasets, including the RDD (Road Damage Detection) dataset family and relevant academic releases. Before use:
- inspect the original publication and dataset documentation;
- confirm the exact version and class definitions;
- verify licence and permitted commercial/research use;
- inspect geography, camera viewpoint, image resolution, and collection conditions;
- document known limitations.

A public dataset is useful for a baseline, but it does not establish performance on Nepal roads.

### Local data
Collect a small, carefully documented pilot dataset:
- varied road types and surface materials;
- different districts or wards where permission is obtained;
- daylight and low-light conditions;
- dry and wet conditions;
- different camera devices and mounting positions;
- positive damage examples and hard negatives.

Record only metadata needed for research. Obtain appropriate permission and avoid collecting identifiable bystander footage unnecessarily.

### Data split
Split by route, collection session, or geographic area—not randomly by adjacent video frames. Near-identical frames in train and test sets can inflate evaluation results.

Recommended split:
- training set;
- validation set;
- held-out test set from routes or collection sessions not used for training.

Keep a final test set untouched until model selection is complete.

## 4. Annotation protocol

Create a written annotation guide before large-scale labelling.

For each image/frame:
- draw a bounding box around visible damage;
- assign one allowed class;
- mark ambiguous or partially occluded examples;
- record image quality issues;
- optionally record severity only after defining a repeatable rubric.

Use at least two annotators for a subset of the data. Measure agreement and resolve disagreements. Do not label severity based solely on appearance unless the rubric has been validated with road-maintenance expertise.

## 5. Model approach

### Baseline
Use a well-documented object-detection model from a maintained framework. Compare at least:
- a small model suitable for edge inference;
- a larger model as an accuracy reference.

YOLO-family detectors are one candidate, not a predetermined answer. Also consider a two-stage detector or segmentation model if bounding boxes do not represent crack geometry adequately.

### Training workflow
1. Inspect and clean the dataset.
2. Standardize class mapping and annotations.
3. Establish a baseline without heavy augmentation.
4. Train with a reproducible configuration and fixed seeds where supported.
5. Tune confidence and non-maximum-suppression thresholds on validation data.
6. Evaluate once on the held-out test set.
7. Inspect false positives and false negatives.
8. Run targeted experiments for wet roads, shadows, night images, and motion blur.
9. Export a model to ONNX if supported and verify numerical consistency.
10. Benchmark on the actual candidate hardware.

## 6. Evaluation metrics

### Detection quality
- Precision = TP / (TP + FP)
- Recall = TP / (TP + FN)
- F1 score
- Average precision at documented IoU thresholds
- Per-class confusion and error analysis

### Operational quality
- false detections per kilometre;
- missed defects per reviewed kilometre;
- duplicate incident rate;
- reviewer correction rate;
- location error distribution;
- inference latency and frame-processing rate;
- energy use and thermal stability on edge hardware.

Report confidence intervals where sample size permits. Report results separately by conditions; do not hide poor night or wet-road performance inside an overall average.

## 7. Geolocation research

A GPS coordinate attached to a video frame locates the camera/vehicle, not automatically the pothole.

Research progressively:
1. **Baseline:** store vehicle GPS position and accuracy at capture time.
2. **Temporal association:** interpolate GPS position for the exact frame timestamp.
3. **Orientation:** add heading or IMU data if reliable.
4. **Camera calibration:** estimate camera field of view and mounting geometry.
5. **Ground-plane approximation:** investigate projection only where road geometry assumptions are reasonable.
6. **Validation:** compare predicted defect locations with manually surveyed reference points.

Display a location uncertainty radius. Do not claim precise defect coordinates until validated.

## 8. Duplicate detection research

Use multiple signals:
- spatial proximity with GPS uncertainty;
- time interval;
- damage class;
- visual embedding or image similarity;
- road direction / route context when available.

The first version should return ranked duplicate candidates. Human reviewers decide whether to merge. Evaluate:
- true duplicate match rate;
- false merge rate;
- missed duplicate rate.

False merges are especially harmful because they can combine two separate defects into one record.

## 9. Privacy and responsible AI

- Minimize collection and retention of raw video.
- Avoid audio recording.
- Blur faces and vehicle plates in public derivatives.
- Restrict original media to authorized reviewers.
- Do not infer a person's identity or behaviour.
- Document data collection notices, permissions, retention, and deletion.
- Evaluate model performance across road types and conditions to identify uneven coverage.
- Do not treat a model confidence score as a calibrated probability unless calibration is tested.

## 10. Research deliverables

- Dataset inventory and licence register.
- Local data-collection protocol.
- Annotation guide.
- Dataset card.
- Baseline model and reproducible training configuration.
- Model card with limitations.
- Held-out evaluation report.
- Edge benchmark report.
- Geolocation error report.
- Duplicate-detection evaluation.

## 11. Research questions to resolve

- Which classes are consistently recognizable in local footage?
- Is object detection sufficient, or is segmentation needed for cracks?
- What camera angle and height give useful evidence?
- How much local data is required to improve over a public-data baseline?
- Can a low-cost device meet acceptable latency and thermal limits?
- What GPS accuracy is available on actual pilot routes?
- Which severity rubric can be reviewed by road engineers?
