# ratios: loc_comments=309:4 imports_exports=4:32 calls_definitions=171:32
"""Behavioral witnesses for English punctuation readings and their replay."""
from copy import deepcopy
import json

import pytest

from english_gonol.punctuation import parse_punctuation, replay_punctuation


def events(source, rule):
    return [e for e in parse_punctuation(source)["events"] if e["rule"] == rule]


def span_text(source, span):
    start, end = span
    assert 0 <= start <= end <= len(source)
    return source[start:end]


@pytest.mark.parametrize("invitation", ["let's", "Let’s"])
def test_one_comma_changes_grandmas_role(invitation):
    for comma, role in [("", "argument.object"), (",", "comma.vocative")]:
        source = f"{invitation} eat{comma} Grandma!"
        event, = events(source, role)
        assert span_text(source, event["target"]) == "Grandma"
        if comma:
            assert event["role"] == "addressee"
            assert not events(source, "argument.object")
        else:
            assert event["addressee"] is None
            assert not events(source, "comma.vocative")


@pytest.mark.parametrize("name", ["Jo", "Mira"])
def test_name_as_complement_or_listener(name):
    naming = f"Call me {name}."
    event, = events(naming, "argument.name")
    assert span_text(naming, event["target"]) == name
    assert event["addressee"] is None
    for addressed in [f"Call me, {name}.", f"{name}, call me."]:
        event, = events(addressed, "comma.vocative")
        assert span_text(addressed, event["target"]) == name
        assert not events(addressed, "argument.name")


def test_aside_stays_available_to_following_question():
    source = "that, I should think, becomes obvious; don't you?"
    aside, = events(source, "comma.parenthetical")
    assert span_text(source, aside["scope"]).strip() == "I should think"
    assert [span_text(source, s).strip() for s in aside["host_segments"]] == [
        "that", "becomes obvious"
    ]
    link, = events(source, "ellipsis.question")
    assert span_text(source, link["antecedent"]) == "think"
    assert events(source, "semicolon.link")
    question, = events(source, "terminal.question")
    assert span_text(source, question["scope"]).strip() == "don't you?"
    unsupported = events("The parcel arrived; don't you?", "ellipsis.question")
    assert all(e.get("antecedent") is None for e in unsupported)


def test_list_members_are_not_listeners():
    source = "I packed pens, maps, and keys."
    series, = events(source, "comma.series")
    assert [span_text(source, span) for span in series["items"]] == ["pens", "maps", "keys"]
    assert not events(source, "comma.vocative")
    assert not events("I sent the invitations to Jo, Mira, and Luz.", "comma.vocative")


def test_two_commas_can_surround_a_listener_or_an_appositive():
    request = "Let me, Jo, eat!"
    listener, = events(request, "comma.vocative")
    assert span_text(request, listener["target"]) == "Jo"
    appositive = "The doctor, Jo, arrived."
    assert not events(appositive, "comma.vocative")
    assert [e["start"] for e in events(appositive, "comma.unresolved")] == [10, 14]


def test_reporting_comma_and_active_subject():
    active = 'Erin quietly called,"jo."'
    quote, = events(active, "quote.span")
    assert span_text(active, quote["speaker"]) == "Erin" and quote["addressee"] is None
    assert span_text(active, quote["scope"]) == "jo."
    comma, = events(active, "comma.reporting")
    assert span_text(active, comma["reporting"]) == "called"
    passive, = events('Erin was called "Jo."', "quote.span")
    assert passive["speaker"] is None


def test_name_does_not_cross_paragraph_or_stop_at_title():
    divided = "Come, Grandma\u2029Jo!"
    listener, = events(divided, "comma.vocative")
    assert span_text(divided, listener["target"]) == "Grandma"
    named = "Call me Dr. Jones."
    title, = events(named, "argument.name")
    assert span_text(named, title["target"]) == "Dr. Jones"


def test_reporting_and_addressing_commas_in_one_quotation():
    text = "Say “Come, Grandma,” Erin said."
    listener, = events(text, "comma.vocative")
    reporting, = events(text, "comma.reporting")
    assert span_text(text, listener["target"]) == "Grandma"
    assert [listener["start"], reporting["start"]] == [text.index(","), text.rindex(",")]


