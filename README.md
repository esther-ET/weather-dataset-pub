# Weather Dataset Splits and Evaluation

[English](README.md) | [简体中文](README_zh.md)

This repository stores the frame and token indices and the evaluation entry
points used by the weather-domain experiments. It does **not** contain LiDAR
binaries, images, labels, calibration files, model checkpoints, or outputs.

## Data Root and Structure

The local dataset root used by the experiments is:

```text
/mnt/nvme0n1p2/data/datasets
```

Paths in the nuScenes manifests are relative to that root. For example,
`nuScenes/samples/LIDAR_TOP/...` resolves to
`/mnt/nvme0n1p2/data/datasets/nuScenes/samples/LIDAR_TOP/...`.

## Split Indexes

| Dataset | Index directory | Main counts |
|---|---|---:|
| KITTI | [`splits/kitti`](splits/kitti) | train 3,712; val 3,769; trainval 7,481 |
| STF / DENSE | [`splits/stf/pasenet`](splits/stf/pasenet) | clear 6,066; snow 3,916; fog complement 2,493 |
| nuScenes internal | [`splits/nuscenes/internal`](splits/nuscenes/internal) | train 22,499; val 2,818; test 2,813 |
| nuScenes official Val | [`splits/nuscenes/official_val`](splits/nuscenes/official_val) | all 6,019; rain 1,088 |
| nuScenes rain subset | [`splits/nuscenes/rain`](splits/nuscenes/rain) | 1,088 keyframes |

### KITTI

The experiments use the labeled KITTI train/val split, not the unlabeled
official test set. Weather point clouds reuse the same frame IDs:

- clear source: `KITTI2/object/training/velodyne/<id>.bin`
- simulated rain: `kitti_weather_random/rain_random/velodyne/<id>.bin`
- simulated fog: `kitti_weather_random/fog_random/velodyne/<id>.bin`
- simulated snow: `kitti_weather_random/snow_random/velodyne/<id>.bin`

Use [`train.txt`](splits/kitti/train.txt) for the 3,712-frame training source
and [`val.txt`](splits/kitti/val.txt) for the 3,769-frame validation source.
`trainval.txt` is included as the union reference.

### STF / DENSE PaSeNet

The STF split follows the LiDAR Snowfall Simulation split used by PaSeNet:

- clear = `train_clear` + `val_clear` + `test_clear`;
- snow = official light snow + heavy snow;
- fog = every frame in the 12,475-frame `all.txt` universe that is not clear
  or snow.

This produces a mutually exclusive three-domain partition:

| Domain | Frames | Index |
|---|---:|---|
| clear train | 3,469 | [`clear_train.txt`](splits/stf/pasenet/clear_train.txt) |
| clear val | 781 | [`clear_val.txt`](splits/stf/pasenet/clear_val.txt) |
| clear test | 1,816 | [`clear_test.txt`](splits/stf/pasenet/clear_test.txt) |
| clear total | 6,066 | [`clear.txt`](splits/stf/pasenet/clear.txt) |
| light snow | 2,512 | [`snow_light.txt`](splits/stf/pasenet/snow_light.txt) |
| heavy snow | 1,404 | [`snow_heavy.txt`](splits/stf/pasenet/snow_heavy.txt) |
| snow total | 3,916 | [`snow.txt`](splits/stf/pasenet/snow.txt) |
| fog complement | 2,493 | [`fog.txt`](splits/stf/pasenet/fog.txt) |

There is intentionally no independent rain class in this PaSeNet split. The
fog group is a complement group and should not be described as frame-level pure
fog labels.

The STF point-cloud root is `dense/training/lidar_hdl64_strongest/`.
Simulated training data used by the current experiments is under
`dense_weather_compare/`:

- `rain_lisa_raw255_v1/training/lidar_hdl64_strongest/`
- `fog_lidar_fog_sim/training/lidar_hdl64_strongest/`
- `snow_lidar_snow_sim/snowfall_simulation/gunn/`

### nuScenes

[`split_v1.json`](splits/nuscenes/internal/split_v1.json) keeps scene-level
separation and token-level frame lists:

- train: 560 scenes / 22,499 keyframes;
- val: 70 scenes / 2,818 keyframes;
- test: 70 scenes / 2,813 keyframes.

