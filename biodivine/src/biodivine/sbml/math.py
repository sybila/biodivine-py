"""MathML formulas, as typed Python objects.

An SBML formula is a tree of MathML elements, and this module exposes it as a tree of
:class:`MathNode` objects: a node knows what it is (:attr:`MathNode.kind`), which children it has
(:attr:`MathNode.children`), and how to build the next node (the construction helpers). The subset
is the one SBML permits, and the operators, constants and symbols it contains are closed sets, so
:class:`MathOperator`, :class:`MathConstant` and :class:`MathSymbol` name their values as attributes
(``MathOperator.TIMES``, ``MathConstant.PI``).

A formula lives in a ``<math>`` element: :class:`Math` is that element (the value of
``kinetic_law.math``), and :meth:`Math.set_expression` attaches a node tree to it.

Example::

    from biodivine import sbml

    # `source` is a document with a species "s" and a parameter "k".
    document = sbml.reads(source)
    reaction = sbml.Reaction.new_empty(document)
    reaction.id = "r"
    reaction.reversible = False
    document.model.create_reactions().append(reaction)

    law = reaction.create_kinetic_law()
    formula = law.create_math()
    formula.set_expression(
        sbml.MathNode.apply(
            document,
            sbml.MathOperator.TIMES,
            [sbml.MathNode.ci(document, "k"), sbml.MathNode.ci(document, "s")],
        )
    )
    formula.expression.kind                   # MathNodeKind(apply)

:doc:`/sbml/index` is the guide to this module: its formulas section builds the same tree on a
document it reads first.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, List, Optional, Tuple, Union

from biodivine_sys import sbml as _sys

from ._convert import register, unwrap, wrap
from .errors import SbmlError


class _MathValue:
    """Base of the closed MathML sets: one value of a native enumeration.

    The sets (the operators, the constants, the symbols, the arities and the node kinds) are
    *closed*: the specification fixes their members, and each member is a value that compares by
    what it is. A value of this package wraps the native one, so nothing of the native module
    escapes into a caller's hands.
    """

    __slots__ = ("_native",)

    def __init__(self, native: Any) -> None:
        object.__setattr__(self, "_native", native)

    @classmethod
    def _wrap(cls, native: Any) -> Any:
        """Wraps a native value (the conversion registry's entry point)."""
        return cls(native)

    @property
    def name(self) -> str:
        """The name of this value: the spelling the document uses."""
        return self._native.name

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.name})"

    def __eq__(self, other: Any) -> bool:
        return type(other) is type(self) and self._native == other._native

    def __hash__(self) -> int:
        return hash((type(self).__name__, self.name))


class MathArity(_MathValue):
    """How many arguments an operator takes."""

    _NAMES = ("UNARY", "BINARY", "UNARY_OR_BINARY", "NARY")

    @property
    def name(self) -> str:
        """The spelling the document uses: ``unary``, ``binary``, ``unary_or_binary`` or ``nary``."""
        return str(self._native)

    @staticmethod
    def by_name(name: str) -> MathArity:
        """The arity a document spells `name`."""
        attribute = name.upper()
        if attribute not in MathArity._NAMES:
            raise ValueError(f"no arity is named {name!r}")
        return getattr(MathArity, attribute)


class MathOperator(_MathValue):
    """One of the operators the SBML subset of MathML contains."""

    @property
    def arity(self) -> MathArity:
        """How many arguments this operator takes."""
        return MathArity._wrap(self._native.arity)

    @staticmethod
    def from_name(name: str) -> Optional[MathOperator]:
        """The operator the document spells `name`, or ``None`` when the subset has no such one."""
        found = _sys.MathOperator.from_name(name)
        return None if found is None else MathOperator._wrap(found)

    def node(self, document: Any) -> "MathNode":
        """The node for this operator, to be used as the operator of an ``apply``."""
        return MathNode._wrap(self._native.node(unwrap(document)))


class MathConstant(_MathValue):
    """One of the constants the SBML subset of MathML contains."""

    @staticmethod
    def from_name(name: str) -> Optional[MathConstant]:
        """The constant the document spells `name`, or ``None`` when the subset has no such one."""
        found = _sys.MathConstant.from_name(name)
        return None if found is None else MathConstant._wrap(found)


