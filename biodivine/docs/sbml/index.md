# SBML (`biodivine.sbml`)

`biodivine.sbml` reads, edits and validates Systems Biology Markup Language documents: the model
(compartments, species, reactions, rules, events, …), the MathML formulas it is built from, and the
SBML Level 3 packages. The implementation is the Rust crate `biodivine-lib-sbml`; this module is the
Pythonic layer on top of it, so the behaviour, down to the error messages and the rule ids, is the
same in both languages.

The Rust library implements the SBML operations, and the native extension `biodivine_sys.sbml`
exposes them to `biodivine.sbml`. The public Python module adds argument coercion and Python
protocols for inspecting, editing, and validating documents.

The library types the SBML Level 3 Version 2 core specification and ten Level 3 packages, checks the
conformance rules it implements under the rule ids of the specification, reads and repairs invalid
documents, and leaves the rest reachable as raw XML. The crate's `documentation::package_coverage` and
`documentation::rule_coverage` pages say which packages are typed and which rules are checked.

## A first program

The rest of this page is one program, in the order the crate's main page recommends.

```python
from biodivine import sbml

source = """<sbml xmlns="http://www.sbml.org/sbml/level3/version2/core" level="3" version="2">
  <model id="m"><listOfCompartments><compartment id="c" constant="true" size="1"/></listOfCompartments>
  <listOfSpecies><species id="s" compartment="c" initialConcentration="1" hasOnlySubstanceUnits="false"
    boundaryCondition="false" constant="false"/></listOfSpecies>
  <listOfParameters><parameter id="k1" constant="true" value="0.5"/></listOfParameters></model></sbml>"""

document = sbml.reads(source)              # sbml.read("model.sbml") reads a file
document.level, document.version           # (3, 2)

model = document.model
model.species[0].initial_concentration     # 1.0
document.validate().is_valid               # True
```

## The object model

Every SBML object type is a class of this module (`Model`, `Species`, `Compartment`, `Reaction`,
`Parameter`, `Event`, the rule variants, and the types of the ten packages), and an object is a
*view* of one element of one document: reading an object reads the document, and editing an object
edits the document in place. Three shapes cover the whole model, and the names follow the
specification's elements and attributes in snake case:

| shape | example | what it does |
| --- | --- | --- |
| attribute | `species.compartment` | a property: reading returns the value or `None`, assigning writes it, assigning `None` removes the attribute |
| child | `reaction.kinetic_law` | the child object, or `None`; `reaction.create_kinetic_law()` creates it |
| list | `model.species` | an {class}`~biodivine.sbml.SbmlList` of objects, or `None` when the `listOf…` element is absent; `model.create_species()` creates the list |

```python
species = model.species[0]
species.id, species.compartment            # ('s', 'c')
species.initial_concentration = 2.0        # writes the attribute; None would remove it
species.element.get("initialConcentration")    # '2'

reaction = sbml.Reaction.new_empty(document)    # detached until it is appended
reaction.id = "r"
model.create_reactions().append(reaction)   # creates <listOfReactions> if it is absent
```

Attribute access also works while you build or repair an incomplete element. For example,
`UnitDefinition.id` returns `None` if it is missing, even though SBML requires the identifier.
Use document validation to check whether the resulting model conforms to the specification.
When you clear a package attribute, the library uses the package namespace already in the document.

`new_empty()` of an object class creates an element that belongs to a document and has no place in it
yet; appending it to a list, or setting it as a child, puts it there. An object reaches its document
through `.sbml_root`, which is a {class}`~biodivine.sbml.Document`; the document's `.root` and an
object's `.element` are the raw XML: {class}`biodivine.xml_dom.Element` objects, which is how anything
this module does not type is reached. Every class of the model, with all of its accessors, is in the
{doc}`api` reference, grouped by the module that defines it.

## Formulas

A formula is a tree of typed MathML nodes. {class}`~biodivine.sbml.Math` is the `<math>` element that
holds one (here `kinetic_law.math`), and {class}`~biodivine.sbml.MathNode` is one node: `.kind` says
what it is, `.children` are its nodes, and the construction helpers build one. The operators,
constants, symbols and arities of the SBML subset are closed sets (`sbml.MathOperator`,
`sbml.MathConstant`, `sbml.MathSymbol`, `sbml.MathArity`), so a name outside the subset is an
`AttributeError` rather than a formula the library cannot read.

