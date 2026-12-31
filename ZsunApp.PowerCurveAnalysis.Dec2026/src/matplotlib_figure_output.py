from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure


def save_figures_as_pdf_and_show(figures: list[Figure], pdf_filepath: Path) -> None:
    """Save the figures as the pages of one PDF, then show them."""
    # Save before show(): a blocking show() destroys the figure when its window is closed
    with PdfPages(pdf_filepath) as pdf:
        for fig in figures:
            pdf.savefig(fig, bbox_inches="tight")
    plt.show()
