#!/usr/bin/env python3
"""Launch the repository's internal or official nuScenes weather evaluation."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("internal", "official"))
    parser.add_argument("net", choices=("pp", "pase"))
    parser.add_argument("method")
    parser.add_argument(
        "--project-root",
        type=Path,
        default=Path(os.environ.get("VAE_MAE_ROOT", "/home/ubuntu/SWW/code/VAE-MAE")),
        help="VAE-MAE checkout containing tools/scripts",
    )
    args = parser.parse_args()

    tools_dir = args.project_root / "tools"
    if args.mode == "internal":
        script = tools_dir / "scripts/run_nus_weather.py"
        command = [sys.executable, str(script), "test", args.net, args.method]
    else:
        script = tools_dir / "scripts/nus_real_val.py"
        command = [sys.executable, str(script), args.net, args.method]
    if not script.exists():
        raise FileNotFoundError(script)

    print("Running:", " ".join(command))
    subprocess.run(command, cwd=tools_dir, check=True)


if __name__ == "__main__":
    main()
