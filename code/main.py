# Entry point: runs either the H-MUSIC + Kalman simulation or the coherence time calculation,
# and optionally saves the figures and a parameters md of the run under outputs\.
# With --fig N it runs one paper figure from config\figs_config\figNN.xml, saves its results to outputs\figNN\data
# and draws them with MATLAB (figures_creator) into outputs\figNN\matlab. --draw N [M ...] only redraws saved results.

# =========================================
# Imports and defines
# =========================================

import argparse
import shutil
import sys
from datetime import datetime
from pathlib import Path

from lib.music_kalman_algo import music_kalman_algo
from lib.coherence_time import coherence_time
from lib.figure_data import write_figure_data, update_figure_format, run_matlab_figures

PROJECT_DIR = Path(__file__).parent
CONFIG_DIR = PROJECT_DIR / "config"
FIGS_CONFIG_DIR = CONFIG_DIR / "figs_config"
OUTPUTS_DIR = PROJECT_DIR / "outputs"

RUNS = {
    "music_kalman": (music_kalman_algo, CONFIG_DIR / "music_kalman_algo_parameters.xml"),
    "coherence_time": (coherence_time, CONFIG_DIR / "coherence_time_parameters.xml"),
}

# The run behind each paper figure; its config is config\figs_config\figNN.xml. Fig 15 runs at reduced settings
# (the paper's are not practical), and Fig 16 is new: the absolute error histogram, an alternative to Fig 7
FIG_RUNS = {
    3: "music_kalman",
    4: "coherence_time",
    5: "coherence_time",
    6: "music_kalman",
    7: "music_kalman",
    8: "music_kalman",
    9: "music_kalman",
    10: "music_kalman",
    11: "music_kalman",
    12: "music_kalman",
    13: "music_kalman",
    14: "music_kalman",
    15: "music_kalman",
    16: "music_kalman",
}

# =========================================
# Classes and functions
# =========================================

def get_arguments():
    """Read either a paper figure (--fig, always saved, or --draw to redraw saved results) or a run with its save
    choice (--run and --save)."""
    parser = argparse.ArgumentParser(description = "Pole sway tracking project runs")
    parser.add_argument("--fig", type = int, choices = list(FIG_RUNS.keys()),
                        help = "paper figure to generate, from its own config in config\\figs_config")
    parser.add_argument("--draw", type = int, nargs = "+", choices = list(FIG_RUNS.keys()),
                        help = "redraw one or more paper figures with MATLAB from their saved results in "
                               "outputs\\figNN\\data, e.g. --draw 5 7 9")
    parser.add_argument("--run", choices = list(RUNS.keys()),
                        help = "which top level run to execute")
    parser.add_argument("--save", choices = ["true", "false"],
                        help = "save the figures and a parameters md of the run under outputs")
    parser.add_argument("--name",
                        help = "optional output folder name used instead of the run name (needs --save true)")
    parser.add_argument("--no_plot", action = "store_true",
                        help = "with --fig: only save the results to outputs\\figNN\\data, without running MATLAB")
    args = parser.parse_args()
    if args.no_plot and args.fig is None:
        print("--no_plot only skips the MATLAB step of --fig, so it needs --fig N")
        sys.exit(1)
    if args.fig is not None or args.draw is not None:
        given = [args.fig, args.draw, args.run, args.save, args.name]
        if sum(value is not None for value in given) > 1:
            print("--fig and --draw pick their own run, config and output folder, so use either one alone")
            sys.exit(1)
        for fig in args.draw or []:
            if not (OUTPUTS_DIR / f"fig{fig:02d}" / "data").exists():
                print(f"No saved results for Fig {fig}, run python main.py --fig {fig} first")
                sys.exit(1)
        return args
    missing = []
    if args.run is None:
        missing.append(f"  --run   options: {', '.join(RUNS.keys())}")
    if args.save is None:
        missing.append("  --save  options: true, false")
    if missing:
        print("Missing arguments, please choose:")
        print("\n".join(missing))
        print("Or a paper figure alone: --fig N (or --draw N [M ...] to redraw saved results)")
        print("Example: python main.py --run music_kalman --save false")
        sys.exit(1)
    if args.name is not None and args.save != "true":
        print("--name only names the saved output folder, so it needs --save true")
        sys.exit(1)
    return args

def create_run_dir(dir_name):
    """Create a time stamped folder for this run under outputs, so runs never overwrite each other."""
    time_stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = OUTPUTS_DIR / f"{dir_name}_{time_stamp}"
    run_dir.mkdir(parents = True)
    return run_dir

def create_fig_dir(fig):
    """Create outputs\\figNN for a paper figure; an older folder of the same figure is replaced, so it
    always holds only the latest run."""
    fig_dir = OUTPUTS_DIR / f"fig{fig:02d}"
    if fig_dir.exists():
        shutil.rmtree(fig_dir)
    fig_dir.mkdir(parents = True)
    return fig_dir

# =========================================
# Main
# =========================================

if __name__ == "__main__":
    args = get_arguments()
    if args.fig is not None:
        run_function = RUNS[FIG_RUNS[args.fig]][0]
        fig_dir = create_fig_dir(args.fig)
        results = run_function(FIGS_CONFIG_DIR / f"fig{args.fig:02d}.xml", fig_dir)
        write_figure_data(args.fig, results, fig_dir)
        if args.no_plot:
            print(f"Results saved, draw them with: python main.py --draw {args.fig}")
        else:
            run_matlab_figures(fig_dir)
    elif args.draw is not None:
        for fig in args.draw:
            fig_dir = OUTPUTS_DIR / f"fig{fig:02d}"
            update_figure_format(fig_dir)
            run_matlab_figures(fig_dir)
    else:
        run_function, config_path = RUNS[args.run]
        dir_name = args.name if args.name is not None else args.run
        run_dir = create_run_dir(dir_name) if args.save == "true" else None
        run_function(config_path, run_dir)
