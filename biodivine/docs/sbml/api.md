# `biodivine.sbml` API reference

Every public module of `biodivine.sbml`. The docstrings come from the Python wrappers and, where a
method delegates, from the native bindings; the Rust-level documentation of the same behaviour,
including which specification rule each check implements, is in the rustdoc of `biodivine-lib-sbml`
(its `documentation` module).

## Package

```{eval-rst}
.. automodule:: biodivine.sbml
   :members:
   :exclude-members: Document, SbmlObject, SbmlList, Issue, ValidationResult, RuleSet, RuleDescriptor, RuleKind, Severity, Math, MathNode, MathNodeKind, MathOperator, MathConstant, MathSymbol, MathArity, SbmlUnits, SbmlError, SbmlXmlError, SbmlDocumentError, SbmlUnsupportedLevelError, SbmlIoError, SbmlNestingDepthError, SbmlCancelledError, SbmlValidationError
```

## Documents

```{eval-rst}
.. automodule:: biodivine.sbml.document
   :members:
```

## The object model

```{eval-rst}
.. automodule:: biodivine.sbml.objects
   :members:
   :undoc-members:
```

```{eval-rst}
.. automodule:: biodivine.sbml.list
   :members:
```

## Validation

```{eval-rst}
.. automodule:: biodivine.sbml.validation
   :members:
```

## MathML

```{eval-rst}
.. automodule:: biodivine.sbml.math
   :members:
```

## Errors

```{eval-rst}
.. automodule:: biodivine.sbml.errors
   :members:
```