class MathSymbol(_MathValue):
    """One of the symbols SBML adds to MathML (``time``, ``avogadro``, ``rateOf``, ``delay``).

    A symbol is identified by the URL that documents it rather than by a name of its own, so the
    ``name`` of a symbol is the last segment of that URL (``time``, ``avogadro``, ``rateOf``,
    ``delay``) and the class carries one attribute per symbol.
    """

    @property
    def name(self) -> str:
        """The name of this symbol: the last segment of its URL."""
        return (self._native.definition_url or "").rpartition("/")[2]

    @property
    def definition_url(self) -> Optional[str]:
        """The URL that documents this symbol, when the specification names one."""
        return self._native.definition_url

    @staticmethod
    def from_url(url: str) -> Optional[MathSymbol]:
        """The symbol a URL documents, or ``None`` when no symbol uses it."""
        found = _sys.MathSymbol.from_url(url)
        return None if found is None else MathSymbol._wrap(found)


class MathNodeKind(_MathValue):
    """What a node is: a declared element kind, an operator or a constant.

    The class carries one attribute per kind, so a comparison reads as
    ``node.kind == MathNodeKind.APPLY``.
    """

    @property
    def name(self) -> str:
        """The local name of the element this kind describes."""
        return self._native.element_name

    @property
    def element_name(self) -> str:
        """The local name of the element this kind describes."""
        return self._native.element_name

    @property
    def is_declared_element(self) -> bool:
        """Whether the kind is one this layer wraps in a type of its own."""
        return self._native.is_declared_element


class SbmlUnits:
    """The `units` attribute of a `cn` element, with the conversions of the specification.

    A `cn` may carry a unit expression (`units="mole"`), and this view reads it as a value: it knows
    whether the attribute is there, what it says, and it writes a value back.
    """

    __slots__ = ("_native",)

    def __init__(self, native: Any) -> None:
        object.__setattr__(self, "_native", native)

    @classmethod
    def _wrap(cls, native: Any) -> "SbmlUnits":
        return cls(native)

    @staticmethod
    def new(element: Any) -> "SbmlUnits":
        """The view of the `units` attribute of `element`."""
        return SbmlUnits(_sys.SbmlUnits.new(unwrap(element)))

    @property
    def element(self) -> Any:
        """The element the attribute lives on."""
        return wrap(self._native.element)

    def get(self) -> Optional[str]:
        """The value of the attribute, or ``None`` when it is absent. Invalid values raise ``ValueError``."""
        return self._native.get()

    def get_checked(self) -> Optional[str]:
        """The value of the attribute, raising when it does not convert."""
        return self.get()

    def set(self, value: Optional[str]) -> None:
        """Writes the attribute, or removes it when the value is ``None``."""
        if value is None:
            self.clear()
        else:
            self.set_some(value)

    def set_some(self, value: str) -> None:
        """Writes the attribute."""
        self._native.set_some(value)

    def is_set(self) -> bool:
        """Whether the attribute is there."""
        return self._native.is_set()

    def clear(self) -> None:
        """Removes the attribute."""
        self._native.clear()


def _operator(operator: Any) -> Any:
    """The native operator of an `apply`: a built-in operator, or any node."""
    if isinstance(operator, MathNode):
        return unwrap(operator)
    if isinstance(operator, MathOperator):
        return operator._native
    raise TypeError(
        "the operator of an `apply` is a MathOperator or a MathNode, "
        f"got {type(operator).__name__}"
    )


def _copy_members(cls: type, native: Any) -> None:
    """Copies the members of a native set onto the class of this package.

    The set is closed and the native class carries one attribute per member under the spelling the
    documentation uses (`MathConstant.EXPONENTIAL_E`, `MathOperator.PLUS`), so the attributes are
    taken from it rather than repeated here; `ALL` becomes a list of wrapped values.
    """
    for attribute in dir(native):
        if not attribute.isupper():
            continue
        value = getattr(native, attribute)
        if isinstance(value, (list, tuple)):
            setattr(cls, attribute, [cls._wrap(member) for member in value])
        else:
            setattr(cls, attribute, cls._wrap(value))


for _class, _native in (
    (MathArity, _sys.MathArity),
    (MathOperator, _sys.MathOperator),
    (MathConstant, _sys.MathConstant),
    (MathSymbol, _sys.MathSymbol),
    (MathNodeKind, _sys.MathNodeKind),
):
    _copy_members(_class, _native)
    register(_native, _class)



register(_sys.SbmlUnits, SbmlUnits)


