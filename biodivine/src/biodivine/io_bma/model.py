"""The BMA model classes: the model, its network and its parts."""

from __future__ import annotations

import os
from typing import Any, Dict, Iterator, List, Optional, Tuple, Union

import biodivine_sys.io_bma as _sys

__all__ = ["BmaModel", "BmaNetwork", "BmaRelationship", "BmaVariable"]


class BmaVariable:
    """One variable of a BMA network: its id, its name, its level range and its formula."""

    __slots__ = ("_native",)

    def __init__(self, native: Any) -> None:
        self._native = native

    @property
    def id(self) -> int:
        """The id of the variable, as the network holds it."""
        return self._native.id

    @property
    def name(self) -> str:
        """The name of the variable, as free text (the format holds no identifier rules)."""
        return self._native.name

    @property
    def range(self) -> Tuple[int, int]:
        """The inclusive level range of the variable, ``(min, max)``."""
        return tuple(self._native.range)  # type: ignore[return-value]

    @property
    def min_level(self) -> int:
        """The lowest level the variable takes."""
        return self._native.min_level

    @property
    def max_level(self) -> int:
        """The highest level the variable takes."""
        return self._native.max_level

    @property
    def is_boolean(self) -> bool:
        """Whether the variable is Boolean (its range is ``0..=1``)."""
        return self._native.is_boolean

    @property
    def has_constant_range(self) -> bool:
        """Whether the variable takes exactly one level."""
        return self._native.has_constant_range

    @property
    def formula_string(self) -> str:
        """The update function of the variable, with the library's own printer."""
        return self._native.formula_string

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, BmaVariable):
            return NotImplemented
        return self._native == other._native

    def __hash__(self) -> int:
        return hash(self._native)

    def __repr__(self) -> str:
        return "<BmaVariable: {} = {}>".format(self.id, self.formula_string)


class BmaRelationship:
    """One relationship of a BMA network: an edge between two variable ids."""

    __slots__ = ("_native",)

    def __init__(self, native: Any) -> None:
        self._native = native

    @property
    def id(self) -> int:
        """The id of the relationship, as the network holds it."""
        return self._native.id

    @property
    def source(self) -> int:
        """The id of the source variable."""
        return self._native.source

    @property
    def target(self) -> int:
        """The id of the target variable."""
        return self._native.target

    @property
    def relationship_type(self) -> str:
        """The type of the relationship: ``"Activator"``, ``"Inhibitor"``, or the file's own
        text for a type the library does not know."""
        return self._native.relationship_type

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, BmaRelationship):
            return NotImplemented
        return self._native == other._native

    def __hash__(self) -> int:
        return hash(self._native)

    def __repr__(self) -> str:
        return "<BmaRelationship: {} --{}--> {}".format(
            self.source, self.relationship_type, self.target
        )


class BmaNetwork:
    """The network of a BMA model: its variables and its relationships.

    The network obtained from a model is a *view* of it: editing the native network (through the
    native module) edits the model.
    """

    __slots__ = ("_native",)

    def __init__(self, native: Any) -> None:
        self._native = native

    @property
    def name(self) -> str:
        """The name of the network."""
        return self._native.name

    @property
    def variables(self) -> List[BmaVariable]:
        """The variables, in the order the network holds them."""
        return [BmaVariable(variable) for variable in self._native.variables]

    @property
    def relationships(self) -> List[BmaRelationship]:
        """The relationships, in the order the network holds them."""
        return [
            BmaRelationship(relationship) for relationship in self._native.relationships
        ]

    def find_variable(self, variable_id: int) -> Optional[BmaVariable]:
        """The variable with id `variable_id`, or ``None``."""
        found = self._native.find_variable(variable_id)
        return None if found is None else BmaVariable(found)

    def regulators(
        self, target_var: int, relationship: Optional[str] = None
    ) -> List[int]:
        """The ids of the variables that regulate `target_var`, in a deterministic order.

        With `relationship`, only the regulators of that kind (``"activation"`` or
        ``"inhibition"``).
        """
        return list(self._native.regulators(target_var, relationship))

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, BmaNetwork):
            return NotImplemented
        return self._native == other._native

    def __hash__(self) -> int:
        return hash(self._native)

    def __repr__(self) -> str:
        return "<BmaNetwork: {} variables>".format(len(self._native.variables))


