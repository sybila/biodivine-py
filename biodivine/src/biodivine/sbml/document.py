"""The SBML document: the container of a model, and the entry point of this module.

A document is a cheap, thread-safe handle to the XML tree plus the ``<sbml>`` element, so it can be
passed around and shared between threads. Reading keeps the text of the document verbatim: a
read/edit/write cycle does not rewrite ``notes``, ``annotation`` or MathML content, and only the text
the specification *interprets* as a value (an identifier, a number, an enumerated value) is read
with the whitespace rules of its XML Schema type.

Example::

    from biodivine import sbml

    document = sbml.read("model.sbml")
    print(document.level, document.version)

    result = document.validate()
    if result:
        for issue in result.errors:
            print(issue)

    model = document.model
    if model is not None:
        print(model.species)

    document.write("copy.sbml")

:doc:`/sbml/index` is the guide to this module, with the same material and runnable examples.
"""

from __future__ import annotations

from typing import Any, List, Optional, Union

from biodivine_sys import sbml as _sys

from ._convert import register, wrap
from .errors import SbmlValidationError
from .validation import ValidationResult


class Document:
    """An SBML document: the ``<sbml>`` container, its model and its validation report.

    The object wraps the native document; every accessor is a property, and the operations that read
    or write a whole file release the GIL while they work, so another thread keeps running and a
    signal handler can interrupt them.
    """

    __slots__ = ("_native",)

    def __init__(self, native: Any) -> None:
        object.__setattr__(self, "_native", native)

    @classmethod
    def _wrap(cls, native: Any) -> "Document":
        """Wraps a native container object (the conversion registry's entry point)."""
        return cls(native)

    # -- reading and writing -------------------------------------------------------------------

    @classmethod
    def read(cls, path: Union[str, "Any"]) -> "Document":
        """Reads and parses an SBML document from a file.

        Raises:
            SbmlXmlError: if the file is not a well-formed XML document.
            SbmlDocumentError: if the document has no root element.
            SbmlIoError: if the file cannot be read.
        """
        return cls(_sys.Sbml.read_path(path))

    @classmethod
    def reads(cls, text: str) -> "Document":
        """Parses an SBML document from a string.

        Raises:
            SbmlXmlError: if the string is not a well-formed XML document.
            SbmlDocumentError: if the document has no root element.
        """
        return cls(_sys.Sbml.read_str(text))

    def write(self, path: Union[str, "Any"]) -> None:
        """Serializes the document into a file.

        Raises:
            SbmlIoError: if the file cannot be written.
        """
        self._native.write_path(path)

    def to_string(self) -> str:
        """Serializes the document into a string.

        The text is the document as it is: an element the library created carries the namespace
        declarations it needs, and everything else is written exactly as it was read.
        """
        return self._native.to_xml_string()

    # -- the container -------------------------------------------------------------------------

    @property
    def level(self) -> Optional[int]:
        """The declared SBML level, or ``None`` when the attribute is missing or malformed."""
        return self._native.level

    @property
    def version(self) -> Optional[int]:
        """The declared SBML version, or ``None`` when the attribute is missing or malformed."""
        return self._native.version

    @property
    def model(self) -> Optional[Any]:
        """The :class:`~biodivine.sbml.Model`, or ``None`` when the document has none."""
        native = self._native.model
        return None if native is None else wrap(native)

    def create_model(self) -> Any:
        """Creates the ``<model>`` element if it does not exist, and returns it."""
        return wrap(self._native.create_model())

    # The Hierarchical Model Composition package puts the models a document *defines* beside its
    # model, as children of the ``<sbml>`` container; the two lists below are the only accessors of
    # the document that a package adds to it.

    @property
    def model_definitions(self) -> Optional[List[Any]]:
        """The ``<comp:modelDefinition>`` objects of this document, or ``None``.

        A definition is a whole model that exists for later use: the
        :class:`~biodivine.sbml.ModelDefinition` class is that model, and ``upcast()`` of it gives
        the core :class:`~biodivine.sbml.Model` view with the usual accessors.
        """
        native = self._native.model_definitions
        return None if native is None else [wrap(item) for item in native]

    @property
    def external_model_definitions(self) -> Optional[List[Any]]:
        """The ``<comp:externalModelDefinition>`` objects of this document, or ``None``.

        An external definition names a model in another file (``comp:source``); this library reads
        and writes the reference and does not open the other file.
        """
        native = self._native.external_model_definitions
        return None if native is None else [wrap(item) for item in native]

    @property
    def root(self) -> Any:
        """The ``<sbml>`` element (an :class:`biodivine.xml_dom.Element`): the raw XML view."""
        return wrap(self._native.element)

    @property
    def xml_document(self) -> Any:
        """The XML document behind this document, as a :class:`biodivine.xml_dom.Document`.

        Creating a detached object needs the document it belongs to, and this is the handle to pass
        to the constructors: ``Species.new_empty(document)`` accepts either this object, this XML
        document, or the :class:`Document` itself.
        """
        return wrap(self._native.element.document())

    @property
    def id(self) -> Optional[str]:
        """The ``id`` attribute of the container, or ``None``.

        The specification gives it no meaning, but it is part of ``SBase`` and a document may
        carry it.
        """
        return self._native.id

    @id.setter
    def id(self, value: Optional[str]) -> None:
        self._native.id = value

    @property
    def name(self) -> Optional[str]:
        """The ``name`` attribute of the container, or ``None``."""
        return self._native.name

    @name.setter
    def name(self, value: Optional[str]) -> None:
        self._native.name = value

    @property
    def meta_id(self) -> Optional[str]:
        """The ``metaid`` attribute of the container, or ``None``."""
        return self._native.meta_id

    @meta_id.setter
    def meta_id(self, value: Optional[str]) -> None:
        self._native.meta_id = value

    @property
    def sbo_term(self) -> Optional[str]:
        """The ``sboTerm`` attribute of the container, or ``None``."""
        return self._native.sbo_term

    @sbo_term.setter
    def sbo_term(self, value: Optional[str]) -> None:
        self._native.sbo_term = value

    @property
    def notes(self) -> Optional[Any]:
        """The ``notes`` child element, or ``None`` (an arbitrary XML subtree)."""
        return wrap(self._native.notes)

    @property
    def annotation(self) -> Optional[Any]:
        """The ``annotation`` child element, or ``None`` (an arbitrary XML subtree)."""
        return wrap(self._native.annotation)

    # -- validation ----------------------------------------------------------------------------

    def validate(self) -> ValidationResult:
        """Validates the document and returns the report.

        The report is iterable, has a length, and is true when it is not empty (the Python
        convention for a container), so ``if document.validate():`` asks whether there is any
        finding at all. Whether the document is *valid* is :attr:`is_valid`, which counts only the
        issues of severity ``ERROR``::

            result = document.validate()
            if not result.is_valid:
                print(result.errors)

        A document whose model could not be resolved (a foreign root namespace, or a published level
        this library does not model) reports rule ``20101`` or the ``unmodelled-level`` lint.
        A Level 2 document gets the ``partially-checked-level`` lint.

        Raises:
            SbmlNestingDepthError: if the document exceeds :data:`~biodivine.sbml.MAX_DOCUMENT_DEPTH`.
        """
        return ValidationResult(self._native.validate())

    def validate_strict(self) -> None:
        """Validates the document and raises when it has an issue of severity ``ERROR``.

        Raises:
            SbmlValidationError: if the document is not valid SBML. The exception's ``issues``
                attribute holds the :class:`~biodivine.sbml.ValidationResult`.
        """
        result = self.validate()
        errors = result.errors
        if errors:
            error = SbmlValidationError(f"the document has {len(errors)} errors")
            error.issues = result
            raise error

    @property
    def is_valid(self) -> bool:
        """Whether the document has no issue of severity ``ERROR``."""
        return self.validate().is_valid

    @property
    def issues(self) -> ValidationResult:
        """The validation report (the same as :meth:`validate`)."""
        return self.validate()

    # -- packages ------------------------------------------------------------------------------

    def activate_package(self, prefix: str, url: str) -> None:
        """Declares an SBML package in the document, so that its elements can be used.

        The package is given as the ``(prefix, url)`` pair the namespace constants of this module
        are, for example ``sbml.NS_FBC``.

        Raises:
            ValueError: if the pair is not a namespace this library knows, or the document rejects
                the declaration.
        """
        self._native.activate_package((prefix, url))

    def declares_package(self, prefix: str, url: str) -> bool:
        """Whether the document declares the version modeled by this library at its conventional prefix."""
        return self.declares_modelled_package(prefix, url)

    def declares_modelled_package(self, prefix: str, url: str) -> bool:
        """Whether the document declares the modeled package version at its conventional prefix."""
        return self._native.declares_modelled_package((prefix, url))

    def declares_any_package_version(self, prefix: str, url: str) -> bool:
        """Whether the document declares any published version of the package under any prefix."""
        return self._native.declares_package((prefix, url))

    def declared_package_prefix(self, prefix: str, url: str) -> str:
        """Returns the prefix in use for the package, including other published versions.

        Raises:
            ValueError: if the package is unknown or undeclared.
        """
        return self._native.declared_package_prefix((prefix, url))

    def __repr__(self) -> str:
        model = "model" if self._native.model is not None else "no model"
        return f"Document(level={self.level}, version={self.version}, {model})"

    def __str__(self) -> str:
        return self.to_string()


register(_sys.Sbml, Document)


def read(path: Union[str, "Any"]) -> Document:
    """Reads and parses an SBML document from a file (see :meth:`Document.read`)."""
    return Document.read(path)


def reads(text: str) -> Document:
    """Parses an SBML document from a string (see :meth:`Document.reads`)."""
    return Document.reads(text)


__all__ = ["Document", "read", "reads"]