#: Marker used by the infix printer for unsupported subtrees.
OPAQUE_MARKER = _sys.OPAQUE_MARKER


@dataclass(frozen=True)
class InfixDiagnostic:
    """A formula parse diagnostic with a half-open UTF-8 byte range."""

    start: int
    end: int
    message: str


class InfixError(SbmlError, ValueError):
    """A formula could not be parsed. The diagnostics locate the syntax errors."""

    def __init__(self, diagnostics: Tuple[InfixDiagnostic, ...]) -> None:
        message = "; ".join(diagnostic.message for diagnostic in diagnostics)
        super().__init__(message or "Could not parse the infix formula.")
        self.diagnostics = diagnostics


@dataclass(frozen=True)
class PrintedFormula:
    """A printed formula and whether it can be parsed back without losing content."""

    text: str
    is_losslessly_editable: bool


def parse_infix(document: Any, text: str) -> MathNode:
    """Parse infix text into a detached MathML node owned by the given document.

    Accepts an SBML or XML DOM document. Raises :class:`InfixError` for invalid syntax.
    """
    node, diagnostics = _sys.parse_infix(unwrap(document), text)
    if node is None:
        raise InfixError(tuple(InfixDiagnostic(*error) for error in diagnostics))
    return MathNode._wrap(node)


def print_infix(node: MathNode) -> PrintedFormula:
    """Print a MathML node in the supported subset of libSBML Level 3 formula syntax."""
    return PrintedFormula(*_sys.print_infix(unwrap(node)))


