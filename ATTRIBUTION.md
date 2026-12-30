# NAGAR-X — Sources, Licenses & Attributions

NAGAR-X builds on open research, public datasets, and open-source software. Every dataset, research paper, model, and library we reference or use is credited here along with its authors/maintainers, official source, license, and attribution obligations.

> **Policy:** Whenever a new dataset, model, paper, or open-source tool is adopted or referenced in NAGAR-X, add its source and proper credit here immediately.

---

## 1. Datasets

| Dataset | Authors / Maintainers | Official Source | License | How NAGAR-X Uses It & Attribution Obligation |
|---|---|---|---|---|
| **RDD2022** (*Road Damage Dataset 2022*) | Deeksha Arya, Hiroya Maeda, Sanjay Kumar Ghosh, Durga Toshniwal, Yoshihide Sekimoto, et al. (Seki Lab, University of Tokyo) | [arXiv:2209.08538](https://arxiv.org/abs/2209.08538) · [sekilab/RoadDamageDetector](https://github.com/sekilab/RoadDamageDetector) | **CC BY-SA 4.0** ([License](https://creativecommons.org/licenses/by-sa/4.0/)) | Primary Phase 1 baseline/pretraining dataset (47,420 images across 6 countries incl. 9,665 India images; `D00`, `D10`, `D20`, `D40`). Must attribute authors and apply ShareAlike if redistributing derivative datasets. |
| **Roboflow Universe** (Community Road/Pothole Datasets, e.g., Atikur Rahman Chitholian pothole variants) | Roboflow & Individual Dataset Creators | [universe.roboflow.com](https://universe.roboflow.com/) | Typically **CC BY 4.0** *(verify per project & upstream provenance)* | Secondary/exploratory reference. If any specific Universe project is imported, add the exact creator, project URL, version, and license row here. |
| **Pothole Detection Dataset (Kaggle)** | Atulya Kumar (via Kaggle) | [kaggle.com/datasets](https://www.kaggle.com/datasets) | **CC0: Public Domain** | Referenced in dataset audit (binary `normal`/`potholes` classification; smoke-test reference only, not for multi-class detection). |
| **CRACK500** | Fan Yang, Lei Zhang, Sijia Yu, Danil Prokhorov, Xue Mei, Haibin Ling | *IEEE T-ITS* (2019) — *Feature Pyramid and Hierarchical Boosting Network for Pavement Crack Detection* | Verify repository license before download/use | Referenced for crack segmentation research benchmarks. Cite original authors if used. |
| **DeepCrack** | Yahui Liu, Jian Yao, Xiaohu Lu, Renping Xie, Li Li | [yhlleo/DeepCrack](https://github.com/yhlleo/DeepCrack) (*Neurocomputing*, 2019) | Verify repository license before download/use | Referenced for multi-scale pixel-level crack segmentation benchmarks. Cite original authors if used. |

---

## 2. Models & Research Papers

| Model / Paper | Authors / Organization | Official Source | License | Role in NAGAR-X |
|---|---|---|---|---|
| **RF-DETR** | Roboflow | [roboflow/rf-detr](https://github.com/roboflow/rf-detr) | **Apache 2.0** *(Nano–Large & segmentation; XL/2XL under Roboflow PML)* | Primary permissive candidate for real-time object detection / segmentation without AGPL copyleft. |
| **RT-DETR** | Yian Zhao et al. (Baidu) | [arXiv:2304.08069](https://arxiv.org/abs/2304.08069) | **Apache 2.0** | Primary permissive real-time detection transformer candidate. |
| **YOLOX** | Zheng Ge, Songtao Liu, Feng Wang, Zeming Li, Jian Sun (Megvii Research) | [arXiv:2107.08430](https://arxiv.org/abs/2107.08430) | **Apache 2.0** | Permissive anchor-free CNN object detection alternative. |
| **Ultralytics YOLO** (v8 / v11) | Ultralytics | [ultralytics.com/license](https://www.ultralytics.com/license) | **GNU AGPL-3.0** *(Enterprise license for closed-source/edge)* | Referenced for road-damage detection benchmarks; subject to AGPL-3.0 compliance review before any deployment. |
| **SegFormer** | Enze Xie, Wenhai Wang, Zhiding Yu, Anima Anandkumar, Jose M. Alvarez, Ping Luo (NVIDIA) | [arXiv:2105.15203](https://arxiv.org/abs/2105.15203) | Check official NVIDIA implementation license before production use | Referenced candidate for semantic crack segmentation if bounding boxes prove insufficient. |
| **U-Net** | Olaf Ronneberger, Philipp Fischer, Thomas Brox (University of Freiburg) | [arXiv:1505.04597](https://arxiv.org/abs/1505.04597) | Academic / open implementations | Referenced classic encoder-decoder baseline for crack segmentation. |
| **SAM 2** (*Segment Anything Model 2*) | Nikhila Ravi et al. (Meta AI) | [arXiv:2408.00714](https://arxiv.org/abs/2408.00714) | **Apache 2.0** | Referenced as a potential offline, human-assisted annotation accelerator. |

---

## 3. Core Open-Source Libraries & Frameworks (Planned & Referenced)

| Tool / Library | Maintainers / Organization | Official Source | License | Role in NAGAR-X |
|---|---|---|---|---|
| **PyTorch & TorchVision** | PyTorch Foundation / Linux Foundation | [pytorch.org](https://pytorch.org/docs/stable/index.html) · [TorchVision](https://pytorch.org/vision/stable/models.html) | **BSD-3-Clause** | Model training, evaluation, and ONNX export (`ml/`, `services/ai-worker/`). |
| **Albumentations** | Albumentations Team | [albumentations.ai](https://albumentations.ai/) · [GitHub](https://github.com/albumentations-team/Albumentations) | **MIT** | Image, bounding-box, and mask data augmentation pipeline. |
| **OpenCV** | OpenCV Team | [opencv.org](https://opencv.org/) | **Apache 2.0** | Video frame decoding and image preprocessing. |
| **ONNX Runtime** | Microsoft & ONNX Runtime Contributors | [onnxruntime.ai](https://onnxruntime.ai/) | **MIT** | Cross-platform inference execution for exported `.onnx` models. |
| **NVIDIA TensorRT** | NVIDIA | [developer.nvidia.com/tensorrt](https://developer.nvidia.com/tensorrt) | **Apache 2.0** (OSS components) / NVIDIA SDK EULA | Referenced edge inference optimizer for NVIDIA Jetson Orin Nano benchmarks (`EXP-05`). |
| **PostgreSQL & PostGIS** | PostgreSQL Global Development Group & PostGIS Project | [postgresql.org](https://www.postgresql.org/) · [postgis.net](https://postgis.net/) | **PostgreSQL License** / **GPL-2.0+** (PostGIS) | Core relational database and geospatial indexing (`ST_DWithin`). |
| **Spring Boot** | Broadcom / Spring Team | [spring.io/projects/spring-boot](https://spring.io/projects/spring-boot) | **Apache 2.0** | Core REST API modular monolith (`services/core-api/`). |
| **Next.js** | Vercel & Contributors | [nextjs.org](https://nextjs.org/) | **MIT** | Reviewer & operations web dashboard (`apps/dashboard/`). |
| **Ant Design (`antd`)** | Ant Group & Ant Design Contributors | [ant.design](https://ant.design/) | **MIT** | Enterprise UI component library (`Table`, `Drawer`, `Modal`, `Timeline`, `Statistic`, `Upload`) for the Operations Console (`apps/dashboard/`). |
| **Flutter** | Google & Flutter Contributors | [flutter.dev](https://flutter.dev/) | **BSD-3-Clause** | Field capture mobile application (`apps/mobile/`). |
| **OpenStreetMap** | OpenStreetMap Contributors | [openstreetmap.org/copyright](https://www.openstreetmap.org/copyright) | **ODbL 1.0** | Base map tiles for displaying geolocated road-damage observations (`ml/nagar_ai/map_viewer.py`). Always display `© OpenStreetMap contributors`. |
| **Leaflet** | Volodymyr Agafonkin & Leaflet Contributors | [leafletjs.com](https://leafletjs.com/) | **BSD-2-Clause** | Interactive map rendering, damage-class layer toggles, and GPS accuracy uncertainty circles (`ml/nagar_ai/map_viewer.py`). |
| **FastAPI & Uvicorn** | Sebastián Ramírez & Encode OSS | [fastapi.tiangolo.com](https://fastapi.tiangolo.com/) | **MIT** / **BSD-3-Clause** | HTTP AI Intelligence Worker service (`services/ai-worker/`). |
| **Flyway** | Redgate / Flyway Contributors | [flywaydb.org](https://flywaydb.org/) | **Apache 2.0** | Versioned PostgreSQL + PostGIS database migrations (`services/core-api/`). |
| **SeaweedFS** | Chris Lu & SeaweedFS Contributors | [github.com/seaweedfs/seaweedfs](https://github.com/seaweedfs/seaweedfs) | **Apache 2.0** | Local S3-compatible object storage in `infra/docker/docker-compose.yml` (replaced MinIO due to public registry restrictions and AGPL-3.0). |
| **Rust & Serde** | Rust Foundation & Serde Contributors | [rust-lang.org](https://www.rust-lang.org/) · [serde.rs](https://serde.rs/) | **MIT / Apache 2.0** | Edge processing engine (`edge/agent/`). |

---

## 4. Citation & Contribution Notes

When publishing any NAGAR-X evaluation report, dataset card, model card, or demo:
1. Cite the exact dataset papers (e.g., Arya et al., 2022 for RDD2022) and preserve required copyright/license notices (`NOTICE` / `LICENSE` files).
2. Clearly distinguish **third-party pretrained weights/datasets** from **locally collected Nepal data and NAGAR-X work**.
3. Do not redistribute datasets or weights in violation of their license terms (especially **CC BY-SA 4.0** share-alike and **AGPL-3.0** copyleft rules).
