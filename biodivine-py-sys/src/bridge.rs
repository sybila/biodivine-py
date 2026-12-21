//! The conversions between the BMA wrapper's model class and the common model.
//!
//! The two wrapper crates each define their own Python class for a BMA model: the BMA wrapper
//! (`biodivine_sys.io_bma`, the documented home of the BMA model) and the model I/O wrapper
//! (`biodivine_sys.io_logical`, whose `bma` module converts BMA models). They are different Rust
//! types over the same Rust library, so neither can accept the other's class. This module is the
//! bridge: it lives in the aggregate extension, which links both wrapper crates, and it moves the
//! Rust value behind one class into the other crate's converter and back.
//!
//! The functions are registered on the `biodivine_sys.io_logical` module, next to the converters
//! of the model I/O wrapper, and the Python package dispatches to them: a model read through
//! `biodivine.io_bma` converts through `biodivine.io_logical.bma`, and a converted model comes
//! back as a `biodivine.io_bma` model.

use biodivine_lib_io_bma_py_sys::PyBmaModel;
use biodivine_lib_io_logical_py_sys::{PyConversion, PyLogicalModel};
use pyo3::prelude::*;
use pyo3::types::PyModule;

/// Converts a BMA model of the BMA wrapper (`biodivine_sys.io_bma`) to the common model.
///
/// The mirror of the `bma_to_logical` converter of the model I/O wrapper, for the other wrapper's
/// model class: the Rust value behind the argument is handed to the Rust converter directly, and
/// the result is wrapped in the common model's class. The GIL is released around the conversion.
///
/// # Errors
///
/// Raises `TypeError` when the argument is not a BMA model of the BMA wrapper, or
/// `ConversionError` (carrying every entry) when the conversion fails.
#[pyfunction]
fn io_bma_to_logical(py: Python<'_>, model: &PyBmaModel) -> PyResult<PyConversion> {
    let inner = model.rust_model().clone();
    let conversion = py
        .detach(move || biodivine_lib_io_logical::bma::to_logical(&inner))
        .map_err(|error| {
            biodivine_lib_io_logical_py_sys::conversion_error_to_pyerr(py, &error)
        })?;
    let report = conversion.report().clone();
    let value = PyLogicalModel::from_inner(conversion.into_value())
        .into_pyobject(py)?
        .into_any()
        .into();
    Ok(PyConversion::new(value, &report))
}

/// Converts the common model to a BMA model of the BMA wrapper (`biodivine_sys.io_bma`).
///
/// The mirror of the `bma_from_logical` converter of the model I/O wrapper, for the other
/// wrapper's model class: the converted Rust value is wrapped in the BMA wrapper's class, so the
/// result is a model the BMA side of the package reads, edits and writes. The GIL is released
/// around the conversion.
///
/// # Errors
///
/// Raises `TypeError` when the first argument is not a common model, or `ConversionError`
/// (carrying every entry) when the conversion fails.
#[pyfunction]
fn io_logical_to_bma_model(py: Python<'_>, model: &PyLogicalModel) -> PyResult<PyConversion> {
    let inner = model.inner().clone();
    let conversion = py
        .detach(move || biodivine_lib_io_logical::bma::from_logical(&inner, &Default::default()))
        .map_err(|error| {
            biodivine_lib_io_logical_py_sys::conversion_error_to_pyerr(py, &error)
        })?;
    let report = conversion.report().clone();
    let value = PyBmaModel::from(conversion.into_value())
        .into_pyobject(py)?
        .into_any()
        .into();
    Ok(PyConversion::new(value, &report))
}

/// Registers the bridge functions on `module` (the `biodivine_sys.io_logical` submodule).
pub(crate) fn register(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(io_bma_to_logical, module)?)?;
    module.add_function(wrap_pyfunction!(io_logical_to_bma_model, module)?)?;
    Ok(())
}