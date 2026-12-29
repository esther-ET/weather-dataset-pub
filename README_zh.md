# 天气数据划分与评测

[English](README.md) | [简体中文](README_zh.md)

本仓库保存天气域实验使用的帧级、token 级数据划分和评测入口。仓库**不包含** LiDAR 点云、图像、标注、标定文件、模型权重或实验输出。

## 数据根目录与结构

实验使用的数据根目录为：

```text
/mnt/nvme0n1p2/data/datasets
```

nuScenes 清单中的路径都是相对于该根目录的路径。例如：
`nuScenes/samples/LIDAR_TOP/...` 对应
`/mnt/nvme0n1p2/data/datasets/nuScenes/samples/LIDAR_TOP/...`。

## 数据划分

| 数据集 | 清单目录 | 主要数量 |
|---|---|---:|
| KITTI | [`splits/kitti`](splits/kitti) | train 3,712；val 3,769；trainval 7,481 |
| STF / DENSE | [`splits/stf/pasenet`](splits/stf/pasenet) | 晴天 6,066；雪天 3,916；雾组 2,493 |
| nuScenes 内部划分 | [`splits/nuscenes/internal`](splits/nuscenes/internal) | train 22,499；val 2,818；test 2,813 |
| nuScenes 官方 Val | [`splits/nuscenes/official_val`](splits/nuscenes/official_val) | 全部 6,019；雨天 1,088 |
| nuScenes 雨天子集 | [`splits/nuscenes/rain`](splits/nuscenes/rain) | 1,088 个关键帧 |

### KITTI

实验使用带标注的 KITTI train/val 划分，不使用没有 GT 的官方 test 集。不同天气点云沿用相同的帧 ID：

- 晴天原始点云：`KITTI2/object/training/velodyne/<id>.bin`
- 模拟雨：`kitti_weather_random/rain_random/velodyne/<id>.bin`
- 模拟雾：`kitti_weather_random/fog_random/velodyne/<id>.bin`
- 模拟雪：`kitti_weather_random/snow_random/velodyne/<id>.bin`

训练源帧使用 [`train.txt`](splits/kitti/train.txt)，共 3,712 帧；验证使用 [`val.txt`](splits/kitti/val.txt)，共 3,769 帧。`trainval.txt` 是两者的合并参考清单。

### STF / DENSE PaSeNet 划分

STF 划分遵循 PaSeNet 使用的 LiDAR Snowfall Simulation 划分：

- 晴天 = `train_clear` + `val_clear` + `test_clear`；
- 雪天 = 官方小雪 + 大雪；
- 雾组 = 12,475 帧 `all.txt` 中排除晴天和雪天后的剩余帧。

得到的三域划分互不重叠：

| 域 | 帧数 | 清单 |
|---|---:|---|
| 晴天训练 | 3,469 | [`clear_train.txt`](splits/stf/pasenet/clear_train.txt) |
| 晴天验证 | 781 | [`clear_val.txt`](splits/stf/pasenet/clear_val.txt) |
| 晴天测试 | 1,816 | [`clear_test.txt`](splits/stf/pasenet/clear_test.txt) |
| 晴天总计 | 6,066 | [`clear.txt`](splits/stf/pasenet/clear.txt) |
| 小雪 | 2,512 | [`snow_light.txt`](splits/stf/pasenet/snow_light.txt) |
| 大雪 | 1,404 | [`snow_heavy.txt`](splits/stf/pasenet/snow_heavy.txt) |
| 雪天合计 | 3,916 | [`snow.txt`](splits/stf/pasenet/snow.txt) |
| 雾组补集 | 2,493 | [`fog.txt`](splits/stf/pasenet/fog.txt) |

这个 PaSeNet 划分没有独立的真实雨天类别。雾组是补集构造的分组，不能表述为逐帧纯雾标签。

STF 原始点云根目录为 `dense/training/lidar_hdl64_strongest/`。当前实验使用的模拟训练数据位于 `dense_weather_compare/`：

- `rain_lisa_raw255_v1/training/lidar_hdl64_strongest/`
- `fog_lidar_fog_sim/training/lidar_hdl64_strongest/`
- `snow_lidar_snow_sim/snowfall_simulation/gunn/`

### nuScenes

[`split_v1.json`](splits/nuscenes/internal/split_v1.json) 同时保存 scene 级划分和 token 级帧清单：