The manifest contains the original path plus rain, fog, and snow paths for each
token. The official validation token file is
[`tokens.json`](splits/nuscenes/official_val/tokens.json), with 6,019 all-Val
tokens and an embedded 1,088-token rain subset. Detailed rain metadata is also
available as CSV and JSONL in [`splits/nuscenes/rain`](splits/nuscenes/rain).

The corresponding data roots are:

- original: `nuScenes/samples/LIDAR_TOP/`
- rain: `weather-nus/Rain-Nuscenes/<00-09>/rain_velodyne/`
- fog: `weather-nus/Fog-Nuscenes/<00-09>/fog_velodyne/`
- snow: `weather-nus/Snow-Nuscenes/<00-09>/snow_velodyne/`

## Weather simulation parameters

The exact KITTI/STF simulation backends, fixed and random parameter ranges,
per-frame assignment rules, external-only commands, and output provenance are
documented in [`WEATHER_SIMULATION.md`](WEATHER_SIMULATION.md).

## Evaluation

The executable scripts are in [`evaluation/`](evaluation/). They use the
evaluation implementation from the local VAE-MAE/OpenPCDet checkout; this
repository does not vendor the detector framework or datasets.

### Fair comparison rules

1. Use the same checkpoint, class list, score threshold, NMS, and post-processing
   for every weather view.
2. Keep split IDs/tokens fixed. Weather changes the point-cloud input, not the
   labels, calibration, or frame membership.
3. Evaluate clear, rain, fog, and snow independently. Do not concatenate their
   predictions before computing AP or mAP.
4. Preserve manifest order. The local evaluators reject missing or reordered
   predictions.
5. Select checkpoints only on the designated validation split.
6. Report per-weather values first, then a macro average as an analysis summary.

All scripts accept `--project-root` if VAE-MAE is not at
`/home/ubuntu/SWW/code/VAE-MAE`. They require the same Python environment as the
main training code.

### Evaluation scripts

| Script | Purpose |
|---|---|
| [`evaluation/eval_kitti.py`](evaluation/eval_kitti.py) | Evaluate KITTI `result.pkl` files with KITTI `AP_R40`. |
| [`evaluation/eval_stf_car.py`](evaluation/eval_stf_car.py) | Evaluate STF Car 3D AP at IoU 0.5, including range bins. |
| [`evaluation/eval_nuscenes.py`](evaluation/eval_nuscenes.py) | Launch internal or official nuScenes evaluation. |

### KITTI metrics

Use [`val.txt`](splits/kitti/val.txt) for all four views. Run inference once per
weather directory through the normal OpenPCDet test path:

```bash
cd /home/ubuntu/SWW/code/VAE-MAE/tools
python test.py \
  --cfg_file cfgs/kitti_models/<weather_config>.yaml \
  --ckpt <checkpoint.pth> \
  --set DATA_CONFIG.DATA_SPLIT.test val
```

Then evaluate the generated prediction file:

```bash
cd /home/ubuntu/SWW
python weather-dataset-pub/evaluation/eval_kitti.py \
  --project-root /home/ubuntu/SWW/code/VAE-MAE \
  --gt-info /mnt/nvme0n1p2/data/datasets/KITTI2/object/kitti_infos_val.pkl \
  --predictions /path/to/result.pkl
```

The evaluator reports `bbox`, `bev`, and `3d` AP for Easy, Moderate, and Hard,
including `AP_R40`. The checkpoint-selection key is
`Car_3d/moderate_R40`. The overlap thresholds are Car IoU 0.7 and
Pedestrian/Cyclist IoU 0.5. Do not set `MIX_WEATHER_IN_TEST=True` when making a
per-weather table.

### STF metrics

Use `clear_val` only for checkpoint selection. Final groups are
`clear_test`, `fog`, and merged `snow`; `snow_light` and `snow_heavy` are
severity analyses.

