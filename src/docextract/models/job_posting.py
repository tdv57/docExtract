from datetime import date
from typing import Self

from pydantic import BaseModel, Field, HttpUrl, model_validator

from docextract.enums.contract_type_enum import ContractTypeEnum
from docextract.enums.currency_enum import CurrencyEnum
from docextract.enums.salary_period_enum import SalaryPeriodEnum
from docextract.enums.work_mode_enum import WorkModeEnum


class RemotePolicy(BaseModel):
    work_mode: WorkModeEnum = Field(
        description=("Mode de travail du poste d'après l'annonce : sur site, hybride ou en télétravail complet."),
    )
    remote_days_per_week: int | None = Field(
        description=(
            "Nombre de jours de télétravail par semaine d'après l'annonce. "
            "À renseigner uniquement si le poste est hybride, "
            "null si l'information n'est pas indiquée."
        ),
        ge=0,
        le=7,
    )

    @model_validator(mode="after")
    def remote_days_only_with_work_mode_remote(self) -> Self:
        if self.remote_days_per_week is not None and self.work_mode != WorkModeEnum.HYBRID:
            raise ValueError(
                "On ne peut indiquer le nombre de jours en télétravail que si le mode de travail indiqué est HYBRID"
            )
        return self


class Salary(BaseModel):
    min_salary: float | None = Field(
        description=(
            "Salaire minimum indiqué dans l'annonce. "
            "Si l'annonce donne un montant unique, le reporter "
            "aussi dans max_salary. null si l'information n'est pas indiquée."
        ),
        ge=0,
    )
    max_salary: float | None = Field(
        description=(
            "Salaire maximum indiqué dans l'annonce. "
            "Si l'annonce donne un montant unique, le reporter "
            "aussi dans min_salary. null si l'information n'est pas indiquée."
        ),
        ge=0,
    )
    salary_period: SalaryPeriodEnum | None = Field(
        description=(
            "Période à laquelle se rapportent les montants de l'annonce "
            "(par exemple annuel, mensuel ou journalier). "
            "null si l'information n'est pas indiquée."
        ),
    )
    salary_currency: CurrencyEnum | None = Field(
        description=(
            "Devise du salaire indiquée dans l'annonce (code ISO 4217). null si l'information n'est pas indiquée."
        )
    )

    @model_validator(mode="after")
    def check_min_le_max(self) -> Self:
        if self.min_salary is not None and self.max_salary is not None and self.min_salary > self.max_salary:
            raise ValueError("Le salaire minimum doit être infèrieur ou égal au salaire maximum")
        return self


class JobPosting(BaseModel):
    title: str = Field(description="Intitulé du poste tel qu'il apparaît dans l'annonce.")
    company_name: str | None = Field(
        description="Nom de l'entreprise qui recrute, null si l'information n'est pas indiquée."
    )
    location: str | None = Field(
        description=(
            "Lieu de travail du poste (ville, région ou pays, tel qu'indiqué dans l'annonce), "
            "null si l'information n'est pas indiquée."
        )
    )
    contract_type: ContractTypeEnum | None = Field(
        description="Type de contrat de travail proposé, null si l'information n'est pas indiquée."
    )
    remote_policy: RemotePolicy | None = Field(
        description="Politique de télétravail du poste, null si l'information n'est pas indiquée."
    )
    salary: Salary | None = Field(
        description="Rémunération proposée par l'annonce, null si aucun salaire n'est indiqué."
    )
    experience_min_years: int | None = Field(
        description=(
            "Nombre minimum d'années d'expèrience demandé. "
            "Pour « 3 à 5 ans », renseigner 3 ; pour « 5 ans minimum » ou « 5 ans d'expèrience », renseigner 5. "
            "null si l'information n'est pas indiquée."
        ),
        ge=0,
    )
    experience_max_years: int | None = Field(
        description=(
            "Nombre maximum d'années d'expèrience demandé. "
            "Pour « 3 à 5 ans », renseigner 5 ; null si aucune borne maximale n'est indiquée."
        ),
        ge=0,
    )
    required_skills: list[str] = Field(
        description=(
            "Compétences exigées ou indispensables d'après l'annonce (technologies, outils, "
            "savoir-faire). Intitulés courts, sans phrases. Liste vide s'il n'y en a pas."
        )
    )
    nice_to_have_skills: list[str] = Field(
        description=(
            "Compétences présentées comme un plus, souhaitées ou appréciées d'après l'annonce. "
            "Intitulés courts, sans doublon avec required_skills. Liste vide s'il n'y en a pas."
        )
    )
    benefits: list[str] = Field(
        description=(
            "Avantages proposés par l'annonce (tickets restaurant, mutuelle, RTT, etc.), "
            "sous forme d'intitulés courts. Liste vide s'il n'y en a pas."
        )
    )
    summary: str = Field(
        description=(
            "Résumé de l'annonce en 300 caractères maximum, en français même si l'annonce est dans une autre langue."
        ),
        min_length=1,
        max_length=500,
    )
    required_languages: list[str] = Field(
        description=(
            "Langues exigées pour le poste, avec le niveau s'il est précisé "
            "(par exemple « Anglais (courant) »). Liste vide s'il n'y en a pas."
        )
    )
    deadline: date | None = Field(
        description=(
            "Date limite de candidature au format ISO AAAA-MM-JJ. "
            "null si l'annonce n'en indique pas ou si l'année ne peut pas être déterminée."
        )
    )
    start_date: date | None = Field(
        description=(
            "Date de prise de poste souhaitée par l'entreprise, au format ISO AAAA-MM-JJ. "
            "Si seul le mois est indiqué (« septembre 2027 »), renseigner le premier jour du mois. "
            "null si l'annonce n'indique rien, ou si la date ne peut pas être déterminée "
            "(par exemple « dès que possible », ou une date sans année)."
        )
    )
    source_url: HttpUrl | None = Field(
        description=(
            "url de l'annonce uniquement si l'URL apparaît explicitement dans le texte, "
            "null si la source n'est pas indiquée"
        )
    )

    @model_validator(mode="after")
    def xp_min_le_xp_max(self) -> Self:
        if (
            self.experience_max_years is not None
            and self.experience_min_years is not None
            and self.experience_min_years > self.experience_max_years
        ):
            raise ValueError("L'expèrience minimale doit être infèrieure ou égale à l'expèrience maximale")
        return self
