"""
CASTEP Lexer for Pygments
"""

import re
from collections.abc import Callable, Iterable
from typing import ClassVar

from pygments.lexer import (
    LexerContext,
    LexerMeta,
    RegexLexer,
    _PseudoMatch,
    _TokenType,
    bygroups,
    include,
    words,
)
from pygments.token import Comment, Keyword, Name, Number, Operator, String, Text
from pygments.token import Literal as Lit

from ._cell_kw import CELL
from ._param_kw import PARAM

__all__ = ["CellFileLexer", "ParamFileLexer"]

# fmt: off
CASTEP_UNITS = words(("bohr", "m", "cm", "nm", "ang", "me", "amu",
                      "kg", "g", "aut", "s", "ms", "mus", "ns", "ps", "fs", "e", "c",
                      "hartree", "mhartree", "ev", "mev", "ry", "mry", "kj/mol",
                      "kcal/mol", "j", "erg", "hz", "mhz", "ghz", "thz", "cm-1", "k",
                      "hartree/bohr", "ev/ang", "n", "auv", "ang/ps", "ang/fs", "bohr/ps",
                      "bohr/fs", "m/s", "hartree/bohr**3", "ev/ang**3", "pa", "mpa", "gpa",
                      "atm", "bar", "mbar", "1/bohr", "1/m", "1/nm", "1/ang", "a0", "ha",
                      "dyne", "ha/bohr**2", "ev/ang**2", "n/m", "dyne/cm", "bohr**3",
                      "m**3", "cm**3", "nm**3", "ang**3", "acu", "ampere", "acd",
                      "amperemetre2", "amfd", "tesla", "gauss", "agr", "radsectesla",
                      "mhztesla", "bohr**2", "fm**2", "barn", "adu", "debye", "e**2/me",
                      "e**2/amu", "debye**2/ang**2/amu", "km/mol", "hartree/bohr/e",
                      "ev/ang/e", "n/c", "tpa", "ppa", "j/mol/k", "c/mol/k", "r", "hbar/2",
                      "hbar", "mub", "magneton", "pm", "1/pm", "pm**3", "pm/v",
                      "bohre/hartree", "ang/v",)).get()
# fmt: on

BOOLEAN = r"(?:FALSE|TRUE|.FALSE.|.TRUE.|[FT])"
INTEGER = r"\b[0-9]+\b"
REAL = r"(?:[+-]?(?:\d*\.\d+|\d+\.\d*)(?:[Ee][+-]?\d{1,3})?)|(?:\d+[Ee][+-]?\d{1,3})"
NUMBER = rf"(?:{REAL}|{INTEGER})"
ASSGN = r"(\s*[ =:]\s*)"


def process_list(rx: str | re.Pattern, actions: Iterable[Callable | _TokenType | None]):
    """Handle a repeating element."""

    def cb(
        lexer: LexerMeta, match: _PseudoMatch, ctx: LexerContext | None = None
    ) -> None:
        fn = bygroups(*actions)
        for inner in re.finditer(rx, match.group(0)):
            yield from fn(lexer, inner, ctx)

    return cb


def get_root_block(kwdict: dict[str, words]):
    """Construct standard form for cell/param KW with matching argument"""

    return [
        (
            rf"{kwdict['physical']}{ASSGN}({NUMBER})(\s*){CASTEP_UNITS}?",
            bygroups(
                Name.Variable, Operator, Number.Float, Text.Whitespace, Keyword.Constant
            ),
        ),
        (
            rf"{kwdict['real']}{ASSGN}({NUMBER})",
            bygroups(Name.Variable, Operator, Number.Float),
        ),
        (
            rf"{kwdict['real vector']}{ASSGN}({NUMBER}(?:\s+{NUMBER})+)",
            bygroups(
                Name.Variable,
                Operator,
                process_list(rf"({NUMBER})(\s*)", (Number.Float, Text.Whitespace)),
            ),
        ),
        (
            rf"{kwdict['integer vector']}{ASSGN}({INTEGER}(?:\s+{INTEGER})+)",
            bygroups(
                Name.Variable,
                Operator,
                process_list(rf"({INTEGER})(\s*)", (Number.Integer, Text.Whitespace)),
            ),
        ),
        (
            rf"{kwdict['boolean']}{ASSGN}({BOOLEAN})",
            bygroups(Name.Variable, Operator, Keyword.Pseudo),
        ),
        (
            rf"{kwdict['integer']}{ASSGN}({INTEGER})",
            bygroups(Name.Variable, Operator, Number.Integer),
        ),
        (kwdict["defined"], Name.Variable),
        (
            rf"{kwdict['string']}{ASSGN}([^#!\n]*)",
            bygroups(Name.Variable, Operator, String),
        ),
        (
            rf"(?m)(%block)(\s+){kwdict['block']}(?:(\n){CASTEP_UNITS}(?!\w))?",
            bygroups(
                Name.Builtin,
                Text.Whitespace,
                Name.Variable,
                Text.Whitespace,
                Keyword.Constant,
            ),
            "block",
        ),
    ]