```python
law = reaction.create_kinetic_law()
formula = law.create_math()
k1, s = sbml.MathNode.ci(document, "k1"), sbml.MathNode.ci(document, "s")
formula.set_expression(sbml.MathNode.apply(document, sbml.MathOperator.TIMES, [k1, s]))

formula.expression.kind                    # MathNodeKind(apply)
```

Use infix text when you want to enter or display a formula. This example replaces the formula
above with an equivalent expression and checks whether it can be edited in text form.

```python
formula.set_expression(sbml.parse_infix(document, "k1 * s"))
printed = sbml.print_infix(formula.expression)
assert printed.is_losslessly_editable
assert printed.text == "k1 * s"
```

## Renaming identifiers

Scan references before renaming a declaration. This example finds uses of `s` and renames the
species along with those references, including the MathML formula.

```python
sites = sbml.references_to(model, "s")
assert any(site.kind is sbml.ReferenceSiteKind.MATH_IDENTIFIER for site in sites)
changes = sbml.rename_sid(model, "s", "substrate")
assert all(site.rewritten for site in changes)
assert sbml.print_infix(formula.expression).text == "k1 * substrate"
sbml.rename_sid(model, "substrate", "s")
```

Use `references_to_metaid()` and `rename_metaid()` for document-wide metadata identifiers.
`REFERENCE_TABLE` and `find_entry()` describe which objects each reference attribute can name.

## Validation

Every check is one function with the rule id of the specification (or, for a diagnostic of the
library itself, a name of its own), a severity and a message. Validation is explicit:
{meth}`~biodivine.sbml.Document.validate` returns the report as a
{class}`~biodivine.sbml.ValidationResult`, iterable and grouped by severity, while
{meth}`~biodivine.sbml.Document.validate_strict` raises
{class}`~biodivine.sbml.SbmlValidationError` (whose `issues` attribute is the report) when the
document has an issue of severity `ERROR`. A document that breaks a rule is not an error.

```python
document.validate().is_valid               # True: the document above breaks no rule

broken = sbml.reads("""<sbml xmlns="http://www.sbml.org/sbml/level3/version2/core" level="3" version="2">
  <model><listOfCompartments><compartment id="c" constant="true"/></listOfCompartments>
  <listOfSpecies><species id="s" compartment="c" hasOnlySubstanceUnits="false" boundaryCondition="false"
    constant="false"/><species id="s" compartment="c" hasOnlySubstanceUnits="false"
    boundaryCondition="false" constant="false"/></listOfSpecies></model></sbml>""")
report = broken.validate()
report.is_valid                            # False
[(issue.rule, issue.severity.name) for issue in report.issues]   # [('10301', 'ERROR')]
report.errors[0].message                   # "The id ('s') of <species> is already present in the <model>."
```

An empty report means the library found nothing among the checks it runs, which is not the same as
"the document is valid in every respect": the section below on what is not checked says what a clean
report can hide.

### The two kinds of report

* A **specification rule** (`issue.is_spec_rule`) has the id the standard gives that rule (`10301`,
  `qual-20804`, …); its severity is `ERROR` for a rule the standard requires and `WARNING` for one it
  recommends.
* A **library lint** is a diagnostic from the library. It can flag a coverage limit, an unused
  declaration, or an element the typed validator cannot interpret.

| lint | severity | what it means |
| --- | --- | --- |
| `SANITY_CHECK` | `ERROR` | the library cannot interpret an element at all, so the typed view of that element is unusable until the attribute or child the message names is fixed; a nonzero count is a regression signal rather than a property of the document |
| `not-validated` | `INFO` | the subtree below an element was not walked, because the typed view of that element is unusable |
| `unused-namespace` | `INFO` | the document declares a package namespace that nothing in it uses |
| `unmodelled-level` | `INFO` | the document declares a published level and version that this library does not model |
| `unmodelled-package` | `INFO` | the document declares a package that this library does not type |
| `partially-checked-level` | `INFO` | this Level 2 document is checked against a subset of its rules |

A Level 1 document parses,
resolves no model, and reports `unmodelled-level`, and a document that declares `spatial` reports
`unmodelled-package`. The crate's `documentation::validation` page is the next read for what a report
means and what it does not check.