- train：560 个场景 / 22,499 个关键帧；
- val：70 个场景 / 2,818 个关键帧；
- test：70 个场景 / 2,813 个关键帧。

manifest 为每个 token 保存原始、雨、雾、雪四种点云路径。官方验证清单为 [`tokens.json`](splits/nuscenes/official_val/tokens.json)，包含 6,019 个官方 Val token，其中有 1,088 个雨天 token。详细雨天元数据位于 [`splits/nuscenes/rain`](splits/nuscenes/rain) 下的 CSV 和 JSONL 文件。

对应的数据目录为：

- 原始：`nuScenes/samples/LIDAR_TOP/`
- 雨：`weather-nus/Rain-Nuscenes/<00-09>/rain_velodyne/`
- 雾：`weather-nus/Fog-Nuscenes/<00-09>/fog_velodyne/`
- 雪：`weather-nus/Snow-Nuscenes/<00-09>/snow_velodyne/`

## 天气模拟参数

KITTI/STF 的具体模拟后端、固定和随机参数范围、逐帧参数分配规则、只使用
外部方法的命令以及输出来源说明，统一整理在
[`WEATHER_SIMULATION_zh.md`](WEATHER_SIMULATION_zh.md) 中。

## 评测方法

可执行评测脚本位于 [`evaluation/`](evaluation/)。脚本调用本地 VAE-MAE/OpenPCDet 代码中的评测实现；本仓库不重复打包检测框架和数据集。

### 公平比较规则

1. 所有天气视图使用相同的 checkpoint、类别列表、置信度阈值、NMS 和后处理。
2. 固定 split ID/token。天气只改变输入点云，不改变 GT、标定或帧归属。
3. 晴、雨、雾、雪分别计算，不要先拼接预测结果再计算 AP 或 mAP。
4. 保持清单中的帧顺序。评测器会拒绝缺失或乱序的预测。
5. 只使用指定验证集选择 checkpoint。
6. 先报告每个天气域的结果，再报告作为分析摘要的天气宏平均。

如果 VAE-MAE 不在 `/home/ubuntu/SWW/code/VAE-MAE`，所有脚本都可以通过 `--project-root` 指定路径。脚本需要与主训练代码相同的 Python 环境。

### 评测脚本

| 脚本 | 功能 |
|---|---|
| [`evaluation/eval_kitti.py`](evaluation/eval_kitti.py) | 读取 KITTI `result.pkl`，计算 KITTI `AP_R40`。 |
| [`evaluation/eval_stf_car.py`](evaluation/eval_stf_car.py) | 计算 STF Car 3D IoU=0.5 AP，并输出距离段结果。 |
| [`evaluation/eval_nuscenes.py`](evaluation/eval_nuscenes.py) | 启动 nuScenes 内部划分或官方 Val 评测。 |

### KITTI 指标

四种天气都使用 [`val.txt`](splits/kitti/val.txt)，共 3,769 帧。先通过 OpenPCDet 正常测试入口对每个天气目录分别推理：

```bash
cd /home/ubuntu/SWW/code/VAE-MAE/tools
python test.py \
  --cfg_file cfgs/kitti_models/<weather_config>.yaml \
  --ckpt <checkpoint.pth> \
  --set DATA_CONFIG.DATA_SPLIT.test val
```

再评测生成的预测文件：

```bash
cd /home/ubuntu/SWW
python weather-dataset-pub/evaluation/eval_kitti.py \
  --project-root /home/ubuntu/SWW/code/VAE-MAE \
  --gt-info /mnt/nvme0n1p2/data/datasets/KITTI2/object/kitti_infos_val.pkl \
  --predictions /path/to/result.pkl
```

评测器会输出 Easy、Moderate、Hard 三种难度下的 `bbox`、`bev`、`3d` AP 以及 `AP_R40`。模型选择指标为 `Car_3d/moderate_R40`。IoU 阈值为：Car 使用 0.7，Pedestrian/Cyclist 使用 0.5。制作逐天气表格时不要设置 `MIX_WEATHER_IN_TEST=True`。

### STF 指标

`clear_val` 只用于选择 checkpoint。最终结果使用 `clear_test`、`fog` 和合并后的 `snow`；`snow_light` 与 `snow_heavy` 用于雪强度分析。

