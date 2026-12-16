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
        assert_eq!(all, ["__version__", "xml_dom", "sbml"]);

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
    });
}