class BmaModel:
    """A BMA model: the network, the layout and the metadata of a Boolean or multi-valued model.

    Supports ``len``, ``in`` and iteration over the variable names, equality, and the evaluation
    of a variable's update function under a valuation of levels.

    ``str`` is the JSON text of the model, the format's primary form; the XML form is
    :meth:`to_xml`.
    """

    __slots__ = ("_native",)

    def __init__(self, native: Any) -> None:
        self._native = native

    # -- reading and writing --------------------------------------------------------------------

    @classmethod
    def from_json(cls, text: str) -> "BmaModel":
        """Reads a model from its JSON text.

        Raises:
            BmaFormatError: if the text is not a BMA document; the exception carries ``kind``.
        """
        return cls(_sys.BmaModel.from_json_string(text))

    @classmethod
    def from_json_file(cls, path: Union[str, "os.PathLike[str]"]) -> "BmaModel":
        """Reads a model from the JSON file at `path`."""
        with open(os.fspath(path), encoding="utf-8") as source:
            return cls.from_json(source.read())

    @classmethod
    def from_xml(cls, text: str) -> "BmaModel":
        """Reads a model from its XML text.

        Raises:
            BmaFormatError: if the text is not a BMA document; the exception carries ``kind``.
        """
        return cls(_sys.BmaModel.from_xml_string(text))

    @classmethod
    def from_xml_file(cls, path: Union[str, "os.PathLike[str]"]) -> "BmaModel":
        """Reads a model from the XML file at `path`."""
        with open(os.fspath(path), encoding="utf-8") as source:
            return cls.from_xml(source.read())

    def to_json(self, pretty: bool = False) -> str:
        """The model as JSON text."""
        if pretty:
            return self._native.to_json_string_pretty()
        return self._native.to_json_string()

    def to_xml(self) -> str:
        """The model as XML text."""
        return self._native.to_xml_string()

    # -- inspection -----------------------------------------------------------------------------

    @property
    def network(self) -> BmaNetwork:
        """The network of the model."""
        return BmaNetwork(self._native.network)

    @property
    def variables(self) -> List[BmaVariable]:
        """The variables of the network, in the order it holds them."""
        return self.network.variables

    @property
    def metadata(self) -> Dict[str, str]:
        """The metadata of the model, in its deterministic order."""
        return dict(self._native.metadata)

    @property
    def is_boolean(self) -> bool:
        """Whether every variable is Boolean."""
        return bool(self._native.is_boolean)

    @property
    def max_variable_level(self) -> int:
        """The highest level any variable of the model takes."""
        return self._native.max_variable_level

    def variable(self, name: Union[str, int]) -> Optional[BmaVariable]:
        """The variable named `name` (or with id `name`), or ``None``."""
        for variable in self.variables:
            if variable.name == name or variable.id == name:
                return variable
        return None

    def evaluate(self, variable: Union[str, int], valuation: Dict[Any, int]) -> int:
        """The level the update function of `variable` selects under `valuation`.

        `valuation` maps variable names or ids to levels. The result is a level within the
        variable's range: the library normalises every input level from the range of the
        variable it comes from to the range of the evaluated variable (a level 1 of a Boolean
        variable reads as the top level of a variable whose range reaches higher), and the
        output is truncated into the range.

        Raises:
            EvaluationError: if the variable or a valuation entry names an unknown variable, the
                valuation lacks a needed variable, the function has no update function or its
                formula does not read, or an arithmetic operation does not exist.
        """
        target = self.variable(variable)
        if target is None:
            raise KeyError("the model has no variable {!r}".format(variable))
        table: Dict[int, int] = {}
        for key, level in valuation.items():
            entry = self.variable(key)
            if entry is None:
                raise KeyError("the model has no variable {!r}".format(key))
            table[entry.id] = level
        return self._native.evaluate(target.id, table)

    # -- the protocols --------------------------------------------------------------------------

    @property
    def _variable_names(self) -> List[str]:
        return [variable.name for variable in self.variables]

    def __str__(self) -> str:
        """The JSON text of the model."""
        return self.to_json()

    def __repr__(self) -> str:
        return "<BmaModel: {} variables>".format(len(self))

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, BmaModel):
            return NotImplemented
        return self._native == other._native

    # Models are mutable (the native API edits them in place), so they are not hashable.
    __hash__ = None  # type: ignore[assignment]

    def __len__(self) -> int:
        return len(self._variable_names)

    def __contains__(self, name: object) -> bool:
        if isinstance(name, int) and not isinstance(name, bool):
            return self.network.find_variable(name) is not None
        return name in self._variable_names

    def __iter__(self) -> Iterator[str]:
        return iter(self._variable_names)