```python
spatial = """<sbml xmlns="http://www.sbml.org/sbml/level3/version2/core" level="3" version="2"
  xmlns:spatial="http://www.sbml.org/sbml/level3/version1/spatial/version1" spatial:required="false">
  <model id="m"/></sbml>"""
[(issue.rule, issue.severity.name) for issue in sbml.reads(spatial).validate()]   # [('unmodelled-package', 'INFO')]

level1 = sbml.reads('<sbml xmlns="http://www.sbml.org/sbml/level1" level="1" version="2"><model/></sbml>')
[(issue.rule, issue.severity.name) for issue in level1.validate()]   # [('unmodelled-level', 'INFO')]
level1.model                               # None: a Level 1 document resolves no model
```

### What is not checked

* The standard's `consistency` and `modeling` rules, because only rules of kind `validation` are
  checked, and of those only the ones the crate's `documentation::rule_coverage` page lists as
  implemented. The content of `render` and `spatial` stays readable and editable and is not validated;
  a document of a level this library does not model resolves no object model; the subtree below an
  element whose typed view is unusable earns one `not-validated` note; and the XML layer satisfies two
  rules for it, which are never reported: 10101 (UTF-8) and 10104 (it parses).

## Packages

A package's *types* and its *rules* are separate matters. The types are what the object model covers:
for each of the ten packages the library types, every element, attribute and list the crate types is
a class and an accessor of this module. The rules are a property of the library, and how many of them
are checked is stated per package on the crate's `documentation::package_coverage` page. The ten
packages are `arrays`, `comp`, `distrib`, `dyn`, `fbc`, `groups`, `layout`, `multi`, `qual` and `req`;
a document that declares `render` or `spatial` is reported once with the `unmodelled-package`
lint.

```python
document.activate_package(*sbml.NS_FBC)    # declares the fbc namespace on <sbml>
gene_products = model.create_gene_products()
gene = sbml.GeneProduct.new_empty(document)
gene.id = "g1"
gene_products.append(gene)
[product.id for product in model.gene_products]    # ['g1']
```

For an FBC objective, call `set_active_objective()` with the objective's ID. Calling
`clear_active_objective()` clears the selection and keeps the objective in the model.

```python
objective = sbml.Objective.new(document, "growth", "maximize")
model.create_objectives().append(objective)
model.set_active_objective("growth")
assert model.active_objective == "growth"

model.clear_active_objective()
assert model.active_objective is None
assert model.objectives[0].id == "growth"
```

Printing an issue displays its severity, rule, location, and message. The `location` property gives
the path separately. Validation raises `SbmlNestingDepthError` for documents deeper than
`MAX_DOCUMENT_DEPTH`.

## Extending the library

The data an extension needs is part of this module: the namespace constants as `(prefix, url)` pairs
(`NS_FBC`, `NS_LAYOUT`, …) and as URLs (`URL_PACKAGE_FBC`, …), the URL sets of every package
(`FBC_NAMESPACE_URLS`, …), and the predicates that read them.

```python
sbml.NS_FBC                                # ('fbc', 'http://www.sbml.org/sbml/level3/version1/fbc/version2')
sbml.package_of_namespace_url(sbml.URL_PACKAGE_FBC)      # 'fbc'
sbml.is_package_namespace_of(sbml.URL_PACKAGE_FBC, "fbc")   # True
rule = sbml.RuleSet.CORE.get("10301")
rule.id, rule.severity.name, rule.package      # ('10301', 'ERROR', 'core')
sbml.RuleSet.CORE.is_spec_rule("not-validated")    # False
```

The rule table is data ({class}`~biodivine.sbml.RuleSet`, {class}`~biodivine.sbml.RuleDescriptor`), so
a program can ask what a rule id means and how serious a violation of it is. *Injecting* a validator
into a document's walk, and running a rule set other than the core one, are Rust-side mechanisms of
the library (`ExtensionValidation`): an extension that adds checks is written in Rust, against the
crate's `extension` module.

A document is a cheap, thread-safe handle, and reading, writing and validating release the interpreter
lock, so a Ctrl+C raises its `KeyboardInterrupt` once the operation has stopped; an operation that a
cancellation trigger stopped reports {class}`~biodivine.sbml.SbmlCancelledError`.

## Where to look next

* {doc}`api` is the reference for every class, method and module of `biodivine.sbml`.
* The crate's `documentation::validation` page for what a report means and what a clean one can still
  hide, and the Biodivine book, which teaches the standard and the library together. The package
  summaries here are adapted from *The Systems Biology Markup Language (SBML): Language Specification
  for Level 3 Version 2 Core*, Release 2 of 29 March 2019, by the SBML Editors.

```{toctree}
:maxdepth: 1
:hidden:
api
```