| Group | Manifest | Frames | Role |
|---|---|---:|---|
| clear validation | [`clear_val.txt`](splits/stf/pasenet/clear_val.txt) | 781 | checkpoint selection |
| clear test | [`clear_test.txt`](splits/stf/pasenet/clear_test.txt) | 1,816 | final clear result |
| fog | [`fog.txt`](splits/stf/pasenet/fog.txt) | 2,493 | final fog-group result |
| light snow | [`snow_light.txt`](splits/stf/pasenet/snow_light.txt) | 2,512 | severity analysis |
| heavy snow | [`snow_heavy.txt`](splits/stf/pasenet/snow_heavy.txt) | 1,404 | severity analysis |
| merged snow | [`snow.txt`](splits/stf/pasenet/snow.txt) | 3,916 | primary snow result |

The primary project metric is:

```text
stf_car_3d_iou50_R40_0_80m
```

It is Car 3D `AP_R40` at IoU 0.5, with valid ground-truth objects restricted
to 0-80 m in LiDAR depth, averaged over Easy, Moderate, and Hard. This is the
STF protocol and is not the default KITTI Car IoU=0.7 score.

Evaluate a saved STF prediction file and obtain the full range plus 0-80 m,
0-30 m, 30-50 m, and 50-80 m results:

```bash
python weather-dataset-pub/evaluation/eval_stf_car.py \
  --project-root /home/ubuntu/SWW/code/VAE-MAE \
  --split-dir /home/ubuntu/SWW/weather-dataset-pub/splits/stf/pasenet \
  --labels-dir /mnt/nvme0n1p2/data/datasets/dense/training/gt_labels/cam_left_labels_TMP \
  --split snow \
  /path/to/result.pkl
```

The existing end-to-end driver can evaluate all groups:

```bash
cd /home/ubuntu/SWW/code/VAE-MAE/tools
python scripts/run_stf.py test <pp|pase> <method> \
  --splits clear_test fog snow_light snow_heavy snow
```

### nuScenes metrics

The internal scene holdout has 2,813 test tokens in
[`split_v1.json`](splits/nuscenes/internal/split_v1.json). It is evaluated for
`original`, `rain`, `fog`, and `snow` views:

```bash
python weather-dataset-pub/evaluation/eval_nuscenes.py \
  --project-root /home/ubuntu/SWW/code/VAE-MAE \
  internal pp mix
```

For official Val and the project-defined real-rain subset, use 6,019 and 1,088
tokens respectively:

```bash
python weather-dataset-pub/evaluation/eval_nuscenes.py \
  --project-root /home/ubuntu/SWW/code/VAE-MAE \
  official pp mix
```

The output contains official nuScenes `mAP`, `NDS`, true-positive errors
(`mATE`, `mASE`, `mAOE`, `mAVE`, `mAAE`), and per-class AP. nuScenes matches by
ground-plane center distance at 0.5, 1, 2, and 4 m; it does not use KITTI 3D
IoU AP.

### Recommended result table

| Dataset | Evaluation view | Split | Primary result | Additional analysis |
|---|---|---|---|---|
| KITTI | clear/rain/fog/snow | `val.txt` | Car 3D Moderate AP_R40 | all class/metric AP_R40 |
| STF | clear/fog/snow | `clear_test`/`fog`/`snow` | Car IoU50 AP_R40, 0-80 m | light/heavy and distance bins |
| nuScenes | original/rain/fog/snow | internal `test` | mAP and NDS | per-class AP and TP errors |

Always include the number of evaluated frames/tokens and keep `clear_val`
separate from final STF test results.

## Provenance

- KITTI lists were copied from `KITTI2/object/ImageSets/`.
- STF lists were materialized from the PaSeNet split in
  `code/LiDAR_snow_sim/splits/`; the fog list is the complement construction
  described above.
- nuScenes `split_v1.json` and official validation tokens were copied from the
  VAE-MAE experiment outputs. Absolute local prefixes were normalized to
  relative paths before publishing.

The full local path and experiment accounting are maintained in
[`VAE-MAE/docs/experiments/dataset_splits.md`](https://github.com/esther-ET/siamese-net-openpcdet/blob/main/docs/experiments/dataset_splits.md).

Upstream definitions: [KITTI object evaluation](https://www.cvlibs.net/datasets/kitti/eval_object.php?obj_benchmark=3d) and
[nuScenes detection evaluation](https://github.com/nutonomy/nuscenes-devkit/blob/master/python-sdk/nuscenes/eval/detection/README.md).
