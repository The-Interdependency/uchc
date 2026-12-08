# SPDX-License-Identifier: FSL-1.1-ALv2
"""Operator definitions for exact rational arithmetic and two-valued logic.

Look up PROFILES[profile][(spelling, fixity)]. The expression evaluator uses
the declared precedence, associativity and order. apply_operator takes already
evaluated operands and enforces arity, value types, domains and size limits.
"""
from dataclasses import dataclass, replace
from fractions import Fraction
import operator


MAX_BITS = 4096  # Applies independently to the reduced numerator and denominator.


@dataclass(frozen=True)
class Operator:
    profile: str
    name: str
    aliases: tuple[str, ...]
    fixity: str
    arity: int
    precedence: int
    associativity: str
    inputs: tuple[str, ...]
    output: str
    definition: str
    order: str
    domain_errors: tuple[str, ...]
    resource_limit: str | None
    unsupported_operands: tuple[str, ...]


def _operation(profile, name, aliases, precedence, definition, *, fixity="infix",
               associativity="left", output=None, order="eager", errors=(), unsupported=()):
    arity = 1 if fixity == "prefix" else 2
    bound = (f"Each reduced numerator and denominator must fit {MAX_BITS} bits, "
             "including those of intermediate results.") if profile == "rational" else None
    return Operator(profile, name, tuple(aliases.split()), fixity, arity, precedence,
                    associativity, (profile,) * arity, output or profile, definition,
                    order, errors, bound, unsupported)


def _rational(name, aliases, precedence, definition, **options):
    return _operation("rational", name, aliases, precedence, definition, **options)


def _boolean(name, aliases, precedence, definition, **options):
    return _operation("boolean", name, aliases, precedence, definition, **options)


def _comparison(name, aliases, definition):
    return _rational(name, aliases, 30, definition, associativity="none", output="boolean")


_ZERO_DIVISOR = ("The divisor must be nonzero.",)

_OPERATORS = (
    _rational("positive", "+", 60, "Return the operand.", fixity="prefix", associativity="right"),
    _rational("negative", "- −", 60, "Return the additive inverse.", fixity="prefix", associativity="right"),
    _rational("add", "+", 40, "Return the sum of the ordered operands."),
    _rational("subtract", "- −", 40, "Subtract the right operand from the left."),
    _rational("multiply", "* ×", 50, "Return the product of the operands."),
    _rational("divide", "/ ÷", 50, "Return the exact rational quotient.", errors=_ZERO_DIVISOR),
    _rational("floor_divide", "//", 50, "Return floor(left / right) as a rational integer.",
              errors=_ZERO_DIVISOR),
    _rational("modulo", "%", 50, "Return left minus right times floor(left / right).",
              errors=_ZERO_DIVISOR),
    _rational("power", "^ **", 70, "Raise the base to an integer power. The empty product is one.",
              associativity="right",
              errors=("Zero cannot have a negative exponent.",),
              unsupported=("Fractional exponents have no rule in this profile.",)),
    _comparison("equal", "= ==", "True when the rational operands denote the same number."),
    _comparison("unequal", "!= ≠", "True when the rational operands denote different numbers."),
    _comparison("less", "<", "True when the left operand is smaller than the right."),
    _comparison("less_equal", "<= ≤", "True when the left operand is at most the right."),
    _comparison("greater", ">", "True when the left operand is larger than the right."),
    _comparison("greater_equal", ">= ≥", "True when the left operand is at least the right."),
    _boolean("not", "not ¬", 25, "Invert the truth value.", fixity="prefix", associativity="right"),
    _boolean("and", "and ∧", 20, "True exactly when both operands are true.",
             order="short-circuit-and"),
    _boolean("xor", "xor ⊕ ^", 18, "True exactly when one operand is true."),
    _boolean("or", "or ∨", 16, "True when at least one operand is true.",
             order="short-circuit-or"),
    _boolean("implies", "implies -> → ⇒", 12, "False exactly when the antecedent is true and the consequent is false.",
             associativity="right", order="short-circuit-implies"),
    _boolean("iff", "iff <-> ↔ ⇔", 10, "True exactly when the propositions have the same truth value.",
             associativity="none"),
    _boolean("equal", "= ==", 30, "True when the truth values are equal.", associativity="none"),
    _boolean("unequal", "!= ≠", 30, "True when the truth values differ.", associativity="none"),
)

