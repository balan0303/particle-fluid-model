import numpy as np
from core.interactions import (
    build_neighbor_pairs, calculate_similarity, calculate_forces
)
from core.collision import resolve_non_overlaps, minimum_particle_distance


class Simulation:
    def __init__(self, particle_system, k_attraction=0.8, k_repulsion=0.8,
                 gamma=1.5, dt=0.01, steps=400, particle_radius=0.45,
                 include_diagonals=False, collision_iterations=20):
        self.initial = particle_system.copy()
        self.k_attraction = float(k_attraction)
        self.k_repulsion = float(k_repulsion)
        self.gamma = float(gamma)
        self.dt = float(dt)
        self.steps = int(steps)
        self.radius = float(particle_radius)
        self.include_diagonals = bool(include_diagonals)
        self.collision_iterations = int(collision_iterations)

        if self.k_attraction < 0 or self.k_repulsion < 0 or self.gamma < 0:
            raise ValueError("Katsayi ve sönüm degerleri negatif olamaz.")
        if self.dt <= 0 or self.steps < 0:
            raise ValueError("dt pozitif, adim sayisi negatif olmamalidir.")
        if not 0.0 < self.radius <= 0.5:
            raise ValueError("Parcacik yaricapi 0 ile 0.5 arasinda olmalidir.")
        if self.collision_iterations < 1:
            raise ValueError("Cakisma iterasyonu en az 1 olmalidir.")

        self.pairs, self.rest_lengths = build_neighbor_pairs(
            self.initial.rows, self.initial.cols, self.include_diagonals
        )
        self.similarities = calculate_similarity(self.initial.features, self.pairs)

    def run(self, progress_callback=None, cancel_callback=None):
        system = self.initial.copy()
        min_distance = 2.0 * self.radius
        final_penetration = 0.0

        for step in range(self.steps):
            if cancel_callback is not None and cancel_callback():
                break

            forces = calculate_forces(
                system.positions, self.pairs, self.similarities,
                self.rest_lengths, self.k_attraction, self.k_repulsion
            )
            acceleration = forces / system.masses[:, None] - self.gamma * system.velocities

            # Semi-implicit Euler: update velocity before position.
            system.velocities += self.dt * acceleration
            system.positions += self.dt * system.velocities

            penetration = resolve_non_overlaps(
                system.positions, system.velocities, system.masses,
                min_distance=min_distance,
                iterations=self.collision_iterations
            )
            final_penetration = penetration

            if not (np.isfinite(system.positions).all() and
                    np.isfinite(system.velocities).all()):
                raise FloatingPointError(
                    "Simulasyon kararsizlasti. dt, kuvvet katsayilarini veya adim sayisini azaltin."
                )

            if progress_callback is not None and (step % 5 == 0 or step == self.steps - 1):
                progress_callback(step + 1, self.steps)

        min_distance_found = minimum_particle_distance(system.positions)
        return {
            "system": system,
            "minimum_distance": min_distance_found,
            "target_distance": min_distance,
            "residual_penetration": final_penetration,
            "completed_steps": step + 1 if self.steps > 0 else 0,
        }
