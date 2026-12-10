import numpy as np


def build_neighbor_pairs(rows, cols, include_diagonals=False):
    """Create each initial-grid neighbor edge once (4- or 8-neighborhood)."""
    offsets = [(0, 1), (1, 0)]
    if include_diagonals:
        offsets += [(1, 1), (1, -1)]

    pairs = []
    rest_lengths = []
    for y in range(rows):
        for x in range(cols):
            i = y * cols + x
            for dy, dx in offsets:
                ny, nx = y + dy, x + dx
                if 0 <= ny < rows and 0 <= nx < cols:
                    pairs.append((i, ny * cols + nx))
                    rest_lengths.append(float(np.hypot(dx, dy)))

    return (
        np.asarray(pairs, dtype=int).reshape(-1, 2),
        np.asarray(rest_lengths, dtype=float),
    )


def calculate_similarity(features, pairs):
    """S_ij = 1 - ||q_i-q_j||/sqrt(3), for RGB features in [0,1]."""
    if len(pairs) == 0:
        return np.empty(0, dtype=float)
    delta = features[pairs[:, 0]] - features[pairs[:, 1]]
    distance = np.linalg.norm(delta, axis=1)
    return np.clip(1.0 - distance / np.sqrt(3.0), 0.0, 1.0)


def calculate_forces(positions, pairs, similarities, rest_lengths,
                     k_attraction, k_repulsion):
    """Bounded local interaction: similar edges act as rest-length springs;
    dissimilar edges repel with a bounded (tanh) magnitude.

    F_on_i = scalar * unit(x_i-x_j), F_on_j = -F_on_i.
    """
    forces = np.zeros_like(positions)
    if len(pairs) == 0:
        return forces

    i, j = pairs[:, 0], pairs[:, 1]
    delta = positions[i] - positions[j]
    distance = np.linalg.norm(delta, axis=1)
    unit = delta / np.maximum(distance[:, None], 1e-12)

    # Similarity above 0.5: restore the original grid-neighbor spacing.
    similar_strength = np.clip(2.0 * similarities - 1.0, 0.0, 1.0)
    spring_scalar = (
        -k_attraction * similar_strength * (distance - rest_lengths)
    )

    # Similarity below 0.5: separate the pair, but cap the force magnitude.
    different_strength = np.clip(1.0 - 2.0 * similarities, 0.0, 1.0)
    repulsion_scalar = (
        k_repulsion * different_strength * np.tanh(distance / np.maximum(rest_lengths, 1e-12))
    )

    pair_force = (spring_scalar + repulsion_scalar)[:, None] * unit
    np.add.at(forces, i, pair_force)
    np.add.at(forces, j, -pair_force)
    return forces
