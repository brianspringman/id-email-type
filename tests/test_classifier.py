"""Addresses here are anonymized. The domains are real and are the entire point
-- classification looks at nothing else -- so local parts carry no test value and
no real contact data needs to live in the repo.
"""

import pytest

from id_email_type.classifier import EmailType, classify


@pytest.mark.parametrize(
    ("email", "expected"),
    [
        # Public services -> personal.
        ("someone@gmail.com", EmailType.PERSONAL),
        ("someone@bellsouth.net", EmailType.PERSONAL),
        ("someone@proton.me", EmailType.PERSONAL),
        ("someone@yahoo.com", EmailType.PERSONAL),
        ("someone@aol.com", EmailType.PERSONAL),
        # Company domains -> business.
        ("someone@blantonrealestategroup.com", EmailType.BUSINESS),
        ("someone@kw.com", EmailType.BUSINESS),
        ("someone@remax.net", EmailType.BUSINESS),
        # Lead-gen aliases have no home of their own; they are not a public
        # service, so they land in business. Documented, not accidental.
        ("123456789-987654321@homesconnectleads.com", EmailType.BUSINESS),
        ("12345@default.com", EmailType.BUSINESS),
        ("someone@fivestreet.me", EmailType.BUSINESS),
    ],
)
def test_classify_known_addresses(email, expected):
    assert classify(email) is expected


@pytest.mark.parametrize(
    "email",
    [
        "someone@triad.rr.com",
        "someone@carolina.rr.com",
        "someone@ec.rr.com",  # Not in any list, and never will be. The rule covers it.
        "someone@austin.rr.com",
        "someone@rr.com",
    ],
)
def test_road_runner_subdomains_are_personal(email):
    """The suffix rule. carolina.rr.com is on almost no published list, and
    triad.rr.com on none -- but rr.com is on all of them."""
    assert classify(email) is EmailType.PERSONAL


@pytest.mark.parametrize("email", ["someone@alltel.net", "someone@gulftel.com"])
def test_overridden_domains_are_personal(email):
    """Consumer ISPs that every candidate list misses. Without overrides.txt
    these are `business`, which is the silent-miss failure mode."""
    assert classify(email) is EmailType.PERSONAL


def test_case_and_padding_are_ignored():
    assert classify("  SomeOne@KW.COM  ") is EmailType.BUSINESS
    assert classify("  Someone@GMAIL.com ") is EmailType.PERSONAL


@pytest.mark.parametrize("email", [None, "", "   ", "\t\n", 42, [], {}, object()])
def test_missing_or_odd_input_is_unknown_and_never_raises(email):
    assert classify(email) is EmailType.UNKNOWN


@pytest.mark.parametrize(
    "email",
    ["not-an-email", "@nolocal.com", "nodomain@", "two@@ats.com", "spaces in@here.com", "a@b"],
)
def test_unparseable_is_unknown(email):
    assert classify(email) is EmailType.UNKNOWN


def test_placeholder_address_is_not_laundered_into_personal():
    """noemail@noemail.com parses fine, so it is `business` -- wrong-ish, but a
    data-quality problem. The okutbay list has noemail.com in it and would call
    this `personal`, which is worse: it would look like a real answer."""
    assert classify("noemail@noemail.com") is EmailType.BUSINESS


def test_typo_domain_is_business_not_personal():
    """carolina.rr.co is a truncated carolina.rr.com, and gmail.com.com a
    fat-fingered gmail.com. No list has either and none should -- we do not
    guess at typos."""
    assert classify("someone@carolina.rr.co") is EmailType.BUSINESS
    assert classify("someone@gmail.com.com") is EmailType.BUSINESS


def test_email_type_values_are_the_spec_strings():
    assert EmailType.BUSINESS.value == "business"
    assert EmailType.PERSONAL.value == "personal"
    assert EmailType.UNKNOWN.value == "unknown"
