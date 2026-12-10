from dataclasses import dataclass
import numpy as np


@dataclass
class ParticleSystem:
    positions: np.ndarray       # (N, 2), x-y in grid-cell units
    velocities: np.ndarray     # (N, 2)
    features: np.ndarray       # (N, 3), normalized RGB in [0, 1]
    masses: np.ndarray         # (N,)
    rows: int
    cols: int

    @classmethod
    def from_rgb_grid(cls, rgb_grid):
        rows, cols, _ = rgb_grid.shape
        yy, xx = np.mgrid[0:rows, 0:cols]
        positions = np.column_stack((xx.ravel(), yy.ravel())).astype(float)
        features = rgb_grid.reshape(-1, 3).astype(float) / 255.0
        n = rows * cols
        return cls(
            positions=positions,
            velocities=np.zeros((n, 2), dtype=float),
            features=features,
            masses=np.ones(n, dtype=float),
            rows=rows,
            cols=cols,
        )

    def copy(self):
        return ParticleSystem(
            positions=self.positions.copy(),
            velocities=self.velocities.copy(),
            features=self.features.copy(),
            masses=self.masses.copy(),
            rows=self.rows,
            cols=self.cols,
        )