def test_sentence_after_finished_quotation_has_its_own_scope():
    source = "Jo said, “Yes.” She left."
    inner, outer = events(source, "terminal.period")
    assert span_text(source, inner["scope"]) == "Yes."
    assert span_text(source, outer["scope"]) == span_text(source, outer["sentence"]) == "She left."

    source = "Jo said, “Yes.” She left; he stayed."
    link, = events(source, "semicolon.link")
    assert span_text(source, link["left"]) == "She left"
    assert span_text(source, link["right"]) == "he stayed"
    outer = events(source, "terminal.period")[-1]
    assert span_text(source, outer["sentence"]) == "She left; he stayed."
    assert span_text(source, outer["scope"]) == "he stayed."


@pytest.mark.parametrize("sentence", ["“Really?” Jo asked.", "The word “Go!” appears twice."])
def test_continuing_sentence_preserves_its_quotation(sentence):
    source = sentence + " She left."
    first, second = events(source, "terminal.period")
    assert span_text(source, first["sentence"]) == sentence
    assert span_text(source, second["sentence"]) == "She left."


@pytest.mark.parametrize("listener", ["I", "Mira"])
def test_inline_quote_before_capitalized_continuation_retains_outer_subject(listener):
    left = f"The cry “Help!” {listener} heard came from upstairs"
    source = f"{left}; Jo heard it too."
    link, = events(source, "semicolon.link")
    assert span_text(source, link["left"]) == left
    assert span_text(source, link["right"]) == "Jo heard it too"
    period, = events(source, "terminal.period")
    assert span_text(source, period["sentence"]) == source

    reported = f'Jo shouted, “Help!” {listener} heard it; we ran.'
    link, = events(reported, "semicolon.link")
    assert span_text(reported, link["left"]) == f"{listener} heard it"


@pytest.mark.parametrize("aside", ["(He stayed.)", "[He stayed.]", "([He stayed.])"])
def test_standalone_parenthetical_sentence_closes_before_following_clause(aside):
    source = f"She left. {aside} They slept."
    first, inner, last = events(source, "terminal.period")
    assert [span_text(source, e["sentence"]) for e in (first, inner, last)] == [
        "She left.", "He stayed.", "They slept."
    ]
    assert span_text(source, last["scope"]) == "They slept."

    source = f"{aside} They slept; we waited."
    link, = events(source, "semicolon.link")
    assert span_text(source, link["left"]) == "They slept"
    assert span_text(source, link["right"]) == "we waited"
    last = events(source, "terminal.period")[-1]
    assert span_text(source, last["sentence"]) == "They slept; we waited."


@pytest.mark.parametrize("source", [
    "The package (fragile!) arrived.",
    "The prize [a surprise!] Jo won was a book.",
])
def test_inline_parenthetical_retains_containing_sentence(source):
    stop, = events(source, "terminal.period")
    assert span_text(source, stop["scope"]) == span_text(source, stop["sentence"]) == source


def test_same_speaker_in_successive_quotes_keeps_each_reporting_occurrence():
    source = "Jo said, “Hello.” Jo asked, “Who are you?”"
    first, second = events(source, "quote.span")
    second_jo = source.rindex("Jo")
    assert first["speaker"] == [0, 2]
    assert second["speaker"] == [second_jo, second_jo + 2]
    assert [span_text(source, q["reporting"]) for q in (first, second)] == ["said", "asked"]
    commas = events(source, "comma.reporting")
    assert [comma["start"] for comma in commas] == [source.index(","), source.rindex(",")]
    assert [comma["reporting"] for comma in commas] == [first["reporting"], second["reporting"]]

    untagged, tagged = events("“Hello.” Jo asked, “Who?”", "quote.span")
    assert untagged["speaker"] is None and untagged["reporting"] is None
    assert tagged["speaker"] is not None


def test_reporting_clause_can_link_two_parts_of_one_utterance():
    source = "“Well,” Jo said, “here we go.”"
    first, second = events(source, "quote.span")
    assert span_text(source, first["speaker"]) == "Jo"
    assert span_text(source, first["reporting"]) == "said"
    assert (first["speaker"], first["reporting"]) == (second["speaker"], second["reporting"])
    assert [e["start"] for e in events(source, "comma.reporting")] == [source.index(","), source.rindex(",")]


def test_genitive_inside_single_quotes_and_adjacent_turn_attribution():
    text = "'The dogs' bowls are here.' Jo said. 'Really?'"
    first, second = events(text, "quote.span")
    assert span_text(text, first["scope"]) == "The dogs' bowls are here."
    assert span_text(text, first["speaker"]) == "Jo"
    assert second["speaker"] is None
    assert events(";", "semicolon.unresolved")


