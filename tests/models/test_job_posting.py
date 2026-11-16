from datetime import date

import pytest
from pydantic import ValidationError

from docextract.enums.contract_type_enum import ContractTypeEnum
from docextract.enums.currency_enum import CurrencyEnum
from docextract.enums.salary_period_enum import SalaryPeriodEnum
from docextract.enums.work_mode_enum import WorkModeEnum
from docextract.models.job_posting import JobPosting, RemotePolicy, Salary


def maximal_job_posting() -> JobPosting:
    return minimal_job_posting(
        title="title",
        company_name="company name",
        location="location",
        contract_type=ContractTypeEnum.CDI,
        remote_policy=RemotePolicy(
            work_mode=WorkModeEnum.HYBRID,
            remote_days_per_week=3,
        ),
        salary=Salary(
            min_salary=10.5,
            max_salary=12.5,
            salary_period=SalaryPeriodEnum.HOUR,
            salary_currency=CurrencyEnum.EUR,
        ),
        experience_min_years=2,
        experience_max_years=5,
        required_skills=["required"],
        nice_to_have_skills=["Skill"],
        benefits=["benefits"],
        summary="summary",
        required_languages=["français"],
        deadline=date(2026, 12, 15),
        start_date=date(2026, 12, 21),
        source_url="http://localhost/test",
    )


def minimal_job_posting(
    title="title",
    company_name=None,
    location=None,
    contract_type=None,
    remote_policy=None,
    salary=None,
    experience_min_years=None,
    experience_max_years=None,
    required_skills=None,
    nice_to_have_skills=None,
    benefits=None,
    summary="summary",
    required_languages=None,
    deadline=None,
    start_date=None,
    source_url=None,
) -> JobPosting:
    required_skills = [] if required_skills is None else required_skills
    nice_to_have_skills = [] if nice_to_have_skills is None else nice_to_have_skills
    benefits = [] if benefits is None else benefits
    required_languages = [] if required_languages is None else required_languages
    return JobPosting(
        title=title,
        company_name=company_name,
        location=location,
        contract_type=contract_type,
        remote_policy=remote_policy,
        salary=salary,
        experience_min_years=experience_min_years,
        experience_max_years=experience_max_years,
        required_skills=required_skills,
        nice_to_have_skills=nice_to_have_skills,
        benefits=benefits,
        summary=summary,
        required_languages=required_languages,
        deadline=deadline,
        start_date=start_date,
        source_url=source_url,
    )


def test_full_model():
    maximal_job_posting()


def test_min_model():
    minimal_job_posting()


def test_remote_policy_error_remote():
    with pytest.raises(ValidationError, match="que si le mode de travail indiqué est HYBRID"):
        minimal_job_posting(remote_policy=RemotePolicy(work_mode=WorkModeEnum.REMOTE, remote_days_per_week=3))


def test_remote_policy_error_on_site():
    with pytest.raises(ValidationError, match="que si le mode de travail indiqué est HYBRID"):
        minimal_job_posting(remote_policy=RemotePolicy(work_mode=WorkModeEnum.ON_SITE, remote_days_per_week=3))


def test_remote_policy_hybrid():
    minimal_job_posting(remote_policy=RemotePolicy(work_mode=WorkModeEnum.HYBRID, remote_days_per_week=3))


def test_xp_error():
    with pytest.raises(ValidationError, match="minimale doit être"):
        minimal_job_posting(experience_min_years=2, experience_max_years=1)


def test_salary_error():
    with pytest.raises(ValidationError, match="minimum doit être"):
        minimal_job_posting(
            salary=Salary(
                min_salary=15.5, max_salary=12.5, salary_period=SalaryPeriodEnum.HOUR, salary_currency=CurrencyEnum.EUR
            )
        )


def test_unknown_enum_error():
    with pytest.raises(ValidationError) as exc:
        minimal_job_posting(contract_type="UNKNOWN")
    error = exc.value.errors()[0]
    assert error["loc"] == ("contract_type",)
    assert error["type"] == "enum"


def test_json_schema_every_field_has_description():
    schema = JobPosting.model_json_schema()
    for name, prop in schema["properties"].items():
        assert prop.get("description"), f"description manquante : {name}"
