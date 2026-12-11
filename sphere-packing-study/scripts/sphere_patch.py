from pathlib import Path
p = Path("src/carto_flow/symbol_cartogram/layouts/packing/_simulator.py")
s = p.read_text()
def sub(old, new, count=1):
    global s
    assert s.count(old) == count, (old, s.count(old))
    s = s.replace(old, new)

sub('''        self.n = len(positions)
        self.square''', '''        self.n = len(positions)
        # points in 3-D are unit vectors on the sphere and radii are angles
        self.dim = positions.shape[1]
        self.sphere = self.dim == 3
        self.square''')
sub('''        self.scale = extent if extent > 0 else 1.0
''', '''        self.scale = extent if extent > 0 else 1.0
        if self.sphere:
            self.center, self.scale = np.zeros(3), 1.0
''')
sub('''    def _reset_ema_state(self) -> None:''', '''    def _retract(self) -> None:
        """Put the points back on the sphere after they have moved."""
        if self.sphere:
            self.positions /= np.linalg.norm(self.positions, axis=1, keepdims=True)

    def _tangent(self, vectors: NDArray[np.floating]) -> None:
        """Remove the part of *vectors* that points out of the sphere."""
        if self.sphere:
            vectors -= np.sum(vectors * self.positions, axis=1)[:, None] * self.positions

    def _reset_ema_state(self) -> None:''')
sub('''            self.n,
            2,
            n_eff=self.step_smoothing_window,''', '''            self.n,
            self.dim,
            n_eff=self.step_smoothing_window,''')
sub('''                self.n,
                2,
                n_eff=self.convergence_window,''', '''                self.n,
                self.dim,
                n_eff=self.convergence_window,''')
sub('self.u0 = np.empty((len(self.adj_pairs), 2))  # (m, 2)', 'self.u0 = np.empty((len(self.adj_pairs), self.dim))')
sub('self.u0 = np.empty((len(self.adj_pairs), 2))\n', 'self.u0 = np.empty((len(self.adj_pairs), self.dim))\n')
sub('''        return np.abs(diff).max(axis=1) if self.square else euclidean''', '''        if self.sphere:  # arc length from the chord
            return 2.0 * np.arcsin(np.clip(euclidean / 2.0, 0.0, 1.0))
        return np.abs(diff).max(axis=1) if self.square else euclidean''')
sub('dirs = self._rng.standard_normal((k, 2))', 'dirs = self._rng.standard_normal((k, self.dim))')
sub('dirs = self._rng.standard_normal((len(idx), 2))', 'dirs = self._rng.standard_normal((len(idx), self.dim))')
sub('directions = np.zeros((len(idx), 2))', 'directions = np.zeros((len(idx), self.dim))', 2)
sub('''            np.add.at(self.positions, self.all_pairs_j[idx], shifts)

        return max_overlap''', '''            np.add.at(self.positions, self.all_pairs_j[idx], shifts)
            self._retract()

        return max_overlap''')
sub('''        np.add.at(self.positions, self.all_pairs_j[idx], shifts)

        return max_overlap

    def _jitter''', '''        np.add.at(self.positions, self.all_pairs_j[idx], shifts)
        self._retract()

        return max_overlap

    def _jitter''')
sub('''        np.add.at(self.positions, self.all_pairs_j[idx], epsilon * dirs)
''', '''        np.add.at(self.positions, self.all_pairs_j[idx], epsilon * dirs)
        self._retract()
''')
sub('''            dist = float(np.abs(delta).max()) if self.square else float(np.linalg.norm(delta))
''', '''            chord = float(np.linalg.norm(delta))
            dist = float(np.abs(delta).max()) if self.square else chord
            if self.sphere:
                dist = 2.0 * float(np.arcsin(min(chord / 2.0, 1.0)))
''')
sub('''                    direction = delta / dist
''', '''                    direction = delta / chord
''')
sub('''            self.positions[j] += shift
''', '''            self.positions[j] += shift
            if self.sphere:
                for m in (i, j):
                    self.positions[m] /= np.linalg.norm(self.positions[m])
''')
sub('''        if self.expansion > 0:''', '''        if self.expansion > 0 and not self.sphere:  # a sphere cannot be scaled up about a point''')
sub('''                    # Topology force (u0 precomputed), weighted by adjacency
''', '''                    u0 = self.u0[idx]
                    if self.sphere:  # carry the original direction along to where the pair is now
                        u0 = _carried(u0, self.original_positions, self.positions, self.adj_pairs[idx])
                    # Topology force (u0 precomputed), weighted by adjacency
''')
sub('(self.u0[idx] - u)', '(u0 - u)')
sub('''        return F

    def _resolve_contacts''', '''        self._tangent(F)
        return F

    def _resolve_contacts''')
sub('''        self._resolve_contacts(F)
''', '''        self._resolve_contacts(F)
        self._tangent(F)
''')
sub('''        self.positions += self._step_smooth.mean
''', '''        self.positions += self._step_smooth.mean
        self._retract()
''')
sub('''def _area_weighted_centroid''', '''def _carried(u0: NDArray, before: NDArray, after: NDArray, pairs: NDArray) -> NDArray:
    """Directions *u0* of *pairs*, rotated as the midpoint of each pair has moved on the sphere."""
    a = before[pairs[:, 0]] + before[pairs[:, 1]]
    b = after[pairs[:, 0]] + after[pairs[:, 1]]
    a /= np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-12)
    b /= np.maximum(np.linalg.norm(b, axis=1, keepdims=True), 1e-12)
    axis = np.cross(a, b)
    cos = np.sum(a * b, axis=1, keepdims=True)
    return u0 * cos + np.cross(axis, u0) + axis * np.sum(axis * u0, axis=1, keepdims=True) / np.maximum(1 + cos, 1e-12)


def _area_weighted_centroid''')
# centroids lie on the sphere
sub('''        self.original_centroid = _area_weighted_centroid(self.original_positions, self.radii)
''', '''        self.original_centroid = _area_weighted_centroid(self.original_positions, self.radii)
        if self.sphere:
            self.original_centroid = self.original_centroid / np.linalg.norm(self.original_centroid)
''')
sub('''                group_center = self.positions[mask].mean(axis=0)
''', '''                group_center = self.positions[mask].mean(axis=0)
                if self.sphere:
                    group_center = group_center / np.linalg.norm(group_center)
''')
p.write_text(s)