def test_literary_reporting_clause_and_moved_quote():
    # Faulkner, The Sound and the Fury, April Seventh, 1928. Project Gutenberg
    # 75170, paragraph 13. The source uses a period where a question is intended.
    source = "“What is it now.” Mother said."
    quote, = events(source, "quote.span")
    assert span_text(source, quote["scope"]) == "What is it now."
    assert quote["medium"] == "speech"
    assert span_text(source, quote["speaker"]) == "Mother"
    assert quote["addressee"] is None
    assert [e["frame"] for e in events(source, "terminal.period")] == ["quoted", "outer"]
    shifted = "“What is it now. Mother” said."
    reading, = events(shifted, "quote.span")
    assert span_text(shifted, reading["scope"]) == "What is it now. Mother"
    assert reading["speaker"] is None


def test_inscription_and_unattributed_quoted_text():
    # A Rose for Emily, UVA Literature in Context TEI, paragraph 42, final clause.
    source = 'written on the box, under the skull and bones: "for rats."'
    quoted, = events(source, "quote.span")
    assert span_text(source, quoted["scope"]) == "for rats."
    assert quoted["medium"] == "inscription" and quoted["speaker"] is None
    unknown, = events('“Jo.”', "quote.span")
    assert unknown["medium"] == "unresolved" and unknown["addressee"] is None


def test_dash_pair_differs_from_interruptions_across_turns():
    aside = "Her cousin — the carpenter with the red bag — left."
    event, = events(aside, "dash.aside")
    assert span_text(aside, event["scope"]).strip() == "the carpenter with the red bag"
    dialogue = '“Before you—”\n\n“Tomorrow.”\n\n“But, Uncle—”'
    interruptions = events(dialogue, "dash.interruption")
    assert [dialogue[e["start"]:e["end"]] for e in interruptions] == ["—", "—"]
    assert not events(dialogue, "dash.aside")


@pytest.mark.parametrize(("middle", "rule", "left", "right"), [
    ("we had agreed; nobody objected", "semicolon.link", "we had agreed", "nobody objected"),
    ("one condition: everybody agreed", "colon.introduction", "one condition", "everybody agreed"),
])
def test_clause_separator_inside_dash_aside_stays_in_its_own_scope(middle, rule, left, right):
    host = f"The plan — {middle} — went ahead"
    source = host + "."
    aside, = events(source, "dash.aside")
    assert span_text(source, aside["scope"]).strip() == middle
    inner, = events(source, rule)
    assert span_text(source, inner["left"]) == left
    assert span_text(source, inner["right"]) == right
    period, = events(source, "terminal.period")
    assert span_text(source, period["scope"]) == span_text(source, period["sentence"]) == source

    source = host + "; we left."
    outer = events(source, "semicolon.link")[-1]
    assert span_text(source, outer["left"]) == host
    assert span_text(source, outer["right"]) == "we left"
    period, = events(source, "terminal.period")
    assert span_text(source, period["sentence"]) == source
    assert span_text(source, period["scope"]) == "we left."


def test_malformed_quote_cannot_swallow_next_paragraph():
    source = 'The note reads “See\n\nthe next chapter.”'
    assert events(source, "delimiter.unresolved")
    assert not events(source, "quote.span")
    assert not events("The apostrophe in can't stays lexical.", "quote.span")


@pytest.mark.parametrize("newline", ["\n", "\r", "\r\n"])
def test_soft_wrapping_and_paragraph_break_are_distinct(newline):
    soft = "“Wait for" + newline + "me.”"
    quote, = events(soft, "quote.span")
    assert span_text(soft, quote["scope"]) == "Wait for" + newline + "me."
    hard = "“Wait for" + newline + newline + "me.”"
    assert events(hard, "delimiter.unresolved") and not events(hard, "quote.span")


def test_nested_delimiters_preserve_scalar_offsets():
    source = '🚪 (The card [new] read “Jo.”)'
    for rule, inner in [("parentheses.aside", "The card [new] read “Jo.”"),
                        ("brackets.insertion", "new"), ("quote.span", "Jo.")]:
        event, = events(source, rule)
        assert span_text(source, event["scope"]) == inner
    quote, = events(source, "quote.span")
    assert quote["start"] == source.index("“")
    assert span_text(source, quote["closer"]) == "”"


