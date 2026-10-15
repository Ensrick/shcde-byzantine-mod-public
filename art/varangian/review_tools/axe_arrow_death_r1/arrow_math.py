from mathutils import Matrix

def declared_arrow_matrix(samples, index, part, delta):
    shaft = Matrix(samples[index, 0])
    original = Matrix(samples[index, part])
    if index < 4:
        # The original action hides the arrow by collapsing all three axes to
        # zero until frame2. Its entry is unchanged; no inverse exists here.
        assert max(abs(x) for row in shaft.to_3x3() for x in row) < 1e-12
        assert max(abs(x) for row in original.to_3x3() for x in row) < 1e-12
        return original
    assert abs(shaft.determinant()) > .1
    return shaft @ delta @ shaft.inverted() @ original
