import pytest

from id_email_type.domains import ISP_PARENTS, is_personal_domain, personal_domains


def test_list_actually_loaded():
    """Guards the packaging failure mode: if the data file goes missing from the
    wheel, the set is empty and every address silently classifies as business."""
    domains = personal_domains()
    assert len(domains) > 10_000
    assert "gmail.com" in domains


@pytest.mark.parametrize("domain", ["gmail.com", "yahoo.com", "aol.com", "proton.me", "rr.com"])
def test_vendored_domains(domain):
    assert is_personal_domain(domain) is True


@pytest.mark.parametrize("domain", ["alltel.net", "gulftel.com"])
def test_override_domains(domain):
    assert is_personal_domain(domain) is True


@pytest.mark.parametrize("domain", ["carolina.rr.com", "triad.rr.com", "ec.rr.com"])
def test_isp_parent_suffix_rule(domain):
    assert is_personal_domain(domain) is True


@pytest.mark.parametrize("domain", ["kw.com", "allentate.com", "remax.net", "example.com"])
def test_business_domains(domain):
    assert is_personal_domain(domain) is False


def test_suffix_rule_is_scoped_not_general():
    """The vendored list contains cox.com. A general 'is any ancestor listed?'
    rule would make every *.cox.com subdomain personal; the explicit parent
    allowlist is what stops that."""
    assert "rr.com" in ISP_PARENTS
    assert "cox.com" not in ISP_PARENTS
    assert is_personal_domain("mail.cox.com") is False


def test_suffix_rule_needs_a_dot_boundary():
    """notrr.com must not match the rr.com parent."""
    assert is_personal_domain("notrr.com") is False


@pytest.mark.parametrize("domain", [None, "", "   ", 42, [], object()])
def test_missing_or_odd_input_is_not_personal_and_never_raises(domain):
    assert is_personal_domain(domain) is False


def test_trailing_dot_and_case():
    assert is_personal_domain("GMAIL.COM.") is True
