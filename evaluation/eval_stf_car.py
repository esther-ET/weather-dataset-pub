#!/usr/bin/env python3
"""Evaluate STF Car 3D AP_R40 at IoU 0.5 over several depth ranges."""

from __future__ import annotations

import argparse
import json
import os
import pickle
import sys
from pathlib import Path

import numpy as np


def load_evaluator(project_root: Path):
    sys.path.insert(0, str(project_root))
    from pcdet.datasets.kitti.stf_dataset import read_annotations
    from pcdet.datasets.kitti.kitti_object_eval_python.eval import eval_class, get_mAP_R40

    return read_annotations, eval_class, get_mAP_R40


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--project-root",
        type=Path,
        default=Path(os.environ.get("VAE_MAE_ROOT", "/home/ubuntu/SWW/code/VAE-MAE")),
        help="VAE-MAE checkout containing the pcdet package",
    )
    parser.add_argument("--split-dir", type=Path, default=repo_root / "splits/stf/pasenet")
    parser.add_argument(
        "--labels-dir",
        type=Path,
        default=Path("/mnt/nvme0n1p2/data/datasets/dense/training/gt_labels/cam_left_labels_TMP"),
    )
    parser.add_argument("--split", default="clear_val", help="Split filename without .txt")
    parser.add_argument("predictions", type=Path, nargs="+")
    parser.add_argument("--output-json", type=Path, help="Optional JSON summary path")
    args = parser.parse_args()

    read_annotations, eval_class, get_mAP_R40 = load_evaluator(args.project_root)
    split_path = args.split_dir / f"{args.split}.txt"
    if not split_path.exists():
        raise FileNotFoundError(split_path)
    frame_ids = split_path.read_text().split()
    gt = [read_annotations(args.labels_dir / f"{frame_id}.txt") for frame_id in frame_ids]
    ranges = ((0, np.inf), (0, 80), (0, 30), (30, 50), (50, 80))
    all_summaries = []

    for prediction_path in args.predictions:
        with prediction_path.open("rb") as stream:
            detections = pickle.load(stream)
        if [item["frame_id"] for item in detections] != frame_ids:
            raise ValueError(f"{prediction_path} does not match {args.split}.txt in order")

        summaries = []
        print(f"=== {prediction_path} ({len(detections)} frames, split={args.split}) ===")
        for lo, hi in ranges:
            ranged_gt = gt if hi == np.inf else [dict(item, stf_depth_range=(lo, hi)) for item in gt]
            result = eval_class(
                ranged_gt,
                detections,
                [0],
                [0, 1, 2],
                2,
                np.full((1, 3, 1), 0.5),
            )
            ap = get_mAP_R40(result["precision"])[0, :, 0]
            summary = {
                "distance": f"{lo}-{hi}",
                "easy_mod_hard": [float(value) for value in ap],
                "mean": float(ap.mean()),
            }
            summaries.append(summary)
            print(json.dumps(summary, sort_keys=True))
        all_summaries.append({"prediction": str(prediction_path), "split": args.split, "results": summaries})

    if args.output_json:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(json.dumps(all_summaries, indent=2) + "\n")


if __name__ == "__main__":
    main()