def get_block_block(kwdict: dict):
    """Construct standard form for cell/param blocks"""
    return [
        include("comment"),
        (
            rf"(%endblock)(\s+){kwdict['block']}",
            bygroups(Name.Builtin, Text.Whitespace, Name.Variable),
            "#pop",
        ),
        (REAL, Number.Float),
        (INTEGER, Number.Integer),
        (BOOLEAN, Keyword.Constant),
        (r"\w+", String),
        (r"\s+", Text.Whitespace),
    ]


class ParamFileLexer(RegexLexer):
    """Simple lexer for CASTEP param files"""

    name = "CASTEP Param"
    aliases = ("castep_param",)
    filenames = ("*.param",)
    flags = re.IGNORECASE

    tokens: ClassVar[dict] = {
        "comment": [(r"[!#].*", Comment)],
        "devel_code_val": [
            (
                r"(\w+)(=)([TF]|[0-9.-]+|\w+|\s*\"[\w\s]+\")",
                bygroups(Name.Variable, Operator, Lit),
            ),
        ],
        "devel_code_key": [
            include("comment"),
            include("devel_code_val"),
            (r"(:)(end)(\w+)", bygroups(Operator, Operator, Name.Variable), "#pop"),
            (r"\s+", Text.Whitespace),
        ],
        "devel_code": [
            include("comment"),
            include("devel_code_val"),
            (
                r"(%endblock)(\s+)(DEVEL_CODE)",
                bygroups(Name.Builtin, Text.Whitespace, Name.Variable),
                "#pop",
            ),
            (r"(\w+)(:)", bygroups(Name.Variable, Operator), "devel_code_key"),
            (r"\s+", Text.Whitespace),
        ],
        "block": get_block_block(PARAM),
        "root": [
            include("comment"),
            (
                r"(%block)(\s+)(devel_code)",
                bygroups(Name.Builtin, Text.Whitespace, Name.Variable),
                "devel_code",
            ),
            *get_root_block(PARAM),
        ],
    }


class CellFileLexer(RegexLexer):
    """Simple lexer for CASTEP cell files"""

    name = "CASTEP Cell"
    aliases = ("castep_cell",)
    filenames = ("*.cell",)
    flags = re.IGNORECASE

    tokens: ClassVar[dict] = {
        "comment": [(r"[!#].*", Comment)],
        "devel_code_val": [
            (
                r"(\w+)(=)([TF]|[0-9.-]+|\w+|\s*\"[\w\s]+\")",
                bygroups(Name.Variable, Operator, Lit),
            ),
        ],
        "devel_code_key": [
            include("comment"),
            include("devel_code_val"),
            (r"(:)(end)(\w+)", bygroups(Operator, Operator, Name.Variable), "#pop"),
            (r"\s+", Text.Whitespace),
        ],
        "devel_code": [
            include("comment"),
            include("devel_code_val"),
            (
                r"(%endblock)(\s+)(DEVEL_CODE)",
                bygroups(Name.Builtin, Text.Whitespace, Name.Variable),
                "#pop",
            ),
            (r"(\w+)(:)", bygroups(Name.Variable, Operator), "devel_code_key"),
            (r"\s+", Text.Whitespace),
        ],
        "block": get_block_block(CELL),
        "root": [
            include("comment"),
            (
                r"(%block)(\s+)(devel_code)",
                bygroups(Name.Builtin, Text.Whitespace, Name.Variable),
                "devel_code",
            ),
            *get_root_block(CELL),
        ],
    }
