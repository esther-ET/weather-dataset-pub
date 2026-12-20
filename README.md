# Weather Dataset Splits

This repository stores the frame and token indices used by the weather-domain
experiments. It does **not** contain LiDAR binaries, images, labels, calibration
files, or model outputs.

The local dataset root used by the experiments is:

```text
/mnt/nvme0n1p2/data/datasets
```

Paths inside the nuScenes manifests are relative to that root. For example,
`nuScenes/samples/LIDAR_TOP/...` resolves to
`/mnt/nvme0n1p2/data/datasets/nuScenes/samples/LIDAR_TOP/...`.

## Split Indexes

See [`evaluation/README.md`](evaluation/README.md) for the code-backed evaluation
protocol, executable scripts, metrics, and reproducible commands for KITTI,
STF/DENSE, and nuScenes.

| Dataset | Index directory | Main counts |
|---|---|---:|
| KITTI | [`splits/kitti`](splits/kitti) | train 3,712; val 3,769; trainval 7,481 |
| STF / DENSE | [`splits/stf/pasenet`](splits/stf/pasenet) | clear 6,066; snow 3,916; fog complement 2,493 |
| nuScenes internal | [`splits/nuscenes/internal`](splits/nuscenes/internal) | train 22,499; val 2,818; test 2,813 |
| nuScenes official Val | [`splits/nuscenes/official_val`](splits/nuscenes/official_val) | all 6,019; rain 1,088 |
| nuScenes rain subset | [`splits/nuscenes/rain`](splits/nuscenes/rain) | 1,088 keyframes |

### KITTI

The experiment uses the labeled KITTI train/val split, not the unlabeled
official test set. Weather point clouds reuse the same frame IDs:

- clear source: `KITTI2/object/training/velodyne/<id>.bin`
- simulated rain: `kitti_weather_random/rain_random/velodyne/<id>.bin`
- simulated fog: `kitti_weather_random/fog_random/velodyne/<id>.bin`
- simulated snow: `kitti_weather_random/snow_random/velodyne/<id>.bin`

Use [`train.txt`](splits/kitti/train.txt) for the 3,712-frame training source
and [`val.txt`](splits/kitti/val.txt) for the 3,769-frame validation source.
`trainval.txt` is included as the union reference.

### STF / DENSE PaSeNet Split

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
fog group is a complement group and should not be described as frame-level
pure fog labels.

The STF point-cloud root is
`dense/training/lidar_hdl64_strongest/`. Simulated training data used by the
current experiments is under `dense_weather_compare/`:

- `rain_lisa_raw255_v1/training/lidar_hdl64_strongest/`
- `fog_lidar_fog_sim/training/lidar_hdl64_strongest/`
- `snow_lidar_snow_sim/snowfall_simulation/gunn/`

### nuScenes

[`split_v1.json`](splits/nuscenes/internal/split_v1.json) keeps scene-level
separation and token-level frame lists. Its internal split is:

- train: 560 scenes / 22,499 keyframes;
- val: 70 scenes / 2,818 keyframes;
- test: 70 scenes / 2,813 keyframes.

The manifest contains the original path plus the rain, fog, and snow weather
path for each token. The official validation token file is
[`tokens.json`](splits/nuscenes/official_val/tokens.json), with 6,019 all-Val
tokens and an embedded 1,088-token rain subset. The detailed rain metadata is
also available as CSV and JSONL in [`splits/nuscenes/rain`](splits/nuscenes/rain).

The corresponding data roots are:

- original: `nuScenes/samples/LIDAR_TOP/`
- rain: `weather-nus/Rain-Nuscenes/<00-09>/rain_velodyne/`
- fog: `weather-nus/Fog-Nuscenes/<00-09>/fog_velodyne/`
- snow: `weather-nus/Snow-Nuscenes/<00-09>/snow_velodyne/`

## Provenance

- KITTI lists were copied from `KITTI2/object/ImageSets/`.
- STF lists were materialized from the PaSeNet split in
  `code/LiDAR_snow_sim/splits/`; the fog list is the complement construction
  described above.
- nuScenes `split_v1.json` and official validation tokens were copied from the
  VAE-MAE experiment outputs. Absolute local dataset prefixes were normalized
  to relative paths before publishing.

The full local path and experiment accounting are maintained in
[`VAE-MAE/docs/experiments/dataset_splits.md`](https://github.com/esther-ET/siamese-net-openpcdet/blob/main/docs/experiments/dataset_splits.md).
