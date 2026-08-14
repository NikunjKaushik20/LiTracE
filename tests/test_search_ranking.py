"""Unit tests for the pure-math piece of literature ranking — no embeddings
API call involved, just the cosine-similarity function itself."""
import numpy as np

from agents.search import _cosine


def test_cosine_identical_vectors_is_one():
    v = np.array([1.0, 2.0, 3.0])
    assert abs(_cosine(v, v) - 1.0) < 1e-9


def test_cosine_orthogonal_vectors_is_zero():
    a = np.array([1.0, 0.0])
    b = np.array([0.0, 1.0])
    assert abs(_cosine(a, b)) < 1e-9


def test_cosine_opposite_vectors_is_negative_one():
    a = np.array([1.0, 0.0])
    b = np.array([-1.0, 0.0])
    assert abs(_cosine(a, b) - (-1.0)) < 1e-9


def test_cosine_zero_vector_does_not_crash():
    a = np.array([0.0, 0.0])
    b = np.array([1.0, 1.0])
    assert _cosine(a, b) == 0.0