| 分组 | 清单 | 帧数 | 用途 |
|---|---|---:|---|
| 晴天验证 | [`clear_val.txt`](splits/stf/pasenet/clear_val.txt) | 781 | 选择 checkpoint |
| 晴天测试 | [`clear_test.txt`](splits/stf/pasenet/clear_test.txt) | 1,816 | 最终晴天结果 |
| 雾组 | [`fog.txt`](splits/stf/pasenet/fog.txt) | 2,493 | 最终雾组结果 |
| 小雪 | [`snow_light.txt`](splits/stf/pasenet/snow_light.txt) | 2,512 | 强度分析 |
| 大雪 | [`snow_heavy.txt`](splits/stf/pasenet/snow_heavy.txt) | 1,404 | 强度分析 |
| 合并雪天 | [`snow.txt`](splits/stf/pasenet/snow.txt) | 3,916 | 主要雪天结果 |

项目主指标为：

```text
stf_car_3d_iou50_R40_0_80m
```

它表示 Car 3D `AP_R40`，IoU=0.5，只统计 LiDAR 深度 0–80 m 的有效 GT，并对 Easy、Moderate、Hard 求平均。这是 STF 项目指标，不是 KITTI 默认的 Car IoU=0.7 指标。

对保存好的 STF 预测文件进行评测，会输出全距离、0–80 m、0–30 m、30–50 m 和 50–80 m 结果：

```bash
python weather-dataset-pub/evaluation/eval_stf_car.py \
  --project-root /home/ubuntu/SWW/code/VAE-MAE \
  --split-dir /home/ubuntu/SWW/weather-dataset-pub/splits/stf/pasenet \
  --labels-dir /mnt/nvme0n1p2/data/datasets/dense/training/gt_labels/cam_left_labels_TMP \
  --split snow \
  /path/to/result.pkl
```

也可以使用项目的端到端入口评测所有 STF 分组：

```bash
cd /home/ubuntu/SWW/code/VAE-MAE/tools
python scripts/run_stf.py test <pp|pase> <method> \
  --splits clear_test fog snow_light snow_heavy snow
```

### nuScenes 指标

内部 scene holdout 的 test 集包含 2,813 个 token，在 `original`、`rain`、`fog`、`snow` 四种视图上分别评测：

```bash
python weather-dataset-pub/evaluation/eval_nuscenes.py \
  --project-root /home/ubuntu/SWW/code/VAE-MAE \
  internal pp mix
```

官方 Val 和项目定义的真实雨天子集分别使用 6,019 和 1,088 个 token：

```bash
python weather-dataset-pub/evaluation/eval_nuscenes.py \
  --project-root /home/ubuntu/SWW/code/VAE-MAE \
  official pp mix
```

输出包含官方 nuScenes `mAP`、`NDS`、真阳性误差（`mATE`、`mASE`、`mAOE`、`mAVE`、`mAAE`）和逐类别 AP。nuScenes 使用 0.5、1、2、4 m 的地面中心距离匹配，不使用 KITTI 的 3D IoU AP。

### 推荐结果表

| 数据集 | 评测视图 | 划分 | 主要结果 | 额外分析 |
|---|---|---|---|---|
| KITTI | 晴/雨/雾/雪 | `val.txt` | Car 3D Moderate AP_R40 | 全类别、全指标 AP_R40 |
| STF | 晴/雾/雪 | `clear_test`/`fog`/`snow` | Car IoU50 AP_R40，0–80 m | 小雪/大雪、距离段 |
| nuScenes | original/rain/fog/snow | internal `test` | mAP 和 NDS | 逐类别 AP、TP 误差 |

表格中应始终记录评测帧数/token 数，并将 `clear_val` 与最终 STF 测试结果分开。

## 数据来源

- KITTI 清单来自 `KITTI2/object/ImageSets/`。
- STF 清单根据 `code/LiDAR_snow_sim/splits/` 中的 PaSeNet 划分生成；雾组采用上述补集构造。
- nuScenes `split_v1.json` 和官方验证 token 清单来自 VAE-MAE 实验输出；发布前已将本机绝对前缀归一化为相对路径。

本机的完整路径和实验数量核对见 [VAE-MAE/docs/experiments/dataset_splits.md](https://github.com/esther-ET/siamese-net-openpcdet/blob/main/docs/experiments/dataset_splits.md)。

上游定义：[KITTI object evaluation](https://www.cvlibs.net/datasets/kitti/eval_object.php?obj_benchmark=3d) · [nuScenes detection evaluation](https://github.com/nutonomy/nuscenes-devkit/blob/master/python-sdk/nuscenes/eval/detection/README.md)
