"""Render study summaries as PNG figures using a non-interactive backend."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize, TwoSlopeNorm
from matplotlib.ticker import PercentFormatter

from src.week3 import ORIGINAL, VARIANTS

COLORS = ("#176186", "#b34e28", "#477947", "#72548b")
MARKERS = ("o", "s", "^", "D")
LABELS = {
    ORIGINAL: "Original S3-FIFO",
    "Without Ghost": "Without Ghost",
    "Without Small-to-Main Promotion": "Without Small-to-Main Promotion",
    "Without Main Frequency Protection": "Without Main Frequency Protection",
}
COMPARISON_FILES = {
    "Without Ghost": "ablation_without_ghost.png",
    "Without Small-to-Main Promotion": "ablation_without_promotion.png",
    "Without Main Frequency Protection": "ablation_without_main_frequency_protection.png",
}


def draw_lines(path, rows, config, *, title, x_field, line_field,
               line_labels, x_label, metric, note=""):
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.8))
    fig.subplots_adjust(left=.09, right=.97, top=.84, bottom=.16, hspace=.56, wspace=.29)
    for workload, ax in zip(config["workloads"], axes.flat, strict=True):
        for index, (line, label) in enumerate(line_labels.items()):
            group = sorted(
                (row for row in rows if row["workload"] == workload and row[line_field] == line),
                key=lambda row: row[x_field],
            )
            x = [row[x_field] for row in group]
            means = [row[f"mean_{metric}"] for row in group]
            errors = [row[f"sd_{metric}"] for row in group]
            ax.errorbar(x, means, yerr=errors, capsize=3, lw=1.7, ms=5.5,
                        marker=MARKERS[index], color=COLORS[index], label=label)
        ax.set_title(workload.title(), loc="left", weight="bold")
        ax.set_xticks(x)
        if x_field == "small_ratio":
            ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        if workload == "sequential":
            # Show coincident deterministic curves without clipping their markers.
            lower, upper = ax.get_ylim()
            ax.set_yticks([value for value in ax.get_yticks()
                           if lower <= value <= upper and 0 <= value <= 1])
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.set_xlabel(x_label)
        ax.set_ylabel(metric.replace("_", " ").capitalize())
        ax.grid(axis="y", color="#dce3e8")
        ax.set_axisbelow(True)
    handles, labels = axes.flat[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(.5, .92),
               ncol=len(labels), frameon=False)
    save(fig, path, title, config, note)


def draw_heatmaps(path, rows, config, *, title, variants=None):
    workloads = config["workloads"]
    capacities = config["capacities"]
    if variants is None:
        spreads = []
        for workload in workloads:
            spread = []
            for capacity in capacities:
                values = [row["mean_miss_delta_pp"] for row in rows
                          if row["workload"] == workload and row["capacity"] == capacity]
                spread.append(max(values) - min(values))
            spreads.append(spread)
        matrices = [spreads]
        labels = ["Spread across 5%, 10% and 20% Small Queue target ratios"]
        norm = Normalize(vmin=0, vmax=max(max(row) for row in matrices[0]) or 1)
        palette, bar_label = "Blues", "Maximum − minimum (percentage points)"
        note = "Spread of the seed-averaged miss ratios within each workload and capacity."
    else:
        cells = {(row["algorithm"], row["workload"], row["capacity"]): row["mean_miss_delta_pp"]
                 for row in rows}
        matrices = [[[cells[variant, workload, capacity] for capacity in capacities]
                     for workload in workloads] for variant in variants]
        labels = ["Without Ghost", "Without Small-to-Main\nPromotion",
                  "Without Main Frequency\nProtection"]
        limit = max(abs(value) for matrix in matrices for row in matrix for value in row) or 1
        norm = TwoSlopeNorm(vmin=-limit, vcenter=0, vmax=limit)
        palette, bar_label = "RdBu_r", "Variant − original (percentage points)"
        note = "Small Queue target ratio 10%. Positive values indicate more misses than the original."

    fig, axes = plt.subplots(1, len(matrices), figsize=(12 if variants else 8, 4.7),
                             squeeze=False)
    fig.subplots_adjust(left=.14, right=.95, top=.75, bottom=.25, wspace=.23)
    for index, (ax, matrix, label) in enumerate(zip(axes.flat, matrices, labels, strict=True)):
        im = ax.imshow(matrix, cmap=palette, norm=norm, aspect="auto")
        ax.set_title(label, fontsize=11, loc="left")
        ax.set_xticks(range(len(capacities)), capacities)
        ax.set_yticks(range(len(workloads)), [name.title() for name in workloads])
        ax.tick_params(axis="y", left=not index, labelleft=not index)
        ax.set_xlabel("Capacity (objects)")
        for y, row in enumerate(matrix):
            for x, value in enumerate(row):
                red, green, blue, _ = im.cmap(norm(value))
                luminance = .2126 * red + .7152 * green + .0722 * blue
                ax.text(x, y, f"{value:.3f}", ha="center", va="center", fontsize=9,
                        color="white" if luminance < .48 else "#112237")
    fig.colorbar(im, ax=list(axes.flat), fraction=.045, pad=.035, label=bar_label)
    fig.suptitle(title, y=.95, fontsize=16, weight="bold")
    fig.text(.5, .07, caption(config, note, error_bars=False),
             ha="center", fontsize=9, color="#33465b")
    fig.savefig(path, dpi=160)
    plt.close(fig)


def caption(config, note, *, error_bars):
    seeds = ", ".join(map(str, config["seeds"]))
    method = "Mean ± sample SD" if error_bars else "Mean"
    return (f"{method} across {len(config['seeds'])} seed labels ({seeds}). "
            "Sequential repeats one deterministic trace.\n" + note)


def save(fig, path, title, config, note):
    fig.suptitle(title, y=.98, fontsize=16, weight="bold")
    fig.text(.5, .037, caption(config, note, error_bars=True), ha="center",
             fontsize=9, color="#33465b")
    fig.savefig(path, dpi=160)
    plt.close(fig)


def make_figures(directory, summaries, config):
    target = directory / "figures"
    target.mkdir()
    parameter, ablation = summaries["parameter"], summaries["ablation"]
    target_note = "Small Queue ratio is the target fraction of total resident capacity."
    capacity_labels = {capacity: f"{capacity:,} objects" for capacity in config["capacities"]}
    ratio_labels = {ratio: f"{ratio:.0%} Small target" for ratio in config["small_ratios"]}
    for metric in ("miss_ratio", "hit_ratio"):
        draw_lines(
            target / f"parameter_{metric}_vs_small_ratio.png", parameter, config,
            title=f"{metric.replace('_', ' ').capitalize()} vs. Small Queue ratio",
            x_field="small_ratio", line_field="capacity", line_labels=capacity_labels,
            x_label="Small Queue target ratio", metric=metric, note=target_note,
        )
    draw_lines(
        target / "parameter_miss_ratio_vs_capacity.png", parameter, config,
        title="Miss ratio vs. cache capacity", x_field="capacity", line_field="small_ratio",
        line_labels=ratio_labels, x_label="Capacity (objects)", metric="miss_ratio",
        note=target_note,
    )
    draw_heatmaps(target / "parameter_sensitivity.png", parameter, config,
                  title="Sensitivity to the Small Queue ratio")
    for variant, filename in COMPARISON_FILES.items():
        rows = [row for row in ablation if row["algorithm"] in (ORIGINAL, variant)]
        draw_lines(
            target / filename, rows, config, title=f"Original vs. {LABELS[variant]}",
            x_field="capacity", line_field="algorithm",
            line_labels={name: LABELS[name] for name in (ORIGINAL, variant)},
            x_label="Capacity (objects)", metric="miss_ratio",
            note="Small Queue target ratio 10%. Original observations reused from the parameter sweep.",
        )
    draw_heatmaps(target / "ablation_workload_comparison.png", ablation, config,
                  title="Miss ratio change after each ablation", variants=list(VARIANTS))
    return matplotlib.__version__
