mod core;
mod field;

use pyo3::exceptions::{PyTypeError, PyValueError};
use pyo3::prelude::*;
use pyo3::types::{
    PyByteArray, PyByteArrayMethods, PyBytes, PyBytesMethods, PyList, PyListMethods, PyModule,
};

use crate::core::{evaluate, lagrange_basis};
use crate::field::mul;

#[pyfunction]
fn split<'py>(
    py: Python<'py>,
    secret: &Bound<'py, PyBytes>,
    x_values: &Bound<'py, PyBytes>,
    random_coefficients: &Bound<'py, PyBytes>,
    threshold: usize,
) -> PyResult<Bound<'py, PyList>> {
    let secret = secret.as_bytes();
    let x_values = x_values.as_bytes();
    let random_coefficients = random_coefficients.as_bytes();

    let degree = threshold.checked_sub(1).ok_or_else(|| {
        PyValueError::new_err("native split requires a threshold of at least two")
    })?;
    if !(2..=255).contains(&threshold) || !(threshold..=255).contains(&x_values.len()) {
        return Err(PyValueError::new_err(
            "native split received invalid dimensions",
        ));
    }
    let expected_coefficients = secret
        .len()
        .checked_mul(degree)
        .ok_or_else(|| PyValueError::new_err("native split coefficient length overflowed"))?;
    if secret.is_empty() || random_coefficients.len() != expected_coefficients {
        return Err(PyValueError::new_err(
            "native split received invalid buffers",
        ));
    }

    let mut seen = [false; 256];
    for &x_value in x_values {
        if seen[usize::from(x_value)] {
            return Err(PyValueError::new_err(
                "native split received duplicate coordinates",
            ));
        }
        seen[usize::from(x_value)] = true;
    }

    let share_len = secret
        .len()
        .checked_add(1)
        .ok_or_else(|| PyValueError::new_err("native split share length overflowed"))?;
    let output = PyList::empty(py);
    for &x_value in x_values {
        let share = PyByteArray::new_with(py, share_len, |share| {
            for (index, &value) in secret.iter().enumerate() {
                let coefficient_start = index * degree;
                let coefficient_end = coefficient_start + degree;
                share[index] = evaluate(
                    value,
                    &random_coefficients[coefficient_start..coefficient_end],
                    x_value,
                );
            }
            share[secret.len()] = x_value;
            Ok(())
        })?;
        output.append(share)?;
    }

    Ok(output)
}

#[pyfunction]
fn combine<'py>(
    py: Python<'py>,
    parts: &Bound<'py, PyList>,
    x_samples: &Bound<'py, PyBytes>,
) -> PyResult<Bound<'py, PyByteArray>> {
    let part_count = parts.len();
    let x_samples = x_samples.as_bytes();
    if part_count < 2 || x_samples.len() != part_count {
        return Err(PyValueError::new_err(
            "native combine received invalid dimensions",
        ));
    }

    let first_part_len = parts
        .get_item(0)?
        .len()
        .map_err(|_| PyTypeError::new_err("native combine expects bytearray shares"))?;
    if first_part_len < 2 {
        return Err(PyValueError::new_err("Parts must be at least two bytes"));
    }
    let secret_len = first_part_len - 1;
    let basis_values = lagrange_basis(x_samples)
        .ok_or_else(|| PyValueError::new_err("Duplicate part detected"))?;

    PyByteArray::new_with(py, secret_len, |secret| {
        secret.fill(0);
        for (part_index, &basis) in basis_values.iter().enumerate() {
            let part = parts.get_item(part_index)?;
            let share = if let Ok(share) = part.cast::<PyByteArray>() {
                share.to_vec()
            } else if let Ok(share) = part.cast::<PyBytes>() {
                share.as_bytes().to_vec()
            } else {
                return Err(PyTypeError::new_err(
                    "native combine expects bytes or bytearray shares",
                ));
            };
            if share.len() != first_part_len || share[secret_len] != x_samples[part_index] {
                return Err(PyValueError::new_err(
                    "native combine received inconsistent shares",
                ));
            }
            for (output, &value) in secret.iter_mut().zip(&share[..secret_len]) {
                *output ^= mul(value, basis);
            }
        }
        Ok(())
    })
}

#[pymodule]
fn _native(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(split, module)?)?;
    module.add_function(wrap_pyfunction!(combine, module)?)?;
    Ok(())
}
