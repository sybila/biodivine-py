# SBML (`biodivine.sbml`)

`biodivine.sbml` reads, edits and validates Systems Biology Markup Language documents: the model
(compartments, species, reactions, rules, events, …), the MathML formulas of a model, and the SBML
packages (FBC, Layout, Qual, comp). The implementation is the Rust crate `biodivine-lib-sbml`; this
module is the Pythonic layer on top of it, so the behaviour — down to the error messages and the rule
ids — is the same in both languages.

A package's *types* and its *rules* are separate matters: a document's package content is readable as
objects for every package this module types, and how many of a package's validation rules are checked
is a property of the library, not of this layer. `comp`, for example, is typed in full and 28 of its
101 rules are checked; the `biodivine-lib-sbml` documentation of each package has the detail.

The layers are visible in the import path:

| layer | import path | what it is |
| --- | --- | --- |
| the Rust library | — | the implementation, with no Python code in it |
| the native extension | `biodivine_sys.sbml` | a thin, one-to-one mirror of the Rust API |
| this module | `biodivine.sbml` | argument coercion, Pythonic protocols, conveniences |

Everything documented here is the third layer, and none of its methods returns a native object. The
mirror is importable but not part of the documented surface.

## Quick start

```python
from biodivine import sbml

source = """<sbml xmlns="http://www.sbml.org/sbml/level3/version2/core" level="3" version="2">
  <model>
    <listOfCompartments><compartment id="c1" constant="true"/></listOfCompartments>
  </model>
</sbml>"""

document = sbml.reads(source)               # or sbml.read("model.sbml") for a file
print(document.level, document.version)     # 3 2

for issue in document.validate():
    print(issue.rule, issue.severity, issue.message)

model = document.model
assert model is not None

species = model.create_species()            # creates listOfSpecies if it does not exist
item = sbml.Species.new_empty(document)
item.id = "s1"
item.compartment = "c1"
item.has_only_substance_units = False
item.boundary_condition = False
item.constant = False
species.append(item)

assert document.is_valid
assert 'id="s1"' in document.to_string()
```

## The object model

Every SBML object type is a class of this module (`Model`, `Species`, `Compartment`, `Reaction`,
`Parameter`, `Event`, the rule variants, the FBC/Layout/Qual/comp types, …), and an object is a
*view* of one element of one document: reading an object reads the document, and editing an object
edits the document in place. Three shapes cover the whole model:

| shape | example | what it does |
| --- | --- | --- |
| attribute | `species.id`, `species.compartment` | a property: reading returns the value or `None`, assigning writes it, assigning `None` removes the attribute |
| child | `reaction.kinetic_law` | the child object, or `None`; `reaction.create_kinetic_law()` creates it |
| list | `model.species` | an {class}`~biodivine.sbml.SbmlList` of objects, or `None` when the `listOf…` element is absent; `model.create_species()` creates the list |

Every object also offers the escape hatches: `.element` is the raw XML element (an
{class}`biodivine.xml_dom.Element`), and `.sbml_root` is the document it belongs to.

## Validation

Validation is explicit: every check is one function with the rule id of the specification (or, for a
diagnostic of the library itself, a name of its own), a severity and a message. A document that
violates a rule is *not* an error — {meth}`~biodivine.sbml.Document.validate` returns the report, and
{meth}`~biodivine.sbml.Document.validate_strict` raises
{class}`~biodivine.sbml.SbmlValidationError` (whose `issues` attribute is the report) when the
document has an issue of severity `ERROR`.

```python
result = document.validate()
if result.is_valid:
    print("valid")
else:
    for issue in result.errors:
        print(issue.rule, issue.message)
```

Two distinctions matter when reading a report: a **specification rule** (`issue.is_spec_rule`) is a
rule of the SBML standard with the id the specification gives it, while a **library lint**
(`not-validated`, `unused-namespace`, `unmodelled-level`, `unmodelled-package`) is a diagnostic of
this library — the document is valid SBML without it.

Which documents resolve a model:

* the root element's own namespace has to be a published SBML namespace, otherwise no model resolves
  and rule `20101` reports it;
* the declared `level` and `version` select the tables of the validation layer (the namespace is the
  fallback when one of the attributes is missing);
* the pair has to be one this library models. Level 3 (Versions 1 and 2) and Level 2 (Versions 1 to
  5) resolve a model; a Level 1 document parses, resolves no model, and reports the
  `unmodelled-level` lint — so "no issues" is never reported for a document nothing checked.

## MathML

The formulas of a model are trees of typed nodes: {class}`~biodivine.sbml.MathNode` is one node
(`.kind`, `.children`, the construction helpers) and {class}`~biodivine.sbml.Math` is the `<math>`
element that holds one.

```python
reaction = sbml.Reaction.new_empty(document)
reaction.id = "r"
reaction.reversible = False
law = reaction.create_kinetic_law()
formula = law.create_math()
node = sbml.MathNode.apply(
    document,
    sbml.MathOperator.TIMES,
    [sbml.MathNode.ci(document, "k"), sbml.MathNode.integer(document, 2)],
)
formula.set_expression(node)
```

## Extending the library

The data an SBML extension needs is part of this module: the namespace constants (`NS_FBC`,
`NS_LAYOUT`, `NS_QUAL`, `NS_COMP`, …), the predicates (`is_package_namespace_of`), and
{meth}`~biodivine.sbml.Document.activate_package`. The rule table is exposed as data
({class}`~biodivine.sbml.RuleSet`, {class}`~biodivine.sbml.RuleDescriptor`), so a package can look up
its own rules and report its own issues through {class}`~biodivine.sbml.Issue`. *Injecting* a
validator into a document's walk is a Rust-side mechanism of the library (`ExtensionValidation`), so
an extension that adds checks is written in Rust; the Biodivine book has a chapter on it.

## Threads and interruption

A document is a cheap, thread-safe handle: passing it to another thread does not copy the tree.
Reading, writing and validating release the GIL while they work, and on the main thread they can be
interrupted by a Python signal handler (Ctrl+C): the handler's exception is raised once the operation
has stopped.

```{toctree}
:maxdepth: 1
:hidden:
api
```
