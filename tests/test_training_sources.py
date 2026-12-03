"""Licence and purpose gates for training sources."""

import pytest

from loom.training import sources


def test_unknown_source_is_rejected():
    with pytest.raises(sources.SourceError):
        sources.get("definitely-not-a-dataset")


def test_unverified_licence_blocks_by_default():
    with pytest.raises(sources.SourceError, match="unverified licence"):
        sources.check("cic-ids2017", purpose="defensive")


def test_explicit_override_is_allowed():
    assert sources.check("cic-ids2017", purpose="defensive", allow_unverified=True).name


def test_security_sources_are_defensive_only():
    with pytest.raises(sources.SourceError, match="defensive use only"):
        sources.check("cic-ids2017", purpose="offensive", allow_unverified=True)


def test_general_sources_are_not_defensive_restricted():
    source = sources.check("ultrachat-200k", purpose="instruction", allow_unverified=True)
    assert source.task == "instruction"


def test_approval_records_a_licence_decision():
    approved = sources.approve("orca-math-200k", "MIT")
    assert approved.licence_state == sources.LICENSED
    assert approved.commercial_ok is True


def test_summary_covers_every_source():
    names = {row["name"] for row in sources.summary()}
    assert names == set(sources.SOURCES)
