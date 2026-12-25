"""The chart shared by labs 1 to 4: one row per variant with its size, vulnerabilities and rebuild time."""

from __future__ import annotations

from dockerlabs import style as kz


def variants(ax, rows: dict[str, dict], notes: dict[str, str], columns: dict[str, dict[str, str]]) -> None:
    """Bars with the size and, to the right of them, one text column per entry of `columns`.

    notes: second, smaller line under the name of a variant. The last row is highlighted.
    """
    names = list(rows)
    sizes = [rows[name]["unpacked_mb"] for name in names]
    kz.hbar(ax, names, sizes, highlight=names[-1:], fmt="{:.1f} MB")
    ax.set_yticks([])
    span = max(sizes)
    left, first, step = -0.64 * span, 1.36 * span, 0.23 * span
    for i, name in enumerate(names):
        ax.text(left, i - 0.14, name, va="center", color=kz.INK, fontsize=11.5)
        ax.text(left, i + 0.2, notes[name], va="center", color=kz.MUTED, fontsize=9.5)
    for k, (title, values) in enumerate(columns.items()):
        x = first + k * step
        ax.text(x, -0.6, title, ha="center", va="bottom", color=kz.MUTED, fontsize=10)
        for i, name in enumerate(names):
            ax.text(x, i, values.get(name, ""), ha="center", va="center", fontfamily=kz.MONO, fontsize=10.5)
    ax.set_xlim(left, first + (len(columns) - 0.5) * step)


def note(rows: dict[str, dict]) -> str:
    runs = rows["final"]["rebuild"]["runs"]
    return (
        "Size of the unpacked image. Rebuild: time after one changed line, "
        f"without loading the image into Docker, median of {runs}."
    )


def vulnerabilities(rows: dict[str, dict]) -> dict[str, str]:
    return {name: str(row["vulnerabilities"]) for name, row in rows.items()}


def with_a_fix(rows: dict[str, dict]) -> dict[str, str]:
    """Trivy lists vulnerabilities without a fix for Debian and Ubuntu, but not for Alpine."""
    return {name: str(row["with_a_fix"]) for name, row in rows.items()}


def rebuilds(rows: dict[str, dict]) -> dict[str, str]:
    return {name: f"{row['rebuild']['median_s']:.2f} s" for name, row in rows.items() if "rebuild" in row}
