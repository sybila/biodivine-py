//! In-process tests of the aggregate module (`cargo test` starts an interpreter, see the
//! `auto-initialize` dev-dependency).

use pyo3::prelude::*;

/// Builds the extension module the way the interpreter would, and registers it in `sys.modules`.
///
/// Both tests below share one test function: `cargo test` runs test functions in parallel threads of
/// one process, and a second registration would replace the `sys.modules` entries that the first one
/// is inspecting.
fn initialize(py: Python<'_>) -> Bound<'_, PyModule> {
    let module = PyModule::new(py, "biodivine_sys").unwrap();
    crate::biodivine_sys(&module).unwrap();
    py.import("sys")
        .unwrap()
        .getattr("modules")
        .unwrap()
        .set_item("biodivine_sys", &module)
        .unwrap();
    module
}

#[test]
fn the_extension_exposes_every_library() {
    Python::attach(|py| {
        let module = initialize(py);
        let version: String = module.getattr("__version__").unwrap().extract().unwrap();
        assert_eq!(version, env!("CARGO_PKG_VERSION"));
        let all: Vec<String> = module.getattr("__all__").unwrap().extract().unwrap();
        assert_eq!(
            all,
            ["__version__", "xml_dom", "sbml", "io_logical", "io_bma"]
        );

        let xml_dom = module.getattr("xml_dom").unwrap();
        let name: String = xml_dom.getattr("__name__").unwrap().extract().unwrap();
        assert_eq!(name, "biodivine_sys.xml_dom");
        assert!(xml_dom.hasattr("Document").unwrap());

        let sbml = module.getattr("sbml").unwrap();
        let name: String = sbml.getattr("__name__").unwrap().extract().unwrap();
        assert_eq!(name, "biodivine_sys.sbml");
        assert!(sbml.hasattr("Sbml").unwrap());
        // The SBML submodule reports its own library version, independently of the extension.
        let version: String = sbml.getattr("__version__").unwrap().extract().unwrap();
        assert!(!version.is_empty());

        // A native submodule is importable by its dotted name, and its classes report that name.
        let imported = py.import("biodivine_sys.xml_dom").unwrap();
        assert!(imported.is(&xml_dom));
        let document = imported.getattr("Document").unwrap();
        let owner: String = document.getattr("__module__").unwrap().extract().unwrap();
        assert_eq!(owner, "biodivine_sys.xml_dom");

        let imported = py.import("biodivine_sys.sbml").unwrap();
        assert!(imported.is(&sbml));
        let species = imported.getattr("Species").unwrap();
        let owner: String = species.getattr("__module__").unwrap().extract().unwrap();
        assert_eq!(owner, "biodivine_sys.sbml");

        // The two submodules share one Python class per XML type: an SBML object's `element` is
        // xml-dom's `Element`, so the class an SBML accessor returns is the xml-dom one.
        let source = "<sbml xmlns=\"http://www.sbml.org/sbml/level3/version2/core\" \
                      level=\"3\" version=\"2\"><model/></sbml>";
        let parsed = sbml
            .getattr("Sbml")
            .unwrap()
            .call_method1("read_str", (source,))
            .unwrap();
        let root = parsed.getattr("element").unwrap();
        let root_type: String = root
            .get_type()
            .getattr("__name__")
            .unwrap()
            .extract()
            .unwrap();
        assert_eq!(root_type, "Element");
        assert!(
            root.is_instance(&xml_dom.getattr("Element").unwrap())
                .unwrap()
        );

        // The model I/O submodules: the converters of the io-logical wrapper, the BMA wrapper's
        // classes, and the two bridge functions that convert between the two wrappers' BMA model
        // classes through the Rust values.
        let io_logical = module.getattr("io_logical").unwrap();
        assert!(io_logical.hasattr("LogicalModel").unwrap());
        assert!(io_logical.hasattr("bma_to_logical").unwrap());
        assert!(io_logical.hasattr("io_bma_to_logical").unwrap());
        assert!(io_logical.hasattr("io_logical_to_bma_model").unwrap());
        let imported = py.import("biodivine_sys.io_logical").unwrap();
        assert!(imported.is(&io_logical));

        let io_bma = module.getattr("io_bma").unwrap();
        assert!(io_bma.hasattr("BmaModel").unwrap());
        let imported = py.import("biodivine_sys.io_bma").unwrap();
        assert!(imported.is(&io_bma));

        // The bridge, end to end: a BMA model of the BMA wrapper converts to the common model,
        // and the common model converts back to a BMA model of the BMA wrapper.
        let model = io_bma
            .getattr("BmaModel")
            .unwrap()
            .call_method1(
                "from_json_string",
                (r#"{"Model":{"Name":"bridge","Variables":[{"Name":"a","Id":1,"RangeFrom":0,"RangeTo":1,"Formula":"1"}],"Relationships":[]},"Layout":{}}"#,),
            )
            .unwrap();
        let conversion = io_logical
            .call_method1("io_bma_to_logical", (model.clone(),))
            .unwrap();
        let logical = conversion.getattr("value").unwrap();
        assert_eq!(logical.len().unwrap(), 1);
        assert!(
            !logical
                .call_method1("find_variable", ("a",))
                .unwrap()
                .is_none()
        );
        let back = io_logical
            .call_method1("io_logical_to_bma_model", (logical,))
            .unwrap()
            .getattr("value")
            .unwrap();
        let text: String = back
            .getattr("to_json_string")
            .unwrap()
            .call0()
            .unwrap()
            .extract()
            .unwrap();
        // The common model carries no model name, so the written model has none; the variable is
        // what survives the round trip.
        assert!(text.contains("Variables"));
        assert!(text.contains("\"a\""));
        // The converted model is the BMA wrapper's class, not the io-logical wrapper's.
        assert!(
            back.is_instance(&io_bma.getattr("BmaModel").unwrap())
                .unwrap()
        );

        // The bridge carries the options of the caller: the BMA import options and the
        // conversion options are optional arguments, and a default options object behaves
        // like no options at all.
        let import_options = io_logical
            .getattr("BmaImportOptions")
            .unwrap()
            .call0()
            .unwrap();
        let defaulted = io_logical
            .call_method1("io_bma_to_logical", (model.clone(), import_options))
            .unwrap()
            .getattr("value")
            .unwrap();
        assert_eq!(defaulted.len().unwrap(), 1);
        let options = io_logical
            .getattr("ConversionOptions")
            .unwrap()
            .call0()
            .unwrap();
        let back_with_options = io_logical
            .call_method1("io_logical_to_bma_model", (defaulted, options))
            .unwrap()
            .getattr("value")
            .unwrap();
        assert!(
            back_with_options
                .is_instance(&io_bma.getattr("BmaModel").unwrap())
                .unwrap()
        );
    });
}
