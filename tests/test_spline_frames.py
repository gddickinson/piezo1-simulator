"""The ribbon frame loop, checked against the plain-numpy form it replaced."""

import numpy as np

from piezo1.render.spline import parallel_transport_frames


def _reference(tangent, first):
    normal = np.empty_like(tangent)
    normal[0] = first
    n = len(tangent)
    for i in range(1, n):
        t0, t1 = tangent[i - 1], tangent[i]
        axis = np.cross(t0, t1)
        s = np.linalg.norm(axis)
        if s < 1e-9:
            normal[i] = normal[i - 1]
        else:
            axis = axis / s
            angle = np.arctan2(s, float(np.dot(t0, t1)))
            c, sn = np.cos(angle), np.sin(angle)
            v = normal[i - 1]
            # Rodrigues rotation of the previous normal onto the new tangent.
            normal[i] = (v * c + np.cross(axis, v) * sn
                         + axis * np.dot(axis, v) * (1.0 - c))
        normal[i] -= tangent[i] * np.dot(normal[i], tangent[i])
        ln = np.linalg.norm(normal[i])
        normal[i] = normal[i] / ln if ln > 1e-9 else normal[i - 1]
    return normal


def _paths():
    rng = np.random.default_rng(0)
    yield np.cumsum(rng.normal(size=(400, 3)), axis=0)
    t = np.linspace(0, 12, 300)
    yield np.column_stack([np.cos(t), np.sin(t), 0.2 * t])
    yield np.column_stack([np.zeros(20), np.zeros(20), np.arange(20.0)])
    doubled = np.repeat(np.arange(12.0), 3)        # zero-length segments
    yield np.column_stack([doubled, doubled ** 2, np.zeros(36)])


def test_frames_match_the_numpy_form():
    for path in _paths():
        tangent, normal, binormal = parallel_transport_frames(path)
        np.testing.assert_allclose(normal, _reference(tangent, normal[0]),
                                   atol=1e-9)
        np.testing.assert_allclose(binormal, np.cross(tangent, normal))
