# GGE Model Candidate Registry

**Reviewed:** 2026-12-20  
**Status:** Research watchlist only. No weights have been downloaded, loaded, fine-tuned or benchmarked by GGE.

The machine-learning stack is model-agnostic. This catalogue records candidate model revisions and separates code, weights, training-data and third-party licences. A permissive weight licence does not automatically clear training-data rights, commercial use, hosted inference terms or redistribution of dependencies.

## Current candidates

| Model | Main role | Weight licence | Material constraint | GGE status |
|---|---|---|---|---|
| Microsoft Aurora 1.5 | Weather, air-pollution and ocean-wave forecasting | MIT metadata on upstream model repository | Upstream README asks commercial applicants to contact Microsoft; 0.25-degree forecasts need local calibration and ensemble verification | Research watchlist |
| IBM/NASA Prithvi-EO-2.0-600M-TL | Multitemporal multispectral Earth-observation representation | Apache-2.0 model repository metadata | HLS V2 training data and six-band sensor harmonisation; regional and temporal holdouts required | Research watchlist |
| IBM/ESA TerraMind 1.0 tiny | Multimodal Earth-observation representation and cross-modal generation research | Apache-2.0 model-card metadata | TerraMesh is CC-BY-SA-4.0 with source-specific terms (including rights-reserved Copernicus WorldDEM); ~212 MB checkpoint, no GGE device benchmark | Research watchlist |
| KAIST GeoCore-9B | Geospatially conditioned synthetic optical imagery | Apache-2.0 weights and code | Git-10M training data is CC BY-NC-ND 4.0; inference reference reports more than approximately 41 GB parameter memory before activations | Research watchlist |

## Important licence distinctions

- Aurora's code and Hugging Face model repository are marked MIT. Its upstream README separately directs commercial applicants to contact Microsoft. GGE must obtain clarity before a commercial deployment.
- Prithvi's model repository is marked Apache-2.0. HLS data, fine-tuning datasets and dependencies retain their own terms.
- GeoCore-9B's code and released weights are Apache-2.0, but Git-10M is CC BY-NC-ND 4.0 and restricts retraining to non-commercial use. The DINOv3-Sat teacher used during GSA training has separate terms. The bundled Apache-2.0 VAE must not be replaced with the differently licensed FLUX.2-dev VAE.
- Upstream licences and model cards are evidence, not legal advice or a substitute for reviewing exact artefacts and terms at acquisition time.

## Mandatory GGE evaluation gates

Every candidate remains non-production until it has:

1. An immutable model and weight revision, verified SHA-256 and software bill of materials.
2. A data card recording source datasets, licences, spatial/temporal coverage, sensor bands, preprocessing and known gaps.
3. Spatially blocked and temporally held-out Botswana/SADC tests; no random pixel split that leaks neighbouring scenes or future observations.
4. Baselines, task-appropriate metrics, confidence calibration, uncertainty intervals and subgroup/region performance.
5. Missing-data, cloud, sensor-shift, extreme-event and distribution-drift tests.
6. Hardware, memory, latency, energy and offline-device benchmarks.
7. A model card, provenance record, rollback version and human approval.

Generated imagery is synthetic, never an observed acquisition. Forecasts and classifications are decision support, not authoritative measurements or safety-critical navigation instructions.

## Upstream evidence

