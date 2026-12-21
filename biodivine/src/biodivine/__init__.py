"""Python interface of the Biodivine libraries.

Each Biodivine library is a submodule of this package:

* :mod:`biodivine.xml_dom` - an XML DOM with safe namespace handling and thread-safe documents
  (the Rust crate ``biodivine-lib-xml-dom``);
* :mod:`biodivine.sbml` - reading, editing and validating Systems Biology Markup Language documents,
  including their MathML formulas and the SBML packages (the Rust crate ``biodivine-lib-sbml``);
* :mod:`biodivine.io_logical` - reading, writing and converting Boolean and multi-valued models in
  every format the workspace supports: ``.aeon``, ``.bnet``, BooleanNet, TabularQual, GINsim,
  MaBoSS, SBML-qual and BMA, with one common model every format converts through (the Rust crate
  ``biodivine-lib-io-logical``);
* :mod:`biodivine.io_bma` - the BMA model format: its JSON and XML documents, their networks and
  the evaluation of their update functions (the Rust crate ``biodivine-lib-io-bma``).

The submodules are idiomatic Python wrappers around the native ``biodivine_sys`` extension, which
contains the Rust implementation of every library. All libraries share that one extension, so the
objects of one library can be passed to another one directly.

Example::

    import biodivine.xml_dom as xml

    document = xml.Document.parse("<root><child/></root>")
    print(document.root.children())   # [Element('child', id=1)]
"""

from biodivine_sys import __version__ as __version__

from . import io_bma as io_bma
from . import io_logical as io_logical
from . import sbml as sbml
from . import xml_dom as xml_dom

__all__ = ["__version__", "io_bma", "io_logical", "sbml", "xml_dom"]