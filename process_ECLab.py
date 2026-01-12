# /// script
# requires-python = ">=3.14"
# dependencies = [
#     "polars","matplotlib"
# ]
# ///

import polars as pl
import matplotlib

matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
import tkinter as tk
from tkinter import filedialog

matplotlib.rcParams["font.serif"] = ["Georgia"]
matplotlib.rcParams["font.family"] = "serif"


def main() -> None:
    root = tk.Tk()
    root.wm_title("ECLab Averaged Results")
    root.withdraw()

    def on_close():
        root.quit()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)
    input_path = filedialog.askopenfilename(
        title="Select input file",
        filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
    )
    if not input_path:
        on_close()
        return
    df = pl.read_csv(input_path, separator="\t", has_header=True)
    df = df.with_columns(
        pl.col("time/s").str.to_datetime("%m/%d/%Y %H:%M:%S%.f").alias("time/s")
    )
    df = df.with_columns((pl.col("time/s") - pl.col("time/s").shift(1)).alias("dt"))
    df = df.filter(
        pl.col("dt").is_between(
            pl.duration(minutes=2) - pl.duration(milliseconds=1),
            pl.duration(minutes=2) + pl.duration(milliseconds=1),
        )
    )
    df = df.drop("dt")
    data_cols = [c for c in df.columns if c != "time/s" and c != ""]
    df = (
        df.with_row_index("i")
        .with_columns((pl.col("i") // 30).alias("chunk"))
        .group_by("chunk", maintain_order=True)
        .agg(
            pl.col("time/s").first().alias("time/s"),
            *[pl.col(c).mean().alias(c) for c in data_cols],
        )
    )

    fig, ax = plt.subplots(nrows=2, sharex=True)
    ax[0].plot(df["time/s"], df["Ewe/V"])
    ax[0].set_title("Ewe VS time")
    ax[0].set_ylabel("Volts")
    ax[1].plot(df["time/s"], df["<I>/mA"])
    ax[1].set_title("Current VS time")
    ax[1].set_ylabel("mA")
    ax[1].xaxis.set_major_formatter(mdates.DateFormatter("%I:%M:%S %p"))

    fig.autofmt_xdate()
    fig.tight_layout()

    canvas = FigureCanvasTkAgg(fig, master=root)
    canvas.draw()
    canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)
    toolbar_frame = tk.Frame(root)
    toolbar_frame.pack(side=tk.BOTTOM, fill=tk.X)
    toolbar = NavigationToolbar2Tk(canvas, toolbar_frame)
    toolbar.update()
    root.deiconify()
    tk.mainloop()


if __name__ == "__main__":
    main()