- Aurora [release history](https://github.com/microsoft/aurora/releases), [model documentation](https://github.com/microsoft/aurora/blob/main/docs/models.md), [code licence](https://github.com/microsoft/aurora/blob/main/LICENSE.txt), [weights repository](https://huggingface.co/microsoft/aurora).
- Prithvi [600M-TL weights and model card](https://huggingface.co/ibm-nasa-geospatial/Prithvi-EO-2.0-600M-TL), [project repository](https://github.com/NASA-IMPACT/Prithvi-EO-2.0), [paper](https://arxiv.org/abs/2412.02732).
- GeoCore-9B [code and technical details](https://github.com/KAIST-VICLab/GeoCore-9B), [weights and model card](https://huggingface.co/JeonghyeokDo/GeoCore-9B), [Git-10M dataset](https://huggingface.co/datasets/lcybuaa/Git-10M).

The machine-readable catalogue is catalog/models.json. Tests validate its structure and licensing separation; they do not validate model accuracy, legal clearance or operational suitability.


### MyceliaNet (source-only research prototype; not approved for deployment)

MyceliaNet was supplied as a compact PyTorch concept on 18 December 2026. No upstream repository, immutable source revision, code licence, pretrained checkpoint, training dataset or dataset licence accompanied it. The prototype is therefore recorded in `catalog/models.json` as `research_prototype_source_only`, with no weights URI and no commercial clearance.

The reference configuration actually defines **1,936 trainable parameters**, not fewer than 1,500: 1,056 values in ternary-quantised layers and 880 parameters that remain FP32. The code retains FP32 master parameters and calls floating-point `F.linear`; no 1.58-bit packing or low-bit inference kernel is present. The adaptive recurrent update can use an explicit-Euler factor as high as 5, which can be unstable for the stated first-order leak equation. The FFT score is a domain-specific signal diagnostic, not a proof of synthetic/real authenticity. Mid-term memory is currently written unconditionally, and Python sorted-list LTM insertion/search are O(N), not B-tree operations.

GGE has registered the candidate for research only. It is not connected to the scalar AI Orchestra `ModelSignal` contract, because its output is multi-class probabilities, uncertainty, abstention and recurrent state. Do not use it to approve data provenance, persist observations, control navigation or replace deterministic evidence checks.

See [MyceliaNet research review and staged integration plan](MYCELIANET_RESEARCH_REVIEW.md) for the component-by-component audit, research references, corrected footprint, training/evaluation gates and blockers.



### TerraMind 1.0 tiny — research candidate reviewed 2026-12-20

TerraMind is a dual-scale multimodal Earth-observation encoder-decoder that combines pixel-level and token-level representations and supports cross-modal generation. The tiny checkpoint is listed at approximately 212 MB and is marked Apache-2.0 on its Hugging Face model card; the IBM/ESA code repository is Apache-2.0. This is materially smaller than the 300M/600M Prithvi checkpoints, but GGE has not benchmarked it on ARM, Android, laptop or server hardware.

The upstream TerraMesh dataset card reports 9,018,929 rows, approximately 17 TB total, and modalities including Sentinel-1 GRD/RTC, Sentinel-2 L1C/L2A/RGB, DEM, NDVI and land cover. Its dataset-level licence is CC-BY-SA-4.0. The card identifies source datasets with separate terms: SSL4EO-S12 CC-BY-4.0, MajorTOM-Core CC-BY-SA-4.0, LULC sources CC-BY-4.0, and Copernicus WorldDEM-30 with rights reserved. The model-weight licence does not replace this source-level rights review.

The dataset card also reports that 85% of Sentinel-1 and Sentinel-2 timestamps are within one week, while approximately 1% differ by more than one year. In August 2026 the publisher added a 5 km buffer around validation grid cells and removed intersecting training samples (less than 2%) to reduce spatial leakage. These facts make temporal alignment, spatially blocked holdouts and leakage controls mandatory for GGE evaluation.

The upstream model card reports PANGAEA benchmark results and describes the tiny/small variants as lower-compute options; these are upstream claims, not GGE results. No weights, dataset shards or tokenizer were downloaded, and no inference or fine-tuning was run. Keep the candidate at `research_watchlist`, `gge_status=not_evaluated`, and `production_eligible=false` until the evaluation and legal gates in `catalog/models.json` are completed.

Evidence:
- [TerraMind tiny model card and Apache-2.0 metadata](https://huggingface.co/ibm-esa-geospatial/TerraMind-1.0-tiny)
- [IBM/ESA TerraMind code repository and Apache-2.0 licence](https://github.com/IBM/terramind)
- [TerraMesh dataset card and CC-BY-SA-4.0 licence](https://huggingface.co/datasets/ibm-esa-geospatial/TerraMesh)
- [TerraMind paper, ICCV 2025](https://arxiv.org/abs/2504.11171)
- [TerraMesh paper, CVPR Workshops 2025](https://arxiv.org/abs/2504.11172)
