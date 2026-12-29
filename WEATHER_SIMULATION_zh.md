# 天气模拟参数与生成方式

[English](WEATHER_SIMULATION.md) | [简体中文](WEATHER_SIMULATION_zh.md) | [主 README](README_zh.md)

本文档记录 KITTI 和 STF/DENSE 天气域实验中使用的模拟参数、外部后端、
采样规则和输出目录。正式实验只使用外部模拟方法：

- 雨：[LISA](https://github.com/velatkilic/LISA)
- 雾：[LiDAR_fog_sim](https://github.com/MartinHahner/LiDAR_fog_sim/tree/5e220304fc05ea50dd01733df2b9064ad901da4d)
- 雪：[LiDAR_snow_sim](https://github.com/SysCV/LiDAR_snow_sim)

天气生成的编排代码位于单独的
[`weather-process`](https://github.com/esther-ET/weather-process) 仓库。
本仓库保存数据划分和评测元数据，不包含生成后的 LiDAR 二进制文件。

## 参数来源

| 数据集 | 生成入口 | 相关实现 |
|---|---|---|
| KITTI | `generate_all_weather.py` | `rain_simulation.py`、`fog_simulation.py`、`snow_simulation.py` |
| STF/DENSE 雨 | `regenerate_stf_lisa.py` | LISA 后端，使用 `raw_255` 强度 |
| STF/DENSE 雾 | `generate_stf_weather_compare.py` | 对齐 LiDAR_fog_sim 的后端 |
| STF/DENSE 雪 | `prepare_stf_weather_compare.py` | 复用已有 `snowfall_simulation` 结果 |

源代码中仍保留以前的 heuristic 分支，便于历史对比，但它们不属于正式
的外部后端协议。正式论文实验不要使用 `auto`：当外部库导入失败时，
`auto` 可能静默回退到 heuristic 实现。

## KITTI 模拟

### 输入和输出

实验使用的原始点云和天气点云目录为：

```text
原始：/mnt/nvme0n1p2/data/datasets/KITTI2/object/training/velodyne
雨：  /mnt/nvme0n1p2/data/datasets/kitti_weather_random/rain_random/velodyne
雾：  /mnt/nvme0n1p2/data/datasets/kitti_weather_random/fog_random/velodyne
雪：  /mnt/nvme0n1p2/data/datasets/kitti_weather_random/snow_random/velodyne
```

天气模拟保持原始 KITTI 帧 ID 和 GT 标注不变，只修改点云。

### 固定强度参数

| 强度 | 雨强 (mm/h) | 降雪率 (mm/h 水当量) | 雾能见度 (m) |
|---|---:|---:|---:|
| light | 2.5 | 0.5 | 1,000 |
| moderate | 10.0 | 2.5 | 500 |
| heavy | 30.0 | 5.0 | 200 |
| extreme | 60.0 | 10.0 | 50 |

生成器中的固定雾参数对 light/moderate 使用 `uniform`，对 heavy/extreme
使用 `inhomogeneous`。其中 `inhomogeneous` 是本地 wrapper 的扩展。为了
更接近原始 LiDAR_fog_sim，正式外部方法建议所有能见度都使用
`--fog_type uniform`。

### 随机参数采样

使用 `--random_params` 时，每帧独立采样一个天气参数：

| 天气 | 范围 | `uniform` | `log` | `category` |
|---|---|---|---|---|
| 雨 | 1--80 mm/h | 区间均匀 | 对数均匀 | 等概率选类别，再在类别内均匀 |
| 雪 | 0.5--10 mm/h | 区间均匀 | 对数均匀 | 等概率选类别，再在类别内均匀 |
| 雾 | 30--2,000 m 能见度 | 区间均匀 | 对数均匀 | 等概率选类别，再在类别内均匀 |

类别区间为：

```text
雨：light 1--5，moderate 5--20，heavy 20--50，extreme 50--80 mm/h
雪：light 0.5--1，moderate 1--4，heavy 4--7，extreme 7--10 mm/h
雾：dense 30--200，thick 200--500，moderate 500--1,000，
    light 1,000--2,000 m 能见度
```

当前 KITTI 随机协议默认使用 `log` 采样和 `seed=42`，除非实验明确指定
其他 seed。每帧实际采到的参数会写在输出目录旁边的 `*_params.txt` 和
`*_params.npy` 中。

### 只使用外部后端的 KITTI 命令

正式运行时显式指定后端和路径。这样外部依赖缺失时会直接报错，而不会
偷偷切换到 heuristic：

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

雨后端把每帧采样的雨强（mm/h）传给 LISA。雾后端使用
`alpha = ln(20) / visibility`，进行 hard target 衰减，并使用本地
LiDAR_fog_sim 积分查表生成 soft return。雪后端调用 LiDAR_snow_sim 的
`tools/snowfall/simulation.py`。

### 雪模拟专用参数

除非显式覆盖，LiDAR_snow_sim wrapper 使用以下参数：

| 参数 | 值 | 含义 |
|---|---:|---|
| `particle_model` | `gunn` | Gunn 雪粒子分布 |
| `beam_divergence` | `0.35` 度 | 激光束总开角 |
| `noise_floor` | `0.7` | LiDAR_snow_sim 噪声下限 |
| `only_camera_fov` | false | 保留完整 LiDAR 扫描 |
| `lidar_parallel_backend` | `thread` | 通道级并行后端 |
| `channel_mode` | `infer` | KITTI Nx4 输入时按仰角推断 HDL-64 线束 |
| `num_lasers` | 64 | 推断线束数 |
| `fov_down_deg` | `-24.8` | 垂直 FOV 下界 |
| `fov_up_deg` | `2.0` | 垂直 FOV 上界 |

降雪率会先转换为目标粒子降雨率，再选择最近的预计算 `gunn_*` 粒子
profile。使用 `rainfall_level_sampling=balanced` 时，名义档位
`[2, 8, 17, 34, 70]` 会先尽量均衡地采样，再选择最近 profile；使用
`nearest` 时则直接根据请求的雪强映射。

## STF / DENSE 模拟

### 训练源和划分

模拟源是 PaSeNet 的 3,469 帧晴天训练划分：

```text
原始点云：/mnt/nvme0n1p2/data/datasets/dense/training/lidar_hdl64_strongest
划分文件：code/weather-process-new/data/stf_pasenet_splits/clear_train.txt
```

已生成或准备好的根目录为：

```text
雨：/mnt/nvme0n1p2/data/datasets/dense_weather_compare/rain_lisa_raw255_v1
雾：/mnt/nvme0n1p2/data/datasets/dense_weather_compare/fog_lidar_fog_sim
雪：/mnt/nvme0n1p2/data/datasets/dense_weather_compare/snow_lidar_snow_sim
```

### STF 雨天

`regenerate_stf_lisa.py` 显式使用外部 LISA：

```text
backend = lisa
lidar_intensity_mode = raw_255
输入形状 = Nx5
输出形状 = Nx5
```

第五维 channel 从原始 DENSE 点云复制。LISA 处理前四维，wrapper 再把
模拟后的强度写回原始 `[0, 255]` 强度域。每帧雨强位于
`dense_weather_compare/assignments/rain_params.csv`，由准备脚本在
`[1, 80]` mm/h 内按对数均匀方式分配。

### STF 雾天

`generate_stf_weather_compare.py` 使用 `backend=lidar_fog_sim`，每帧一个
能见度参数：

```text
fog_type = uniform
能见度范围 = 30--2,000 m，按对数均匀分配
alpha = ln(20) / visibility
hard target 衰减 = 开启
soft return 积分查表 = 有表时开启
noise = 10
noise_variant = v1
gain = false
```

参数记录在 `dense_weather_compare/assignments/fog_params.csv`。当前
3,469 帧记录中，所有行的 `fog_type=uniform`。

### STF 雪天

当前 `snow_lidar_snow_sim` 训练目录有意复用已经生成好的
LiDAR_snow_sim 结果，没有重新生成新的 bin：

```text
snow_lidar_snow_sim/training/lidar_hdl64_strongest
  -> dense/training/lidar_hdl64_strongest
snow_lidar_snow_sim/snowfall_simulation
  -> dense/snowfall_simulation
```

现有外部雪结果位于：

```text
dense/snowfall_simulation/gunn/lidar_hdl64_strongest_rainrate_{2,8,17,34,70}
```

`assignments/snow_params.csv` 记录的是对比实验准备阶段的逐帧参数元数据：
`particle_model=gunn`、`[0.5, 1.0, 1.5, 2.0, 2.5]` mm/h 降雪率和对应的
terminal velocity。由于当前 STF 雪目录是指向已有模拟结果的符号链接，
这个 CSV 是参数分配记录，不能单独证明链接中的每个文件都是按照这些值
重新生成的。

### STF 输出和强度约定

三个 STF 方法目录都保留 DENSE 的标定、标签、平面和帧 ID。雨、雾各有
3,469 个准备好的训练点云；雪方法复用已有 snowfall 目录。STF 点云是
五维 `float32`：`x, y, z, intensity, channel`。

## 可复现检查清单

1. 使用本仓库中的 split 文件，并保持帧顺序不变。
2. 显式指定外部 backend，正式运行不要使用 `auto`。
3. 记录随机 seed，并把生成的 `*_params.txt` 或 assignment CSV 与输出放在
   一起。
4. 从晴天源保留 labels、calibration 和 frame ID。
5. 报告准确的 fog type、强度域、particle model 和雪 profile 选择规则。

## 不属于正式协议的内容

`rain_backend=heuristic`、`snow_backend=heuristic`、`fog_backend=heuristic`
以及任何自动 fallback 都只是历史 baseline，不能把它们描述成 LISA、
LiDAR_fog_sim 或 LiDAR_snow_sim 的结果。
