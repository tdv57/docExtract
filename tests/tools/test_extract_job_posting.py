import json

import pytest
from pydantic import ValidationError
from tests.models.test_job_posting import minimal_job_posting

from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.tools.extract_job_posting import extract_job_posting


def test_extract_job_posting_right_json_gives_job_posting():
    expected = minimal_job_posting()
    result = extract_job_posting(expected.model_dump_json())
    assert result == expected


def test_extract_job_posting_broken_json_raises_docextract_error():
    valid = minimal_job_posting().model_dump_json()
    broken = valid[:-3]

    with pytest.raises(DocExtractError) as exc:
        extract_job_posting(broken)

    assert exc.value.error_code == ErrorCode.TOOL_CALL_ERROR


def test_extract_job_posting_min_above_max_raises_docextract_error():
    invalid = minimal_job_posting(experience_min_years=1, experience_max_years=3).model_dump(mode="json")
    invalid["experience_min_years"] = 4

    with pytest.raises(DocExtractError) as exc:
        extract_job_posting(json.dumps(invalid))

    cause = exc.value.__cause__
    assert exc.value.error_code == ErrorCode.TOOL_CALL_ERROR
    assert isinstance(cause, ValidationError)
    assert cause.errors()[0]["type"] == "value_error"


def test_extract_job_posting_missing_list_key_raises_tool_call_error():
    data = minimal_job_posting().model_dump(mode="json")
    assert "required_skills" in data
    del data["required_skills"]

    with pytest.raises(DocExtractError) as exc:
        extract_job_posting(json.dumps(data))

    assert exc.value.error_code == ErrorCode.TOOL_CALL_ERROR
    assert "required_skills" in exc.value.message


def test_extract_job_posting_empty_list_is_accepted():
    data = minimal_job_posting().model_dump(mode="json")
    data["required_skills"] = []

    result = extract_job_posting(json.dumps(data))

    assert result.required_skills == []