PROFILES = {
    profile: {(alias, spec.fixity): spec for spec in _OPERATORS
              if spec.profile == profile for alias in spec.aliases}
    for profile in ("rational", "boolean")
}

# Rational comparisons produce propositions. Connectives can compose them in
# the same expression. Rational ^ remains exponentiation, and = and != keep
# their numerical inputs. Biconditional compares propositions in both profiles.
for _spec in _OPERATORS:
    if _spec.profile == "boolean" and _spec.name not in ("equal", "unequal"):
        _aliases = tuple(alias for alias in _spec.aliases if alias != "^")
        _connective = replace(_spec, profile="rational", aliases=_aliases)
        for _alias in _aliases:
            PROFILES["rational"][_alias, _spec.fixity] = _connective


def _bounded_rational(value):
    if type(value) not in (int, Fraction):
        raise TypeError("expected an exact rational operand")
    if max(value.numerator.bit_length(), value.denominator.bit_length()) > MAX_BITS:
        raise OverflowError(f"rational numerator or denominator exceeds {MAX_BITS} bits")
    return value if type(value) is Fraction else Fraction(value)


class OutsideDomain(ValueError):
    """This version has no evaluation rule for these operands."""


def _power(base, exponent):
    if exponent.denominator != 1:
        raise OutsideDomain("this profile defines powers only for an integer exponent")
    n = exponent.numerator
    if n == 0:
        return Fraction(1)
    if base == 0:
        if n < 0:
            raise ValueError("zero cannot have a negative exponent")
        return Fraction(0)
    if base == 1 or base == -1:
        return base if n % 2 else Fraction(1)
    # A reduced fraction stays reduced under integer powers. For any component
    # of b bits its k-th power has at least (b-1)*k+1 bits. This rejects huge
    # exponents before allocation and bounds the exact borderline computation.
    bits = max(base.numerator.bit_length(), base.denominator.bit_length())
    if (bits - 1) * abs(n) + 1 > MAX_BITS:
        raise OverflowError(f"power exceeds the {MAX_BITS}-bit rational limit")
    return base ** n


_ACTIONS = {
    "positive": operator.pos, "negative": operator.neg,
    "add": operator.add, "subtract": operator.sub, "multiply": operator.mul,
    "divide": operator.truediv, "floor_divide": operator.floordiv, "modulo": operator.mod,
    "power": _power, "equal": operator.eq, "unequal": operator.ne,
    "less": operator.lt, "less_equal": operator.le, "greater": operator.gt, "greater_equal": operator.ge,
    "not": operator.not_, "and": operator.and_, "or": operator.or_, "xor": operator.xor,
    "implies": lambda antecedent, consequent: not antecedent or consequent, "iff": operator.eq,
}


def apply_operator(spec, values):
    """Compute one registered operation on evaluated operands from left to right."""
    if len(values) != spec.arity:
        raise ValueError(f"{spec.name} requires {spec.arity} operands")
    if spec.inputs[0] == "rational":
        values = tuple(_bounded_rational(value) for value in values)
    elif any(type(value) is not bool for value in values):
        raise TypeError("expected a Boolean operand")
    if spec.name in ("divide", "floor_divide", "modulo") and values[1] == 0:
        raise ValueError("the divisor must be nonzero")
    result = _ACTIONS[spec.name](*values)
    return _bounded_rational(result) if spec.output == "rational" else result
