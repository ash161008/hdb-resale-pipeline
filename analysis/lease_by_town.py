"""Main result: the effect of one more lease year in every town, as a table and a chart."""
import matplotlib

matplotlib.use("Agg")  # write files without needing a screen
import matplotlib.pyplot as plt
from lease_model import effect_by_town, last_complete_month, load_sales

FIRST_MONTH = "2020-01-01"
MIN_SALES = 500


def draw_chart(result, title, path):
    result = result.sort_values("effect")
    towns = result["town"].str.title()
    figure, axes = plt.subplots(figsize=(9, 8.5))
    axes.axvline(0, color="#191919", linewidth=1)
    axes.errorbar(
        result["effect"], towns, xerr=1.96 * result["error"],
        fmt="o", color="#257de0", markersize=7, elinewidth=2,
        label="All controls, with 95% error bar",
    )
    axes.plot(
        result["effect_without_model"], towns, "o",
        markerfacecolor="white", markeredgecolor="#666666", markersize=5,
        label="Same model without the flat model control",
    )
    axes.set_title(title, loc="left", fontsize=12, color="#191919")
    axes.set_xlabel("% change in price per sqm for one more year of remaining lease", color="#666666")
    axes.tick_params(colors="#666666", length=0)
    axes.grid(axis="x", color="#e7e7e7", linewidth=0.8)
    axes.set_axisbelow(True)
    axes.margins(y=0.03)
    axes.spines[:].set_visible(False)
    axes.legend(loc="upper left", frameon=False, labelcolor="#666666")
    figure.tight_layout()
    figure.savefig(path, dpi=150)
    plt.close(figure)


def run(cur, results_dir):
    last_month = last_complete_month(cur)
    result = effect_by_town(load_sales(cur, FIRST_MONTH, last_month), MIN_SALES)
    result = result.sort_values("effect", ascending=False)
    result.round(3).to_csv(results_dir / "lease_by_town.csv", index=False)

    clearly_positive = (result["low"] > 0).sum()
    clearly_negative = (result["high"] < 0).sum()
    draw_chart(
        result,
        f"More lease goes with a higher price in {clearly_positive} of {len(result)} towns\n"
        f"4-room flats, January 2020 to {last_month:%B %Y}, towns with {MIN_SALES}+ sales",
        results_dir / "lease_by_town.png",
    )
    print(result[["town", "sales", "buildings", "effect", "error", "effect_without_model"]].round(2).to_string(index=False))
    print(f"Clearly positive in {clearly_positive} of {len(result)} towns, clearly negative in {clearly_negative}")
