# NAGAR-X — Project Vision

**Working name:** NAGAR-X  
**Tagline:** See Problems. Understand Them. Resolve Them.  
**Version:** 0.1 — Initial project baseline  
**Status:** Proposed / research and prototyping

## 1. Executive summary

NAGAR-X is an AI-assisted infrastructure observation and incident-management system. Its first deployment target is **road-surface damage in Nepal**, beginning with potholes and visible road cracks.

A camera-equipped vehicle or a person using a phone captures road observations. The system detects candidate damage, associates observations with location and time, groups repeated observations of the same physical issue, and creates an evidence-backed incident for human review. Authorized maintenance teams can review, assign, update, and close incidents. Later observations can help verify whether a repair appears to have been completed.

NAGAR-X is not merely a pothole-detection model or a complaint form. Its intended value is the complete workflow from **observation → evidence → verification → prioritization → maintenance tracking → follow-up**.

## 2. Problem statement

Road damage can be difficult for municipalities and road-maintenance teams to monitor continuously. Reports may be scattered across phone calls, social media, paper records, and informal messages. A single damaged location may be reported many times, while other locations may go unnoticed. Reports may lack precise coordinates, consistent severity information, or follow-up evidence.

NAGAR-X will investigate whether low-cost cameras, location data, computer vision, and a structured incident workflow can make road-condition information more timely, consistent, and actionable.

These are hypotheses to validate with local road users and relevant authorities—not assumptions that every municipality currently works the same way.

## 3. Vision

Create an affordable, locally validated infrastructure-observation network that helps communities and responsible authorities understand where road problems exist and track what happens after they are reported.

## 4. Initial scope

### In scope for the first prototype
- Detect visible potholes and selected road-surface cracks from images or video.
- Associate a detection with timestamp, GPS position, and capture metadata when available.
- Display candidate incidents on a map.
- Group likely duplicate observations of the same issue.
- Provide a human review process before an observation becomes an official or authority-facing incident.
- Track incident status and maintenance updates.
- Support before/after evidence and follow-up observations.
- Evaluate model performance on locally collected and annotated data.

### Out of scope for the first prototype
- Automatic dispatch of repair crews.
- Automatic declarations that a road is unsafe.
- Fully autonomous driving or vehicle control.
- Guaranteed centimetre-level damage geolocation from a moving camera.
- Automated legal or financial decisions.
- Claims of official government integration without a signed partnership.
- Detecting every kind of urban problem in the first release.

## 5. Users and stakeholders

| Stakeholder | Need |
|---|---|
| Road users / contributors | Submit useful observations with minimal effort |
| Reviewers | Confirm, reject, merge, or request more evidence |
| Municipal / road-maintenance staff | View prioritized incidents and update progress |
| Project administrators | Manage devices, users, datasets, and system health |
| Researchers / evaluators | Assess accuracy, bias, coverage, and operational usefulness |

Authority staff access must be granted only through an agreed pilot or formal partnership.

## 6. Core user journey

1. A contributor records road footage or captures an image.
2. The edge or server-side AI detects a candidate pothole or crack.
3. The system associates the candidate with location and time, including uncertainty.
4. The incident engine checks for nearby, visually similar open incidents.
5. A reviewer checks the evidence and confirms, rejects, or merges the candidate.
6. A confirmed incident appears on the operational map.
7. An authorized team may acknowledge, assign, inspect, or repair it.
8. A follow-up observation or reviewer evidence supports closure.
9. The system retains an auditable history of decisions and status changes.

## 7. Product principles

- **Human accountability:** AI suggests; authorized humans make consequential decisions.
- **Evidence first:** Every incident should have traceable evidence and provenance.
- **Privacy by design:** Avoid collecting faces, licence plates, audio, or unrelated footage where possible.
- **Uncertainty is visible:** Show confidence and location accuracy; do not present estimates as facts.
- **Offline tolerance:** Capture should work when connectivity is intermittent.
- **Interoperability:** Use documented APIs and exportable data formats.
- **Local validation:** Test in Nepal's actual lighting, road materials, weather, camera positions, and traffic conditions.
- **No fabricated impact:** Report only measured results.

## 8. Success measures

Initial prototype targets are provisional engineering goals and must be revised after baseline testing.

| Area | Measure |
|---|---|
| Detection | Precision, recall, F1, and average precision by damage class |
| Location | Median and 90th-percentile distance error |
| Duplicate handling | Correct merge rate and false-merge rate |
| Operations | Time from capture to reviewable incident |
| Reliability | Successful upload rate under intermittent connectivity |
| Usability | Time required to submit and review an incident |
| Repair tracking | Percentage of closed incidents with supporting evidence |
| Privacy | Percentage of stored media passing privacy-processing checks |

A successful pilot is not defined by the number of detections alone. It must show that observations are sufficiently accurate, useful, reviewable, and actionable.

## 9. Risks and constraints

- Poor lighting, rain, shadows, water, motion blur, and occlusion can reduce model accuracy.
- GPS may be inaccurate in dense urban streets or near tall buildings.
- A detection model may confuse patches, manhole covers, shadows, or road markings with damage.
- A model trained on foreign datasets may not generalize to Nepal.
- Duplicate grouping may merge separate defects or split one defect into many incidents.
- Authorities may not have capacity or an established process to act on reports.
- Video may capture identifiable people or vehicle registration plates.
- Hardware cost, device mounting, power, connectivity, and safety need field testing.

## 10. What makes NAGAR-X meaningfully different?

The project must not claim novelty merely because it uses AI. Its differentiating hypothesis is an integrated, locally validated workflow combining:
- road observations from low-cost mobile/vehicle devices;
- uncertainty-aware geolocation;
- multi-observation incident confirmation and duplicate grouping;
- human review and auditable status transitions;
- repair follow-up evidence; and
- evaluation with local road-condition data and real operational partners.

A competitor and prior-art review is required before making any novelty or “first in Nepal” claim.

## 11. First milestone

Build a reproducible prototype that:
1. accepts a short road video or image set;
2. detects candidate potholes and cracks;
3. records capture time and GPS metadata when available;
4. plots candidates on a map with location uncertainty;
5. allows a reviewer to confirm, reject, or merge candidates; and
6. exports a structured incident report with evidence.

**Decision gate:** Do not expand to drainage, waste, water, or other infrastructure until the road-damage workflow has been tested and shown to be useful.
