# Weather Evaluation Protocol

This protocol is the code-backed evaluation definition for the split files in
this repository. It is intended for fair comparison of clear, rain, fog, and
snow domains, including real and simulated LiDAR.

## Rules for a fair comparison

1. Use the same checkpoint, class list, score threshold, NMS, and post-processing
   for every weather view being compared.
2. Keep the split IDs/tokens fixed. Weather changes the point-cloud input, not
   the ground-truth labels, calibration, or frame membership.
3. Evaluate each weather view independently. Do not concatenate clear, rain,
   fog, and snow predictions before computing AP/mAP.
4. Preserve the order in the split manifest. The local evaluators reject
   missing or reordered predictions.
5. Select checkpoints only on the designated validation split. The weather
   test groups are for final reporting and should not be used for model
   selection.
6. Report per-weather numbers first, followed by a macro average across
   weather domains. A macro average is an analysis summary, not an official
   dataset score.

## Quick reference

| Dataset | Evaluation groups | Primary metric used by this project | Evaluator |
|---|---|---|---|
| KITTI weather | `val.txt` (3,769 frames) for clear/rain/fog/snow | `Car_3d/moderate_R40` for checkpoint selection; report full KITTI AP_R40 | OpenPCDet KITTI evaluator |
| STF / DENSE | `clear_test`, `fog`, `snow_light`, `snow_heavy`, `snow` | `stf_car_3d_iou50_R40_0_80m` | `scripts/eval_stf_car.py` and `STFDataset.evaluation` |
| nuScenes internal | `split_v1.json` `test` (2,813 tokens) for original/rain/fog/snow | official `mAP` and `NDS` | nuScenes devkit through `WeatherNuScenes` |
| nuScenes official Val | all 6,019 tokens and the 1,088-token rain subset | official `mAP` and `NDS` | `scripts/nus_real_val.py` |

## KITTI and simulated KITTI weather

### Split and input

Use [`splits/kitti/val.txt`](splits/kitti/val.txt) for all four views. The
same 3,769 frame IDs use the original KITTI labels and calibration files:

- clear: `KITTI2/object/training/velodyne/<id>.bin`
- rain: `kitti_weather_random/rain_random/velodyne/<id>.bin`
- fog: `kitti_weather_random/fog_random/velodyne/<id>.bin`
- snow: `kitti_weather_random/snow_random/velodyne/<id>.bin`

Run inference once per view with the weather directory selected in the config.
For example, from `VAE-MAE/tools`:

```bash
python test.py \
  --cfg_file cfgs/kitti_models/<weather_config>.yaml \
  --ckpt <checkpoint.pth> \
  --set DATA_CONFIG.DATA_SPLIT.test val
```

The exact config controls the input directory. Do not set
`MIX_WEATHER_IN_TEST=True` when reporting per-weather scores.

### Metrics

The local evaluator reports KITTI `bbox`, `bev`, and `3d` AP at Easy,
Moderate, and Hard difficulty, in both the legacy 11-point form and `AP_R40`.
The standard overlap thresholds in this evaluator are:

- Car: 3D/BEV IoU 0.7;
- Pedestrian and Cyclist: 3D/BEV IoU 0.5.

The project checkpoint-selection metric is:

```text
Car_3d/moderate_R40
```

For a final weather-domain table, report at least `Car_3d/moderate_R40` for
clear, rain, fog, and snow, and also report the complete Car/Pedestrian/Cyclist
3D AP_R40 table when the detector supports all three classes. Do not average
KITTI AP with STF or nuScenes scores.

## STF / DENSE PaSeNet protocol

### Evaluation groups

The PaSeNet split is evaluated as four weather groups, with snow optionally
shown at two granularities:

| Group | Manifest | Frames | Role |
|---|---|---:|---|
| clear validation | [`clear_val.txt`](splits/stf/pasenet/clear_val.txt) | 781 | checkpoint selection only |
| clear test | [`clear_test.txt`](splits/stf/pasenet/clear_test.txt) | 1,816 | final clear-domain result |
| fog | [`fog.txt`](splits/stf/pasenet/fog.txt) | 2,493 | final fog-group result |
| light snow | [`snow_light.txt`](splits/stf/pasenet/snow_light.txt) | 2,512 | snow severity analysis |
| heavy snow | [`snow_heavy.txt`](splits/stf/pasenet/snow_heavy.txt) | 1,404 | snow severity analysis |
| merged snow | [`snow.txt`](splits/stf/pasenet/snow.txt) | 3,916 | primary snow-domain result |

The fog group is the complement of clear and snow in the 12,475-frame universe;
it is not a frame-level pure-fog annotation. There is no independent real-rain
group in this PaSeNet split.

### Primary metric

The project primary STF metric is:

```text
stf_car_3d_iou50_R40_0_80m
```