class MathNode:
    """One node of an SBML formula.

    A node is a *view* of one MathML element: reading it reads the document, and building one
    creates a detached element that is attached with :meth:`push` or
    :meth:`Math.set_expression`. The construction helpers take the document the new elements belong
    to (an :class:`biodivine.xml_dom.Document`).
    """

    __slots__ = ("_native",)

    def __init__(self, native: Any) -> None:
        object.__setattr__(self, "_native", native)

    @classmethod
    def _wrap(cls, native: Any) -> "MathNode":
        return cls(native)

    @property
    def kind(self) -> MathNodeKind:
        """What this node is, as a :class:`MathNodeKind` value."""
        return MathNodeKind._wrap(self._native.kind)

    @property
    def element_name(self) -> str:
        """The local name of the element this node is (e.g. ``"ci"`` or ``"plus"``)."""
        return self._native.element_name

    @property
    def children(self) -> List["MathNode"]:
        """The child nodes that are in the SBML subset, in document order."""
        return [MathNode._wrap(child) for child in self._native.children]

    @property
    def raw_children(self) -> List[Any]:
        """Every child element, including the ones outside the subset."""
        return [wrap(child) for child in self._native.raw_children]

    @property
    def parent(self) -> Optional["MathNode"]:
        """The parent node, or ``None`` when this node is the root of its formula."""
        native = self._native.parent
        return None if native is None else MathNode._wrap(native)

    @property
    def element(self) -> Any:
        """The XML element of this node (an :class:`biodivine.xml_dom.Element`)."""
        return wrap(self._native.element)

    def push(self, node: "MathNode") -> None:
        """Appends a node as the last child of this node."""
        self._native.push(unwrap(node))

    def set_children(self, nodes: List["MathNode"]) -> None:
        """Replaces every child of this node."""
        self._native.set_children([unwrap(node) for node in nodes])

    def clear_children(self) -> None:
        """Removes every child of this node."""
        self._native.clear_children()

    @staticmethod
    def try_from_element(element: Any) -> Optional["MathNode"]:
        """The node view of an element, or ``None`` when it is outside the subset."""
        native = _sys.MathNode.try_from_element(unwrap(element))
        return None if native is None else MathNode._wrap(native)

    # -- the construction helpers --------------------------------------------------------------

    @staticmethod
    def apply(
        document: Any,
        operator: Union[MathOperator, "MathNode"],
        arguments: List["MathNode"],
    ) -> "MathNode":
        """An ``<apply>`` element: ``operator`` applied to ``arguments``.

        The operator is either a built-in operator of the subset (``MathOperator.TIMES``) or any
        node, which is how a formula calls a ``functionDefinition`` or uses a ``csymbol``.
        """
        native = _sys.MathNode.apply(
            unwrap(document),
            _operator(operator),
            [unwrap(argument) for argument in arguments],
        )
        return MathNode._wrap(native)

    @staticmethod
    def ci(document: Any, symbol: str) -> "MathNode":
        """A ``<ci>`` element: a reference to an identifier of the model."""
        return MathNode._wrap(_sys.MathNode.ci(unwrap(document), symbol))

    @staticmethod
    def cn(document: Any, payload: str) -> "MathNode":
        """A ``<cn>`` element with the given payload (the spelling the document uses)."""
        return MathNode._wrap(_sys.MathNode.cn(unwrap(document), payload))

    @staticmethod
    def integer(document: Any, value: int) -> "MathNode":
        """A ``<cn>`` element holding an integer."""
        return MathNode._wrap(_sys.MathNode.integer(unwrap(document), value))

    @staticmethod
    def real(document: Any, value: float) -> "MathNode":
        """A ``<cn>`` element holding a real number."""
        return MathNode._wrap(_sys.MathNode.real(unwrap(document), value))

    @staticmethod
    def rational(document: Any, numerator: int, denominator: int) -> "MathNode":
        """A ``<cn>`` element holding a rational number."""
        return MathNode._wrap(_sys.MathNode.rational(unwrap(document), numerator, denominator))

    @staticmethod
    def e_notation(document: Any, mantissa: float, exponent: int) -> "MathNode":
        """A ``<cn>`` element holding a number in e-notation."""
        return MathNode._wrap(_sys.MathNode.e_notation(unwrap(document), mantissa, exponent))

    @staticmethod
    def sep(document: Any) -> "MathNode":
        """A ``<sep/>`` element."""
        return MathNode._wrap(_sys.MathNode.sep(unwrap(document)))

    @staticmethod
    def csymbol(document: Any, symbol: MathSymbol, name: str) -> "MathNode":
        """A ``<csymbol>`` element for one of the SBML symbols (``time``, ``avogadro``, …)."""
        return MathNode._wrap(_sys.MathNode.csymbol(unwrap(document), unwrap(symbol), name))

    @staticmethod
    def bvar(document: Any, name: str) -> "MathNode":
        """A ``<bvar>`` element bound to ``name``."""
        return MathNode._wrap(_sys.MathNode.bvar(unwrap(document), name))

    @staticmethod
    def apply_with(document: Any, operator: "MathNode", arguments: List["MathNode"]) -> "MathNode":
        """An ``<apply>`` element whose operator is any node (a ``csymbol``, a ``ci``, ...)."""
        return MathNode.apply(document, operator, arguments)

    @staticmethod
    def csymbol_with_url(document: Any, url: str, name: str) -> "MathNode":
        """A ``<csymbol>`` element whose definition URL is given as a string."""
        return MathNode._wrap(_sys.MathNode.csymbol_with_url(unwrap(document), url, name))

    @staticmethod
    def lambda_(document: Any, arguments: List[str], body: "MathNode") -> "MathNode":
        """A ``<lambda>`` element over ``arguments`` with ``body``.

        The name has a trailing underscore because ``lambda`` is a Python keyword; the Rust API calls
        it ``lambda``.
        """
        # `lambda` is a Python keyword, so the native name is reached through `getattr`.
        return MathNode._wrap(getattr(_sys.MathNode, "lambda")(unwrap(document), arguments, unwrap(body)))

    @staticmethod
    def degree(document: Any, value: "MathNode") -> "MathNode":
        """A ``<degree>`` element (the degree of a ``<root>``)."""
        return MathNode._wrap(_sys.MathNode.degree(unwrap(document), unwrap(value)))

    @staticmethod
    def logbase(document: Any, value: "MathNode") -> "MathNode":
        """A ``<logbase>`` element (the base of a ``<log>``)."""
        return MathNode._wrap(_sys.MathNode.logbase(unwrap(document), unwrap(value)))

    @staticmethod
    def piece(document: Any, value: "MathNode", condition: "MathNode") -> "MathNode":
        """A ``<piece>`` element: ``value`` when ``condition`` holds."""
        return MathNode._wrap(_sys.MathNode.piece(unwrap(document), unwrap(value), unwrap(condition)))

    @staticmethod
    def otherwise(document: Any, value: "MathNode") -> "MathNode":
        """An ``<otherwise>`` element (the default branch of a ``<piecewise>``)."""
        return MathNode._wrap(_sys.MathNode.otherwise(unwrap(document), unwrap(value)))

    @staticmethod
    def semantics(document: Any, body: "MathNode", annotations: List["MathNode"]) -> "MathNode":
        """A ``<semantics>`` element over ``body`` with the given annotations."""
        return MathNode._wrap(
            _sys.MathNode.semantics(
                unwrap(document), unwrap(body), [unwrap(annotation) for annotation in annotations]
            )
        )

    @staticmethod
    def annotation(document: Any, encoding: str, text: str) -> "MathNode":
        """An ``<annotation>`` element with the given encoding and text."""
        return MathNode._wrap(_sys.MathNode.annotation(unwrap(document), encoding, text))

    @staticmethod
    def annotation_xml(document: Any, encoding: str) -> "MathNode":
        """An ``<annotation-xml>`` element with the given encoding."""
        return MathNode._wrap(_sys.MathNode.annotation_xml(unwrap(document), encoding))

    @staticmethod
    def piecewise(document: Any, pieces: List[Any], otherwise: Optional["MathNode"] = None) -> "MathNode":
        """A ``<piecewise>`` element; each piece is a ``(value, condition)`` pair."""
        return MathNode._wrap(
            _sys.MathNode.piecewise(
                unwrap(document),
                [(unwrap(value), unwrap(condition)) for value, condition in pieces],
                None if otherwise is None else unwrap(otherwise),
            )
        )

    @staticmethod
    def root(document: Any, radicand: "MathNode", degree: Optional["MathNode"] = None) -> "MathNode":
        """A ``<root>`` application of ``radicand`` with an optional ``degree``."""
        return MathNode._wrap(
            _sys.MathNode.root(
                unwrap(document),
                unwrap(radicand),
                None if degree is None else unwrap(degree),
            )
        )

    @staticmethod
    def log(document: Any, argument: "MathNode", base: Optional["MathNode"] = None) -> "MathNode":
        """A ``<log>`` application of ``argument`` with an optional ``base``."""
        return MathNode._wrap(
            _sys.MathNode.log(
                unwrap(document),
                unwrap(argument),
                None if base is None else unwrap(base),
            )
        )

    def __str__(self) -> str:
        return str(self._native)

    def __repr__(self) -> str:
        return f"MathNode({self.element_name})"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, MathNode):
            return NotImplemented
        return self.element == other.element

    def __hash__(self) -> int:
        return hash(self.element)


