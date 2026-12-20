# Weather Evaluation

This directory contains the evaluation protocol and executable entry points
for the split manifests in this repository. The scripts use the evaluation
implementation from the local VAE-MAE/OpenPCDet checkout; this repository does
not vendor the detector framework or the LiDAR datasets.

## Fair comparison rules

1. Use the same checkpoint, class list, score threshold, NMS, and post-processing
   for every weather view.
2. Keep the split IDs/tokens fixed. Weather changes the point-cloud input, not
   the labels, calibration, or frame membership.
3. Evaluate clear, rain, fog, and snow independently. Do not concatenate their
   predictions before computing AP or mAP.
4. Preserve manifest order. The local evaluators reject missing or reordered
   predictions.
5. Select checkpoints only on the designated validation split. Report the
   weather test groups only after model selection.
6. Report per-weather values first, then a macro average as an analysis summary.

## Scripts

| Script | Purpose |
|---|---|
| [`eval_kitti.py`](eval_kitti.py) | Evaluate OpenPCDet KITTI `result.pkl` files with KITTI `AP_R40`. |
| [`eval_stf_car.py`](eval_stf_car.py) | Evaluate STF Car 3D AP at IoU 0.5, including range bins. |
| [`eval_nuscenes.py`](eval_nuscenes.py) | Launch the project internal or official nuScenes evaluation entry point. |

All scripts accept `--project-root` when the VAE-MAE checkout is not at
`/home/ubuntu/SWW/code/VAE-MAE`. The required Python dependencies are therefore
the same as the main training/evaluation environment.

## KITTI and simulated KITTI weather

Use [`../splits/kitti/val.txt`](../splits/kitti/val.txt) for clear, rain, fog,
and snow. It contains 3,769 frame IDs. Every weather view reuses the original
KITTI labels and calibration.

The detector still needs to produce a prediction file through the normal
OpenPCDet test path. For example:

```bash
cd /home/ubuntu/SWW/code/VAE-MAE/tools
python test.py \
  --cfg_file cfgs/kitti_models/<weather_config>.yaml \
  --ckpt <checkpoint.pth> \
  --set DATA_CONFIG.DATA_SPLIT.test val
```

Then evaluate the generated `result.pkl` against the matching KITTI info file:

```bash
cd /home/ubuntu/SWW
python weather-dataset-pub/evaluation/eval_kitti.py \
  --project-root /home/ubuntu/SWW/code/VAE-MAE \
  --gt-info /mnt/nvme0n1p2/data/datasets/KITTI2/object/kitti_infos_val.pkl \
  --predictions /path/to/result.pkl
```

The script reports KITTI `bbox`, `bev`, and `3d` AP for Easy, Moderate, and
Hard, including `AP_R40`. The project checkpoint-selection key is
`Car_3d/moderate_R40`. The overlap thresholds are Car IoU 0.7 and
Pedestrian/Cyclist IoU 0.5.

To compare weather domains, run inference separately with the four input
directories and pass each prediction file to `eval_kitti.py`. Do not set
`MIX_WEATHER_IN_TEST=True` for the per-weather table.

## STF / DENSE PaSeNet

The evaluation manifests are:

| Group | Manifest | Frames | Role |
|---|---|---:|---|
| clear validation | [`clear_val.txt`](../splits/stf/pasenet/clear_val.txt) | 781 | checkpoint selection |
| clear test | [`clear_test.txt`](../splits/stf/pasenet/clear_test.txt) | 1,816 | final clear result |
| fog | [`fog.txt`](../splits/stf/pasenet/fog.txt) | 2,493 | final fog-group result |
| light snow | [`snow_light.txt`](../splits/stf/pasenet/snow_light.txt) | 2,512 | severity analysis |
| heavy snow | [`snow_heavy.txt`](../splits/stf/pasenet/snow_heavy.txt) | 1,404 | severity analysis |
| merged snow | [`snow.txt`](../splits/stf/pasenet/snow.txt) | 3,916 | primary snow result |

The fog group is the complement of clear and snow in the 12,475-frame universe;
it is not a frame-level pure-fog annotation. There is no independent real-rain
group in this PaSeNet split.

The primary metric implemented by the project is:

```text
stf_car_3d_iou50_R40_0_80m
```

It is Car 3D `AP_R40` at IoU 0.5, with valid ground-truth objects restricted
to 0-80 m in LiDAR depth, averaged over Easy, Moderate, and Hard. This is the
project STF protocol and is not the default KITTI Car IoU=0.7 score.

Run the standalone evaluator on a prediction file:

```bash
python weather-dataset-pub/evaluation/eval_stf_car.py \
  --project-root /home/ubuntu/SWW/code/VAE-MAE \
  --split-dir /home/ubuntu/SWW/weather-dataset-pub/splits/stf/pasenet \
  --labels-dir /mnt/nvme0n1p2/data/datasets/dense/training/gt_labels/cam_left_labels_TMP \
  --split snow \
  /path/to/result.pkl
```

The output contains full range plus 0-80 m, 0-30 m, 30-50 m, and 50-80 m
results, each with Easy/Moderate/Hard and their mean. Use merged `snow` in the
main table and light/heavy snow for severity analysis.

The existing end-to-end project driver can still evaluate all STF groups:

```bash
cd /home/ubuntu/SWW/code/VAE-MAE/tools
python scripts/run_stf.py test <pp|pase> <method> \
  --splits clear_test fog snow_light snow_heavy snow
```

## nuScenes

The internal scene holdout has 2,813 test tokens in
[`split_v1.json`](../splits/nuscenes/internal/split_v1.json). The project runs
the same holdout for `original`, `rain`, `fog`, and `snow` views and uses the
official nuScenes detection metrics.

```bash
python weather-dataset-pub/evaluation/eval_nuscenes.py \
  --project-root /home/ubuntu/SWW/code/VAE-MAE \
  internal pp mix
```

For official Val and the project-defined real-rain subset (6,019 and 1,088
tokens), run:

```bash
python weather-dataset-pub/evaluation/eval_nuscenes.py \
  --project-root /home/ubuntu/SWW/code/VAE-MAE \
  official pp mix
```

The output contains `mAP`, `NDS`, true-positive errors (`mATE`, `mASE`,
`mAOE`, `mAVE`, `mAAE`), and per-class AP. nuScenes matches by ground-plane
center distance at 0.5, 1, 2, and 4 m; it does not use KITTI 3D IoU AP.

## Recommended result table

| Dataset | Evaluation view | Split | Primary result | Additional analysis |
|---|---|---|---|---|
| KITTI | clear/rain/fog/snow | `val.txt` | Car 3D Moderate AP_R40 | all class/metric AP_R40 |
| STF | clear/fog/snow | `clear_test`/`fog`/`snow` | Car IoU50 AP_R40, 0-80 m | light/heavy and distance bins |
| nuScenes | original/rain/fog/snow | internal `test` | mAP and NDS | per-class AP and TP errors |

Always include the number of evaluated frames/tokens and keep `clear_val`
separate from final STF test results.

## Upstream definitions

- [KITTI object evaluation](https://www.cvlibs.net/datasets/kitti/eval_object.php?obj_benchmark=3d)
- [nuScenes detection evaluation](https://github.com/nutonomy/nuscenes-devkit/blob/master/python-sdk/nuscenes/eval/detection/README.md)
