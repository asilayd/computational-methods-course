import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import NullFormatter


def plot_profiles():
    with Path("data/profiles.csv").open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    n = int(rows[0]["N"])
    r = [float(row["R"]) for row in rows]

    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.15), layout="constrained")
    for ax, name, label in zip(
        axes, ("phi", "u"), ("Потенциал Φ", "Скорость U")
    ):
        exact = [float(row[f"{name}_exact"]) for row in rows]
        numerical = [float(row[f"{name}_num"]) for row in rows]
        ax.plot(r, exact, color="0.22", label="Точное решение")
        ax.plot(
            r, numerical, linestyle="none", marker="o", markersize=3.5,
            markerfacecolor="white", color="#23619a", label=f"Расчёт, N = {n}",
        )
        ax.set(xlabel="Безразмерный радиус R", ylabel=label)
        ax.grid(alpha=0.25)

    axes[0].legend(loc="upper left", fontsize=9)
    fig.savefig("figures/profiles.png", dpi=210)
    plt.close(fig)


def plot_convergence():
    with Path("data/errors.csv").open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    h = [float(row["h"]) for row in rows]
    error_phi = [float(row["error_phi"]) for row in rows]
    error_u = [float(row["error_u"]) for row in rows]

    fig, ax = plt.subplots(figsize=(6.1, 3.3), layout="constrained")
    ax.loglog(h, error_phi, "o-", color="#23619a", label="Потенциал")
    ax.loglog(h, error_u, "s--", color="#9b4e14", label="Скорость")
    ax.set(xlabel="Шаг сетки h", ylabel="Максимальная погрешность")
    if len(h) <= 7:
        ax.set_xticks(h, [f"{step:.3g}" for step in h])
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.grid(which="major", alpha=0.3)
    ax.legend(loc="upper left")
    fig.savefig("figures/convergence.png", dpi=210)
    plt.close(fig)


if __name__ == "__main__":
    Path("figures").mkdir(exist_ok=True)
    plot_profiles()
    plot_convergence()
