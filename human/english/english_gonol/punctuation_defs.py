# ratios: loc_comments=51:5 imports_exports=1:2 calls_definitions=6:2
"""Source-backed English usage definitions for the punctuation parser."""

import re


_NEWLINE = r'(?:\r\n|\r(?!\n)|(?<!\r)\n)'
PARAGRAPH_BREAK = re.compile(_NEWLINE + r'[^\S\r\n]*' + _NEWLINE + r'|[\u2029\f]')

STYLE = "https://www.stylemanual.gov.au/grammar-punctuation-and-conventions/punctuation"
CAMBRIDGE = "https://dictionary.cambridge.org/grammar/british-grammar/"
CALL = "https://dictionary.cambridge.org/us/dictionary/english/call"

# The definition describes the operation licensed by the construction. References
# describe English usage; the recognition and abstention conditions are local.
RULES = {
    "quote.span": ("Enclose quoted material. Its wording, medium, speaker and audience are separate questions.", STYLE + "/quotation-marks"),
    "parentheses.aside": ("Set off supplementary material and resume the containing construction at the closing mark.", STYLE + "/brackets-and-parentheses"),
    "brackets.insertion": ("Delimit an insertion. Its editorial origin requires context.", STYLE + "/brackets-and-parentheses"),
    "dash.aside": ("Two dashes can set off an intervening unit within the surrounding expression.", STYLE + "/dashes"),
    "dash.interruption": ("A dash at a cut-off can mark a break in the current utterance.", STYLE + "/dashes"),
    "dash.unresolved": ("A dash can mark a shift, addition, interruption or parenthesis. Retain its position pending evidence.", STYLE + "/dashes"),
    "delimiter.unresolved": ("An apparent delimiter has no secure partner in the supported construction.", STYLE),
    "colon.introduction": ("Link preceding material to what follows, such as an expansion, quotation or enumeration.", STYLE + "/colons"),
    "colon.numeric": ("Separate numeric fields. Their particular meaning depends on the notation.", STYLE + "/colons"),
    "colon.unresolved": ("Retain a colon whose surrounding construction is unresolved.", STYLE + "/colons"),
    "semicolon.link": ("Separate related clauses or complex items while preserving their connection at this level.", STYLE + "/semicolons"),
    "semicolon.unresolved": ("Retain a semicolon whose scope or adjoining units cannot be identified.", STYLE + "/semicolons"),
    "terminal.period": ("Mark a local full stop. The speaker's communicative intent requires further evidence.", STYLE + "/full-stops"),
    "terminal.question": ("Mark interrogative punctuation in its enclosing unit.", STYLE + "/question-marks"),
    "terminal.exclamation": ("Mark exclamatory emphasis in its enclosing unit.", STYLE + "/exclamation-marks"),
    "terminal.ellipsis": ("Mark an omission or trailing-off; the missing material and its extent may be unknown.", STYLE + "/ellipses"),
    "comma.vocative": ("Detach a phrase addressing a listener from the proposition or request it accompanies.", STYLE + "/commas"),
    "comma.parenthetical": ("Enclose a supplementary phrase and allow the outer construction to resume beyond it.", STYLE + "/commas"),
    "comma.series": ("Separate members of an enumeration at the same level.", STYLE + "/commas"),
    "comma.reporting": ("Separate reported words from a reporting expression in direct quotation.", STYLE + "/quotation-marks"),
    "comma.unresolved": ("A comma marks a division whose grammatical role still has competing readings.", STYLE + "/commas"),
    "argument.object": ("Attach the identified expression as the object of its verb in a recognized verb pattern.", CAMBRIDGE + "objects"),
    "argument.name": ("In the naming sense of call, supply the name applied to someone.", CALL),
    "ellipsis.question": ("Link an elliptical question to a possible overt antecedent for the omitted material.", CAMBRIDGE + "ellipsis"),
    "apostrophe.contraction": ("Mark omitted letters in a recognized contraction.", STYLE + "/apostrophes"),
    "apostrophe.unresolved": ("An apostrophe belongs to a written form; possession, contraction or spelling may require context.", STYLE + "/apostrophes"),
    "hyphen.join": ("Connect written word parts at this occurrence.", STYLE + "/hyphens"),
    "period.decimal": ("Separate adjacent digits at a decimal-point candidate under the structural profile.", STYLE + "/full-stops"),
    "period.abbreviation": ("Mark a recognized abbreviated form, with sentence closure still open.", STYLE + "/full-stops"),
    "period.unresolved": ("Retain a dot or dot run with unresolved local function.", STYLE + "/full-stops"),
    "slash.unresolved": ("A slash can express alternatives or participate in a specialized notation.", STYLE + "/forward-slashes"),
    "punctuation.unresolved": ("Preserve a punctuation occurrence whose English operation the profile cannot select.", STYLE),
}


def definitions(rule_ids):
    """Return independently mutable, stable, JSON-ready catalogue entries."""
    return {key: {"definition": RULES[key][0], "source": RULES[key][1]}
            for key in sorted(set(rule_ids))}


def event(rule, start, end, *, scope=None, **facts):
    """Bind a named definition to observed half-open Unicode scalar offsets."""
    if rule not in RULES:
        raise ValueError(f"undefined English punctuation rule: {rule}")
    result = {"rule": rule, "start": start, "end": end}
    if scope is not None:
        result["scope"] = list(scope)
    result.update(facts)
    return result
# ratios: loc_comments=51:5 imports_exports=1:2 calls_definitions=6:2
