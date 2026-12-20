#!/usr/bin/env python3
"""Evaluate OpenPCDet KITTI prediction pickles with the project evaluator."""

from __future__ import annotations

import argparse
import copy
import json
import os
import pickle
import sys
from pathlib import Path


def load_evaluator(project_root: Path):
    sys.path.insert(0, str(project_root))
    from pcdet.datasets.kitti.kitti_object_eval_python import eval as kitti_eval

    return kitti_eval


def load_pickle(path: Path):
    with path.open("rb") as stream:
        return pickle.load(stream)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--project-root",
        type=Path,
        default=Path(os.environ.get("VAE_MAE_ROOT", "/home/ubuntu/SWW/code/VAE-MAE")),
        help="VAE-MAE checkout containing the pcdet package",
    )
    parser.add_argument("--gt-info", type=Path, required=True, help="KITTI info pickle used for evaluation")
    parser.add_argument("--predictions", type=Path, nargs="+", required=True)
    parser.add_argument("--classes", nargs="+", default=["Car", "Pedestrian", "Cyclist"])
    parser.add_argument("--output-json", type=Path, help="Optional JSON summary path")
    args = parser.parse_args()

    kitti_eval = load_evaluator(args.project_root)
    infos = load_pickle(args.gt_info)
    if isinstance(infos, dict) and "infos" in infos:
        infos = infos["infos"]
    if not isinstance(infos, list) or not infos:
        raise ValueError(f"Expected a non-empty KITTI info list: {args.gt_info}")

    gt_annos = [copy.deepcopy(info["annos"]) for info in infos]
    expected_ids = [str(info["point_cloud"]["lidar_idx"]) for info in infos]
    summaries = []
    for prediction_path in args.predictions:
        dt_annos = load_pickle(prediction_path)
        if not isinstance(dt_annos, list) or len(dt_annos) != len(gt_annos):
            raise ValueError(
                f"{prediction_path} has {len(dt_annos)} predictions; "
                f"expected {len(gt_annos)}"
            )
        predicted_ids = [str(item["frame_id"]) for item in dt_annos if "frame_id" in item]
        if predicted_ids and predicted_ids != expected_ids:
            raise ValueError(f"{prediction_path} does not match the KITTI info order")

        report, metrics = kitti_eval.get_official_eval_result(gt_annos, dt_annos, args.classes)
        print(f"=== {prediction_path} ({len(dt_annos)} frames) ===")
        print(report, end="" if report.endswith("\n") else "\n")
        summary = {
            "prediction": str(prediction_path),
            "frames": len(dt_annos),
            "classes": args.classes,
            "metrics": {key: float(value) for key, value in metrics.items()},
        }
        summaries.append(summary)
        print(json.dumps(summary, indent=2, sort_keys=True))

    if args.output_json:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(json.dumps(summaries, indent=2) + "\n")


if __name__ == "__main__":
    main()