class Math:
    """The ``<math>`` element that holds a formula (the value of ``kinetic_law.math``).

    The formula itself is a tree of :class:`MathNode` objects; this class is the element that holds
    the tree, and :meth:`set_expression` attaches one.
    """

    __slots__ = ("_native",)

    def __init__(self, native: Any) -> None:
        object.__setattr__(self, "_native", native)

    @classmethod
    def _wrap(cls, native: Any) -> "Math":
        return cls(native)

    @property
    def expression(self) -> Optional["MathNode"]:
        """The formula of this element as a typed node, or ``None`` when it is empty."""
        native = self._native.expression
        return None if native is None else MathNode._wrap(native)

    @property
    def node(self) -> "MathNode":
        """The formula of this element as a typed node.

        Raises:
            ValueError: if the element does not hold a formula of the SBML subset.
        """
        return MathNode._wrap(self._native.node)

    @property
    def nodes(self) -> List["MathNode"]:
        """Every child node of the formula, in document order."""
        return [MathNode._wrap(node) for node in self._native.nodes]

    @property
    def element(self) -> Any:
        """The XML element of this object (an :class:`biodivine.xml_dom.Element`)."""
        return wrap(self._native.element)

    def set_expression(self, expression: "MathNode") -> None:
        """Replaces the formula of this element with ``expression``."""
        self._native.set_expression(unwrap(expression))

    def push(self, node: "MathNode") -> None:
        """Appends a node as a child of this element."""
        self._native.push(unwrap(node))

    def clear(self) -> None:
        """Removes every child of this element."""
        self._native.clear()

    def __repr__(self) -> str:
        return f"Math({self._native})"

    def __str__(self) -> str:
        return str(self._native)


register(_sys.MathNode, MathNode)
register(_sys.Math, Math)

__all__ = [
    "InfixDiagnostic",
    "InfixError",
    "Math",
    "MathArity",
    "MathConstant",
    "MathNode",
    "MathNodeKind",
    "MathOperator",
    "MathSymbol",
    "OPAQUE_MARKER",
    "PrintedFormula",
    "SbmlUnits",
    "parse_infix",
    "print_infix",
]
