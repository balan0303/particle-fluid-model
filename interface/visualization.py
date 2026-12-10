from matplotlib.figure import Figure
from matplotlib.patches import Circle
from matplotlib.collections import PatchCollection
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg


class Visualization(FigureCanvasQTAgg):
    def __init__(self, parent=None):
        fig = Figure(figsize=(12, 4.5), layout="constrained")
        super().__init__(fig)
        self.setParent(parent)
        self.figure = fig

    @staticmethod
    def _draw_particles(ax, system, radius, title):
        patches = [Circle((x, y), radius) for x, y in system.positions]
        collection = PatchCollection(
            patches, facecolors=system.features, edgecolors="black",
            linewidths=0.35
        )
        ax.add_collection(collection)
        ax.set_title(title)
        ax.set_aspect("equal", adjustable="box")
        if len(system.positions):
            x = system.positions[:, 0]
            y = system.positions[:, 1]
            pad = max(0.7, radius * 1.5)
            ax.set_xlim(float(x.min() - pad), float(x.max() + pad))
            ax.set_ylim(float(y.max() + pad), float(y.min() - pad))
        ax.grid(alpha=0.2)

    def draw_results(self, rgb_grid, initial_system, final_system, radius):
        self.figure.clear()
        ax1, ax2, ax3 = self.figure.subplots(1, 3)
        ax1.imshow(rgb_grid)
        ax1.set_title("Grid'e donusturulmus goruntu")
        ax1.axis("off")
        self._draw_particles(ax2, initial_system, radius, "Baslangic")
        self._draw_particles(ax3, final_system, radius, "Simulasyon sonrasi")
        self.draw_idle()
