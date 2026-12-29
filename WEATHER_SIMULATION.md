# Weather Simulation Parameters

[English](WEATHER_SIMULATION.md) | [简体中文](WEATHER_SIMULATION_zh.md) | [Main README](README.md)

This document records the simulation settings used to create the KITTI and
STF/DENSE weather views in the experiments. The intended experimental
backends are the external simulators only:

- Rain: [LISA](https://github.com/velatkilic/LISA)
- Fog: [LiDAR_fog_sim](https://github.com/MartinHahner/LiDAR_fog_sim/tree/5e220304fc05ea50dd01733df2b9064ad901da4d)
- Snow: [LiDAR_snow_sim](https://github.com/SysCV/LiDAR_snow_sim)

The orchestration code is in the separate
[`weather-process`](https://github.com/esther-ET/weather-process) repository.
This repository contains the split and evaluation metadata, not the generated
LiDAR binaries.

## Source Of Truth

| Dataset | Generation entry point | Relevant implementation |
|---|---|---|
| KITTI | `generate_all_weather.py` | `rain_simulation.py`, `fog_simulation.py`, `snow_simulation.py` |
| STF/DENSE rain | `regenerate_stf_lisa.py` | LISA backend with `raw_255` intensity |
| STF/DENSE fog | `generate_stf_weather_compare.py` | LiDAR_fog_sim-aligned backend |
| STF/DENSE snow | `prepare_stf_weather_compare.py` | Reuses existing `snowfall_simulation` outputs |

The old heuristic branches remain in the source tree for historical
comparison, but they are not part of the official external-backend protocol.
Do not use `auto` for a paper run: `auto` can fall back to the heuristic
implementation when an external package cannot be imported.

## KITTI Simulation

### Input and output

The source and weather directories used by the experiments are:

```text
source: /mnt/nvme0n1p2/data/datasets/KITTI2/object/training/velodyne
rain:   /mnt/nvme0n1p2/data/datasets/kitti_weather_random/rain_random/velodyne
fog:    /mnt/nvme0n1p2/data/datasets/kitti_weather_random/fog_random/velodyne
snow:   /mnt/nvme0n1p2/data/datasets/kitti_weather_random/snow_random/velodyne
```

Weather generation keeps the original KITTI frame ID and ground-truth label.
Only the point cloud is changed.

### Fixed severity presets

| Severity | Rain rate (mm/h) | Snowfall rate (mm/h water equivalent) | Fog visibility (m) |
|---|---:|---:|---:|
| light | 2.5 | 0.5 | 1,000 |
| moderate | 10.0 | 2.5 | 500 |
| heavy | 30.0 | 5.0 | 200 |
| extreme | 60.0 | 10.0 | 50 |

The fixed fog presets in the generator use `uniform` fog for light/moderate and
`inhomogeneous` fog for heavy/extreme. `inhomogeneous` is an extension in the
local wrapper. For a closer LiDAR_fog_sim reproduction, use
`--fog_type uniform` for every visibility level.

### Random parameter sampling

With `--random_params`, one parameter is sampled independently for every
frame:

| Weather | Range | `uniform` | `log` | `category` |
|---|---|---|---|---|
| Rain | 1--80 mm/h | uniform in the range | log-uniform | equal category probability, then uniform inside category |
| Snow | 0.5--10 mm/h | uniform in the range | log-uniform | equal category probability, then uniform inside category |
| Fog | 30--2,000 m visibility | uniform in the range | log-uniform | equal category probability, then uniform inside category |

The category intervals are:

```text
rain: light 1--5, moderate 5--20, heavy 20--50, extreme 50--80 mm/h
snow: light 0.5--1, moderate 1--4, heavy 4--7, extreme 7--10 mm/h
fog:  dense 30--200, thick 200--500, moderate 500--1,000,
      light 1,000--2,000 m visibility
```

The current random KITTI protocol is `log` sampling with `seed=42` unless an
experiment explicitly specifies another seed. The actual per-frame values are
written next to the output directory as `*_params.txt` and `*_params.npy`.

### External-only KITTI command

Use explicit backend names and paths so that a missing external dependency
causes an error instead of silently selecting a heuristic fallback:

```bash
cd /home/ubuntu/SWW/code/weather-process
python generate_all_weather.py \
  --input_dir /mnt/nvme0n1p2/data/datasets/KITTI2/object/training/velodyne \
  --output_dir /mnt/nvme0n1p2/data/datasets/kitti_weather_random \
  --weather rain snow fog \
  --random_params --sample_mode log --seed 42 \
  --rain_backend lisa \
  --lisa_path /home/ubuntu/SWW/code/LiDAR_snow_sim/lib/LISA \
  --snow_backend lidar_snow_sim \
  --lidar_snow_sim_path /home/ubuntu/SWW/code/LiDAR_snow_sim \
  --fog_type uniform \
  --particle_model gunn \
  --rainfall_rate_levels 2 8 17 34 70 \
  --rainfall_level_sampling balanced
```

The rain backend passes the sampled rain rate in mm/h to LISA. The fog backend
uses `alpha = ln(20) / visibility`, applies hard-target attenuation and uses
the local LiDAR_fog_sim integral lookup tables for soft returns. The snow
backend calls `tools/snowfall/simulation.py` from LiDAR_snow_sim.

### Snow-specific parameters

The LiDAR_snow_sim call uses these wrapper defaults unless overridden:

| Parameter | Value | Meaning |
|---|---:|---|
| `particle_model` | `gunn` | Gunn particle distribution |
| `beam_divergence` | `0.35` degrees | Total beam opening angle |
| `noise_floor` | `0.7` | LiDAR_snow_sim noise floor |
| `only_camera_fov` | false | Keep the full LiDAR scan |
| `lidar_parallel_backend` | `thread` | Per-channel parallel backend |
| `channel_mode` | `infer` | Infer HDL-64 rings from elevation for KITTI Nx4 input |
| `num_lasers` | 64 | Number of inferred channels |
| `fov_down_deg` | `-24.8` | Lower vertical FOV bound |
| `fov_up_deg` | `2.0` | Upper vertical FOV bound |

The snow rate is converted to a target particle rainfall-rate profile and the
nearest precomputed `gunn_*` particle profile is selected. With
`rainfall_level_sampling=balanced`, the five nominal levels
`[2, 8, 17, 34, 70]` are sampled more evenly before the nearest profile is
selected. `nearest` instead maps directly from the requested snow rate.

## STF / DENSE Simulation

### Training source and split

The simulation source is the 3,469-frame PaSeNet clear training split:

```text
source: /mnt/nvme0n1p2/data/datasets/dense/training/lidar_hdl64_strongest
split:  code/weather-process-new/data/stf_pasenet_splits/clear_train.txt
```

The generated or prepared roots are:

```text
rain: /mnt/nvme0n1p2/data/datasets/dense_weather_compare/rain_lisa_raw255_v1
fog:  /mnt/nvme0n1p2/data/datasets/dense_weather_compare/fog_lidar_fog_sim
snow: /mnt/nvme0n1p2/data/datasets/dense_weather_compare/snow_lidar_snow_sim
```

### STF rain

`regenerate_stf_lisa.py` uses the external LISA backend explicitly:

```text
backend = lisa
lidar_intensity_mode = raw_255
source shape = Nx5
output shape = Nx5
```

The fifth channel is copied from the original DENSE point cloud. LISA operates
on the first four values and the wrapper writes the simulated intensity back
in the raw `[0, 255]` domain. The per-frame rain rates are stored in
`dense_weather_compare/assignments/rain_params.csv` and are sampled
log-uniformly in `[1, 80]` mm/h using the prepared assignment seed.

### STF fog

`generate_stf_weather_compare.py` uses `backend=lidar_fog_sim` with one
visibility value per frame:

```text
fog_type = uniform
visibility range = 30--2,000 m, log-uniform assignment
alpha = ln(20) / visibility
hard target attenuation = enabled
soft return lookup table = enabled when available
noise = 10
noise_variant = v1
gain = false
```

The assignments are recorded in
`dense_weather_compare/assignments/fog_params.csv`. In the current 3,469-frame
table, every row uses `fog_type=uniform`.

### STF snow

The current `snow_lidar_snow_sim` training root intentionally reuses the
precomputed LiDAR_snow_sim output instead of regenerating new bins:

```text
snow_lidar_snow_sim/training/lidar_hdl64_strongest
  -> dense/training/lidar_hdl64_strongest
snow_lidar_snow_sim/snowfall_simulation
  -> dense/snowfall_simulation
```

The available external snow output is organized under:

```text
dense/snowfall_simulation/gunn/lidar_hdl64_strongest_rainrate_{2,8,17,34,70}
```

`assignments/snow_params.csv` records the intended per-frame metadata used by
the comparison preparation: `particle_model=gunn`, snowfall rates
`[0.5, 1.0, 1.5, 2.0, 2.5]` mm/h, and the corresponding terminal velocities.
Because the current STF snow directory is a symlink to an existing simulation,
this CSV is an assignment record, not proof that the linked files were freshly
regenerated with those exact values.

### STF output and intensity convention

All three prepared STF method roots preserve the DENSE calibration, labels,
planes, and frame IDs. Rain and fog have 3,469 prepared training point clouds;
the snow method reuses the existing snowfall tree. STF files are five-channel
`float32` point clouds: `x, y, z, intensity, channel`.

## Reproducibility Checklist

1. Use the split files in this repository and keep frame order unchanged.
2. Use explicit external backends; never use `auto` for the final run.
3. Record the random seed and keep the generated `*_params.txt` or assignment
   CSV beside the output.
4. Keep labels, calibration, and frame IDs from the clear source.
5. Report the exact fog type, intensity convention, particle model, and snow
   profile selection rule.

## What Is Not Part Of The Official Protocol

`rain_backend=heuristic`, `snow_backend=heuristic`, `fog_backend=heuristic`,
and any automatic fallback are historical baselines only. They should not be
described as LISA, LiDAR_fog_sim, or LiDAR_snow_sim results.
