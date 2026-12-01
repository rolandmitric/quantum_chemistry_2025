"""Compare successive large-r logarithmic expansions with exact Hooke u(r).

Atomic units; omega_0 = 1/2 and relative energy E = 5/4.
The exact solution is u(r) = r*(1+r/2)*exp(-r**2/8), up to normalization.
Approximations retain the same asymptotic amplitude, not individual L2 norms.
N counts inverse powers after the Gaussian and logarithmic terms in S=log(u).
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import LogLocator, MaxNLocator, NullLocator
import numpy as np


ORDERS = (0, 1, 2, 3, 4, 8)
COLORS = ("#0072B2", "#D55E00", "#009E73", "#8A4EA8", "#C64F88", "#3D8E91")
STYLES = ("--", "-", "--", "-.", ":", "-")


def log_correction(r, order):
    """Truncate log(1 + 2/r) after order inverse powers of r."""
    r = np.asarray(r, dtype=float)
    result = np.zeros_like(r)
    for n in range(1, order + 1):
        result += (-1) ** (n + 1) * (2.0 / r) ** n / n
    return result


def exact_u(r):
    r = np.asarray(r, dtype=float)
    return r * (1 + r / 2) * np.exp(-r**2 / 8)


def approximate_u(r, order):
    r = np.asarray(r, dtype=float)
    return 0.5 * r**2 * np.exp(-r**2 / 8 + log_correction(r, order))


def relative_error(r, order):
    """Signed relative error, cancelling the Gaussian analytically."""
    r = np.asarray(r, dtype=float)
    return np.expm1(log_correction(r, order) - np.log1p(2 / r))


def main():
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.labelsize": 12,
        "axes.titlesize": 13,
        "axes.titleweight": "semibold",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#66717C",
        "axes.labelcolor": "#25313D",
        "text.color": "#25313D",
        "xtick.color": "#46515C",
        "ytick.color": "#46515C",
        "mathtext.fontset": "dejavusans",
        "svg.fonttype": "none",
        "svg.hashsalt": "hooke-asymptotics-comparison",
    })

    r = np.linspace(1.4, 10.0, 1400)
    fig = plt.figure(figsize=(14, 11), facecolor="white")
    grid = fig.add_gridspec(
        2, 2, left=0.07, right=0.97, bottom=0.16, top=0.79,
        hspace=0.41, wspace=0.23, height_ratios=(1.0, 1.0)
    )
    ax_u = fig.add_subplot(grid[0, :])
    ax_err = fig.add_subplot(grid[1, 0])
    ax_order = fig.add_subplot(grid[1, 1])

    fig.suptitle("Hooke atom: successive large-r approximations", y=0.979,
                 fontsize=22, fontweight="semibold")
    fig.text(0.5, 0.942,
             r"Exactly solvable case: $\omega_0=1/2$, $E_{\mathrm{rel}}=5/4$, $\ell=0$  |  atomic units",
             ha="center", fontsize=12.5, color="#536171")
    fig.text(0.5, 0.902,
             r"$u_{\mathrm{exact}}=r(1+r/2)e^{-r^2/8}$"
             r"     $u_N=\frac{r^2}{2}e^{-r^2/8}\exp[P_N(r)]$"
             r"     $P_N(r)=\sum_{n=1}^{N}\frac{(-1)^{n+1}2^n}{n r^n}$",
             ha="center", fontsize=14)

    for ax in (ax_u, ax_err):
        ax.axvspan(r[0], 2, color="#F4E0C3", alpha=0.65, linewidth=0)
        ax.axvline(2, color="#AD8758", linewidth=1.1, linestyle=(0, (4, 4)))
        ax.set_xlim(r[0], r[-1])
        ax.set_xlabel(r"Electron separation $r$ ($a_0$)")
        ax.set_xticks((2, 4, 6, 8, 10))

    exact_line, = ax_u.plot(r, exact_u(r), color="#17212B", linewidth=3.2,
                           label="Exact", zorder=7)
    gaussian_line, = ax_u.plot(r, 0.5 * np.exp(-r**2 / 8), color="#8E969D",
                              linewidth=1.8, linestyle=(0, (2, 3)),
                              label=r"Gaussian only: $\frac{1}{2}e^{S_0}$")
    # The same constant 1/2 is used for the Gaussian-only comparison.
    gaussian_error = np.abs(1 / (r**2 * (1 + 2 / r)) - 1)
    ax_err.plot(r, gaussian_error, color="#8E969D", linewidth=1.8,
                linestyle=(0, (2, 3)))

    handles = [exact_line, gaussian_line]
    for order, color, style in zip(ORDERS, COLORS, STYLES):
        line, = ax_u.plot(r, approximate_u(r, order), color=color, linestyle=style,
                          linewidth=2.1, label=fr"$N={order}$ (through $S_{{{order + 1}}}$)")
        handles.append(line)
        ax_err.plot(r, np.abs(relative_error(r, order)), color=color,
                    linestyle=style, linewidth=2.1)

    fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.867),
               ncol=4, frameon=False, fontsize=10.5, handlelength=3.1,
               columnspacing=1.8, labelspacing=0.7)
    ax_u.set_title("A   Radial wavefunction", loc="left", pad=10)
    ax_u.set_ylabel(r"$u(r)$ (common arbitrary scale)")
    ax_u.set_ylim(0, 3.6)
    ax_u.grid(axis="y", color="#E5E9ED", linewidth=0.8)

    ax_err.set_title("B   Relative error versus distance", loc="left", pad=10)
    ax_err.set_yscale("log")
    ax_err.set_ylim(1e-9, 2)
    ax_err.set_ylabel(r"$|u_N/u_{\mathrm{exact}}-1|$")
    ax_err.yaxis.set_major_locator(LogLocator(base=10, numticks=6))
    ax_err.yaxis.set_minor_locator(NullLocator())
    ax_err.grid(axis="y", color="#E5E9ED", linewidth=0.8)
    ax_err.axhline(0.01, color="#A6AFB8", linestyle=":", linewidth=1.0)
    ax_err.text(9.7, 0.007, "1%", ha="right", va="top", fontsize=9.5, color="#64717E")

    order_grid = np.arange(17)
    radii = (1.5, 2.0, 3.0, 5.0, 8.0)
    radius_colors = ("#A65F22", "#A79069", "#006C93", "#487A53", "#7252A3")
    for radius, color in zip(radii, radius_colors):
        errors = [abs(relative_error(radius, int(n))) for n in order_grid]
        ax_order.plot(order_grid, errors, color=color, marker="o", markersize=3.5,
                      linewidth=1.6, label=fr"$r={radius:g}$")
    ax_order.set_title("C   Relative error versus expansion order", loc="left", pad=10)
    ax_order.set_xlabel(r"Number $N$ of inverse-power corrections")
    ax_order.set_ylabel(r"$|u_N/u_{\mathrm{exact}}-1|$")
    ax_order.set_yscale("log")
    ax_order.set_ylim(1e-13, 100)
    ax_order.set_xlim(0, 16)
    ax_order.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=8))
    ax_order.yaxis.set_major_locator(LogLocator(base=10, numticks=6))
    ax_order.yaxis.set_minor_locator(NullLocator())
    ax_order.grid(axis="y", color="#E5E9ED", linewidth=0.8)
    ax_order.legend(loc="lower left", frameon=True, framealpha=0.96,
                    facecolor="white", edgecolor="#E5E9ED", ncol=2, fontsize=9.5)

    fig.text(0.07, 0.095,
             r"$S_0=-r^2/8$, $S_1=2\ln r$.  Each $u_N$ retains $S_0+S_1$ and $N$ inverse-power corrections in $S=\ln u$.",
             fontsize=11)
    fig.text(0.07, 0.064,
             r"Exact $u$ and all $u_N$ share one tail amplitude; they are not separately normalized. "
             "The Gaussian-only curve uses the same constant 1/2.", fontsize=10.5, color="#536171")
    fig.text(0.07, 0.035,
             r"Shaded $r<2$: the logarithmic series diverges. It converges for $r>2$ and conditionally at $r=2$.",
             fontsize=10.5, color="#536171")

    base = Path(__file__).with_suffix("")
    description = (
        "Comparison of the exact l=0 Hooke atom radial solution at omega_0=1/2 "
        "and relative energy 5/4 with exponentiated large-r logarithmic expansions. "
        "N counts inverse-power corrections after S0 and S1. Common tail amplitude."
    )
    fig.savefig(base.with_suffix(".png"), dpi=180, facecolor="white",
                metadata={"Software": None, "Title": "Hooke atom asymptotic comparison",
                          "Description": description})
    fig.savefig(base.with_suffix(".svg"), facecolor="white",
                metadata={"Creator": None, "Date": None,
                          "Title": "Hooke atom asymptotic comparison",
                          "Description": description})
    plt.close(fig)
    print(base.with_suffix(".png"))
    print(base.with_suffix(".svg"))


if __name__ == "__main__":
    main()
