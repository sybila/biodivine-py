# `biodivine.sbml` API reference

The reference follows the core, MathML, and Level 3 package structure of the Rust library.
Classes are imported from `biodivine.sbml`.

```{toctree}
:maxdepth: 1

api-core
api-mathml
api-arrays
api-comp
api-distrib
api-dyn
api-fbc
api-groups
api-layout
api-multi
api-qual
api-req
```

## Documents

```{eval-rst}
.. automodule:: biodivine.sbml.document
   :members:
```

## Namespace constants and functions

```{eval-rst}
.. py:module:: biodivine.sbml

.. autodata:: biodivine.sbml.MAX_DOCUMENT_DEPTH

.. autodata:: biodivine.sbml.ARRAYS_NAMESPACE_URLS

.. autodata:: biodivine.sbml.COMP_NAMESPACE_URLS

.. autodata:: biodivine.sbml.DISTRIB_NAMESPACE_URLS

.. autodata:: biodivine.sbml.DYN_NAMESPACE_URLS

.. autodata:: biodivine.sbml.FBC_NAMESPACE_URLS

.. autodata:: biodivine.sbml.GROUPS_NAMESPACE_URLS

.. autodata:: biodivine.sbml.LAYOUT_NAMESPACE_URLS

.. autodata:: biodivine.sbml.MULTI_NAMESPACE_URLS

.. autodata:: biodivine.sbml.NS_ARRAYS

.. autodata:: biodivine.sbml.NS_COMP

.. autodata:: biodivine.sbml.NS_DISTRIB

.. autodata:: biodivine.sbml.NS_DYN

.. autodata:: biodivine.sbml.NS_EMPTY

.. autodata:: biodivine.sbml.NS_FBC

.. autodata:: biodivine.sbml.NS_GROUPS

.. autodata:: biodivine.sbml.NS_HTML

.. autodata:: biodivine.sbml.NS_LAYOUT

.. autodata:: biodivine.sbml.NS_MATHML

.. autodata:: biodivine.sbml.NS_MULTI

.. autodata:: biodivine.sbml.NS_QUAL

.. autodata:: biodivine.sbml.NS_REQ

.. autodata:: biodivine.sbml.NS_SBML_CORE

.. autodata:: biodivine.sbml.NS_XSI

.. autodata:: biodivine.sbml.QUAL_NAMESPACE_URLS

.. autodata:: biodivine.sbml.REQ_NAMESPACE_URLS

.. autodata:: biodivine.sbml.SBML_ROOT_NAMESPACES

.. autodata:: biodivine.sbml.URL_EMPTY

.. autodata:: biodivine.sbml.URL_HTML

.. autodata:: biodivine.sbml.URL_MATHML

.. autodata:: biodivine.sbml.URL_PACKAGE_ARRAYS

.. autodata:: biodivine.sbml.URL_PACKAGE_COMP

.. autodata:: biodivine.sbml.URL_PACKAGE_DISTRIB

.. autodata:: biodivine.sbml.URL_PACKAGE_DYN

.. autodata:: biodivine.sbml.URL_PACKAGE_FBC

.. autodata:: biodivine.sbml.URL_PACKAGE_GROUPS

.. autodata:: biodivine.sbml.URL_PACKAGE_LAYOUT

.. autodata:: biodivine.sbml.URL_PACKAGE_MULTI

.. autodata:: biodivine.sbml.URL_PACKAGE_QUAL

.. autodata:: biodivine.sbml.URL_PACKAGE_REQ

.. autodata:: biodivine.sbml.URL_SBML_CORE

.. autodata:: biodivine.sbml.URL_XSI

.. autofunction:: biodivine.sbml.is_package_namespace_of

.. autofunction:: biodivine.sbml.package_of_namespace_url

.. autofunction:: biodivine.sbml.package_urls_of

.. autofunction:: biodivine.sbml.set_xsi_type

.. autofunction:: biodivine.sbml.written_url_of
```

## Formula and reference editing

```{eval-rst}
.. autoclass:: biodivine.sbml.InfixDiagnostic
.. autoclass:: biodivine.sbml.InfixError
.. autoclass:: biodivine.sbml.PrintedFormula
.. autodata:: biodivine.sbml.OPAQUE_MARKER
.. autofunction:: biodivine.sbml.parse_infix
.. autofunction:: biodivine.sbml.print_infix
.. automodule:: biodivine.sbml.references
   :members:
```

## Validation

```{eval-rst}
.. automodule:: biodivine.sbml.validation
   :members:
```

## Errors

```{eval-rst}
.. automodule:: biodivine.sbml.errors
   :members:
```