It is Car 3D `AP_R40` at IoU 0.5, with valid ground-truth objects restricted
to 0-80 m in LiDAR depth, averaged over Easy, Moderate, and Hard. This is a
custom STF protocol implemented in the repository and should be named
explicitly in a paper or table. It is not the default KITTI Car IoU=0.7 score.

The auxiliary metric is:

```text
stf_mean_3d_moderate_R40
```

This is the mean of the three-class (`Car`, `Pedestrian`, `Cyclist`) Moderate
3D `AP_R40` values under the normal KITTI overlap thresholds. It is useful for
checking whether a method improves only the Car class.

### Commands

The existing STF driver evaluates all groups with the project metric:

```bash
cd /home/ubuntu/SWW/code/VAE-MAE/tools
python scripts/run_stf.py test <pp|pase> <method> \
  --splits clear_test fog snow_light snow_heavy snow
```

For a saved OpenPCDet prediction file, the standalone evaluator also reports
the full range and distance bins 0-80 m, 0-30 m, 30-50 m, and 50-80 m:

```bash
python scripts/eval_stf_car.py \
  --split snow \
  /path/to/result.pkl
```

The output contains Easy/Moderate/Hard and their mean for each distance bin.
For the main table use the merged `snow` score; use light/heavy snow and the
distance bins as robustness analysis.

## nuScenes protocol

### Internal scene holdout

Use [`split_v1.json`](splits/nuscenes/internal/split_v1.json). Scene-level
separation gives 560 train scenes / 22,499 tokens, 70 validation scenes / 2,818
tokens, and 70 test scenes / 2,813 tokens. The internal test should be run four
times with the same token list and views `original`, `rain`, `fog`, and `snow`.

From `VAE-MAE/tools`:

```bash
python scripts/run_nus_weather.py test <pp|pase> <method>
```

This driver already loops over the four views and uses the internal `test`
scene holdout. The current training driver selects a checkpoint by `mAP`.

### Official validation and real rain

Use [`splits/nuscenes/official_val/tokens.json`](splits/nuscenes/official_val/tokens.json)
for 6,019 official validation tokens. The rain subset contains 1,088 tokens in
27 scenes and excludes the `is_after_rain=True` entries from the project rain
metadata. It is a project-defined subset of official Val, not an independent
official nuScenes split.

```bash
python scripts/nus_real_val.py <pp|pase> <method>
```

The script writes separate JSON files for `all` and `rain` for every evaluated
stage. Use the same checkpoint and compare `all` versus `rain`; do not add the
rain count to the all-Val count.

### Metrics

nuScenes uses the official detection devkit, not KITTI IoU AP. The main metrics
are:

- `mAP`: mean AP over the ten detection classes, matched by ground-plane center
  distance at 0.5, 1, 2, and 4 m;
- `NDS`: the official weighted aggregate of mAP and the five true-positive
  errors;
- true-positive errors: translation (`mATE`), scale (`mASE`), orientation
  (`mAOE`), velocity (`mAVE`), and attribute (`mAAE`);
- per-class AP, which should be retained in the result JSON for diagnosis.

Report both `mAP` and `NDS` for every view. The result JSON also contains the
true-positive errors and per-class distance AP values. A weather macro average
may be added for analysis, but it is not an official nuScenes metric.

## Recommended result table

For each model or training method, keep one row per weather domain:

| Dataset | Training setting | Evaluation view | Split | Primary score | Auxiliary / analysis |
|---|---|---|---|---:|---|
| KITTI | ... | clear/rain/fog/snow | `val.txt` | Car 3D Moderate AP_R40 | all class/metric AP_R40 |
| STF | ... | clear/fog/snow | `clear_test`/`fog`/`snow` | Car 3D IoU50 AP_R40 0-80 m | light/heavy, distance bins, 3-class Moderate |
| nuScenes | ... | original/rain/fog/snow | internal `test` | mAP, NDS | per-class AP, TP errors |

Always include the number of evaluated frames/tokens in the table and keep
`clear_val` separate from final STF test results.

## Source implementations

- KITTI evaluator: `code/VAE-MAE/pcdet/datasets/kitti/kitti_object_eval_python/eval.py`
- STF evaluator: `code/VAE-MAE/pcdet/datasets/kitti/stf_dataset.py` and
  `code/VAE-MAE/tools/scripts/eval_stf_car.py`
- STF experiment driver: `code/VAE-MAE/tools/scripts/run_stf.py`
- nuScenes wrapper: `code/VAE-MAE/pcdet/datasets/nuscenes/weather_benchmark.py`
- official-Val analysis: `code/VAE-MAE/tools/scripts/nus_real_val.py`

For the upstream definitions, see the [KITTI object evaluation page](https://www.cvlibs.net/datasets/kitti/eval_object.php?obj_benchmark=3d)
and the [nuScenes detection evaluation README](https://github.com/nutonomy/nuscenes-devkit/blob/master/python-sdk/nuscenes/eval/detection/README.md).