def test_clock_colon_and_decimal_do_not_end_clauses():
    source = "At 3:15 I paid 3.14."
    separator, = events(source, "colon.numeric")
    assert source[separator["start"]:separator["end"]] == ":"
    assert [e["start"] for e in events(source, "terminal.period")] == [len(source) - 1]
    assert not events(source, "colon.introduction")


def test_word_punctuation_is_preserved_at_its_own_offset():
    source = "Dr. Sands can’t read the blue-green map/legend…"
    marks = {
        "period.abbreviation": ".", "apostrophe.contraction": "’", "hyphen.join": "-",
        "slash.unresolved": "/", "terminal.ellipsis": "…",
    }
    for rule, mark in marks.items():
        occurrence, = events(source, rule)
        assert [occurrence["start"], occurrence["end"]] == [source.index(mark), source.index(mark)+1]
    assert not events(source, "terminal.period")


def test_unclosed_punctuation_and_ambiguous_commas_survive_json_replay():
    text = "Jo, perhaps.\r\n(“Unfinished e\u0301…"
    record = parse_punctuation(text)
    assert record["source"] == text
    cited = {e["rule"] for e in record["events"]}
    cited.update(option for e in record["events"] for option in e.get("alternatives", ()))
    assert cited == record["definitions"].keys()
    assert all(d["definition"] and d["source"] for d in record["definitions"].values())
    assert replay_punctuation(json.loads(json.dumps(record))) == record
    assert events(text, "delimiter.unresolved")
    assert not events(text, "comma.vocative")


@pytest.mark.parametrize("change", ["scope", "rule", "role", "order", "definitions", "source", "hash"])
def test_changed_reading_is_rejected_on_replay(change):
    source = 'Mara said, “Time to go.”'
    record = deepcopy(parse_punctuation(source))
    quote = next(e for e in record["events"] if e["rule"] == "quote.span")
    if change == "scope":
        quote["scope"][0] += 1
    elif change == "rule":
        quote["rule"] = "dash.aside"
    elif change == "role":
        quote["medium"] = "inscription"
    elif change == "order":
        record["events"].reverse()
    elif change == "definitions":
        record["definitions"].clear()
    elif change == "source":
        record["source"] = source.replace("“", " ")
    else:
        record["source_sha256"] = "0" * 64
    with pytest.raises(ValueError):
        replay_punctuation(record)


@pytest.mark.parametrize("opening,closing", [("‘", "’"), ("'", "'")])
def test_number_can_start_a_single_quoted_passage(opening, closing):
    for words in ("3 people left.", "99 people left.", "1986"):
        source = f"(Jo said, {opening}{words}{closing})"
        quote, = events(source, "quote.span")
        assert span_text(source, quote["scope"]) == words
        assert span_text(source, quote["speaker"]) == "Jo"
        assert events(source, "comma.reporting")
        assert events(source, "parentheses.aside")
        assert not events(source, "delimiter.unresolved")


def test_omitted_century_remains_inside_its_own_sentence_or_quotation():
    for source in ("(It happened in '99.)", "(It happened in ’99.)", "I saw '80s fashions.",
                   "In '99 the dogs' bowls clattered."):
        assert not events(source, "quote.span")
        assert not events(source, "delimiter.unresolved")
        assert events(source, "apostrophe.unresolved")
    for source in ("Jo said, ‘It happened in ’99.’", "Jo said, 'It happened in '99.'"):
        quote, = events(source, "quote.span")
        assert span_text(source, quote["scope"]) == source[10:-1]


@pytest.mark.parametrize("subject,complete", [
    ("Jo and Mira", True), ("Jo or Mira", True), ("Jo & Mira", True),
    ("Jo, Mira, and Luz", False), ("Jo, Mira and Luz", False), ("Jo and the driver Mira", False),
])
def test_coordinated_reporting_subject_is_never_attributed_to_its_last_member(subject, complete):
    source = f"{subject} said, “Go.”"
    quote, = events(source, "quote.span")
    assert quote["speaker"] is None
    if complete:
        assert span_text(source, quote["reporting_subject"]) == subject
    else:
        assert quote["reporting_subject"] is None
    assert quote["medium"] == "speech" and span_text(source, quote["reporting"]) == "said"
    assert events(source, "comma.reporting")
# ratios: loc_comments=309:4 imports_exports=4:32 calls_definitions=171:32
