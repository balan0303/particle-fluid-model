import numpy as np
from scipy.spatial import cKDTree


def resolve_non_overlaps(positions, velocities, masses, min_distance,
                         iterations=20, epsilon=1e-12):
    """Resolve hard-disc overlaps using a KD-tree broad phase.

    Checks all geometric pairs, not just visual-force neighbors. Returns the
    largest residual penetration after the correction iterations.
    """
    n = len(positions)
    if n < 2:
        return 0.0

    inverse_mass = 1.0 / np.maximum(masses, epsilon)

    for _ in range(iterations):
        pairs = cKDTree(positions).query_pairs(
            r=min_distance, output_type="ndarray"
        )
        if pairs.size == 0:
            return 0.0

        i, j = pairs[:, 0], pairs[:, 1]
        delta = positions[i] - positions[j]
        distance = np.linalg.norm(delta, axis=1)
        penetration = np.maximum(min_distance - distance, 0.0)
        active = penetration > 0.0
        if not np.any(active):
            return 0.0

        i, j = i[active], j[active]
        delta, distance = delta[active], distance[active]
        penetration = penetration[active]

        normal = np.empty_like(delta)
        nonzero = distance > epsilon
        normal[nonzero] = delta[nonzero] / distance[nonzero, None]
        if np.any(~nonzero):
            ii, jj = i[~nonzero], j[~nonzero]
            angle = ((ii * 73856093 + jj * 19349663) % 360) * np.pi / 180.0
            normal[~nonzero] = np.column_stack((np.cos(angle), np.sin(angle)))

        wi, wj = inverse_mass[i], inverse_mass[j]
        weight_sum = wi + wj
        correction = normal * penetration[:, None]

        # Average corrections for particles participating in multiple contacts.
        counts = np.bincount(np.concatenate((i, j)), minlength=n).astype(float)
        counts = np.maximum(counts, 1.0)
        displacement = np.zeros_like(positions)
        np.add.at(displacement, i, correction * (wi / weight_sum)[:, None])
        np.add.at(displacement, j, -correction * (wj / weight_sum)[:, None])
        positions += displacement / counts[:, None]

        # Remove approaching normal relative velocity (zero restitution).
        relative_vn = np.einsum("ij,ij->i", velocities[i] - velocities[j], normal)
        approaching = relative_vn < 0.0
        if np.any(approaching):
            impulse = np.zeros_like(relative_vn)
            impulse[approaching] = -relative_vn[approaching] / weight_sum[approaching]
            velocity_change = np.zeros_like(velocities)
            np.add.at(velocity_change, i, (impulse * wi)[:, None] * normal)
            np.add.at(velocity_change, j, -(impulse * wj)[:, None] * normal)
            velocities += velocity_change / counts[:, None]

    # Measure remaining violation after the final correction pass.
    pairs = cKDTree(positions).query_pairs(r=min_distance, output_type="ndarray")
    if pairs.size == 0:
        return 0.0
    distances = np.linalg.norm(positions[pairs[:, 0]] - positions[pairs[:, 1]], axis=1)
    return float(np.maximum(min_distance - distances, 0.0).max(initial=0.0))


def minimum_particle_distance(positions):
    """Return minimum center distance, or infinity for fewer than two particles."""
    if len(positions) < 2:
        return float("inf")
    distances, _ = cKDTree(positions).query(positions, k=2)
    return float(distances[:, 1].min())
