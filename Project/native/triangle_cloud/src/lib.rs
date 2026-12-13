//! One subdivision level per call. Python retains the stable voxel reduction order.
use pyo3::{buffer::PyBuffer, exceptions::PyValueError, prelude::*, types::PyBytes};

type Point = [f64; 3];

fn sub(a: Point, b: Point) -> Point {
    std::array::from_fn(|i| a[i] - b[i])
}

fn squared([x, y, z]: Point) -> f64 {
    x * x + y * y + z * z
}

#[pyfunction]
fn sample_level<'py>(
    py: Python<'py>,
    input: PyBuffer<f64>,
    resolution: i32,
) -> PyResult<(
    Bound<'py, PyBytes>,
    Bound<'py, PyBytes>,
    Bound<'py, PyBytes>,
)> {
    let data = input
        .as_slice(py)
        .ok_or_else(|| PyValueError::new_err("Expected contiguous triangles"))?;
    if data.len() % 9 != 0 || data.len() > 9 * 131072 || !(1..=512).contains(&resolution) {
        return Err(PyValueError::new_err("Invalid Triangle Cloud batch"));
    }
    let mut keys = Vec::with_capacity(data.len() / 9 * 4);
    let mut moments = Vec::with_capacity(data.len() / 9 * 48);
    let mut left = Vec::new();
    let mut right = Vec::new();
    for row in data.chunks_exact(9) {
        let tri: [Point; 3] =
            std::array::from_fn(|i| std::array::from_fn(|j| row[3 * i + j].get()));
        let mut first = 0;
        let mut longest = 1.0;
        for i in 0..3 {
            let length = squared(sub(tri[i], tri[(i + 1) % 3]));
            if length > longest {
                longest = length;
                first = i;
            }
        }
        let [a, b, c] = [tri[first], tri[(first + 1) % 3], tri[(first + 2) % 3]];
        if longest > 1.0 {
            let mid: Point = std::array::from_fn(|i| (a[i] + b[i]) * 0.5);
            for v in [a, mid, c].into_iter().flatten() {
                left.extend_from_slice(&v.to_ne_bytes());
            }
            for v in [mid, b, c].into_iter().flatten() {
                right.extend_from_slice(&v.to_ne_bytes());
            }
            continue;
        }
        let [x, y, z] = sub(b, a);
        let [u, v, w] = sub(c, a);
        let normal = [y * w - z * v, z * u - x * w, x * v - y * u];
        let length = squared(normal).sqrt();
        if length == 0.0 {
            continue;
        }
        let [nx, ny, nz] = normal.map(|n| n / length.sqrt());
        for v in [nx * nx, ny * ny, nz * nz, nx * ny, nx * nz, ny * nz] {
            moments.extend_from_slice(&v.to_ne_bytes());
        }
        let cell = |i: usize| (((a[i] + b[i] + c[i]) / 3.0) as i32).clamp(0, resolution - 1);
        let key = cell(0) + (cell(1) << 10) + (cell(2) << 20);
        keys.extend_from_slice(&key.to_ne_bytes());
    }
    left.append(&mut right);
    Ok((
        PyBytes::new(py, &keys),
        PyBytes::new(py, &moments),
        PyBytes::new(py, &left),
    ))
}

#[pymodule]
fn _triangle_cloud(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(sample_level, module)?)?;
    Ok(())
}
