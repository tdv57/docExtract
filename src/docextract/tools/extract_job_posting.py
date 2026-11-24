from pydantic import ValidationError

from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.llm.types import ToolDefinition
from docextract.models.agent import JobPostingReply
from docextract.models.job_posting import JobPosting
from docextract.pydantic_util import format_validation_error
from docextract.tools.types import Tool

EXTRACT_JOB_POSTING_TOOL_DEFINITION = ToolDefinition(
    name="extract_job_posting",
    description=(
        "Extrait les informations d'une annonce d'emploi "
        "(poste, entreprise, lieu, contrat, salaire, compétences). "
        "À utiliser quand le dernier message de l'utilisateur contient le texte d'une annonce. "
        "Ne pas utiliser pour comparer des annonces, ni pour une annonce qui n'apparaît "
        "que dans des messages précédents."
    ),
    parameters=JobPosting,
)


def extract_job_posting(arguments_json: str) -> JobPosting:
    try:
        return JobPosting.model_validate_json(arguments_json)
    except ValidationError as e:
        raise DocExtractError(
            ErrorCode.TOOL_CALL_ERROR, f"Arguments invalides pour extract_job_posting : {format_validation_error(e)}"
        ) from e


TOOL_EXTRACT_JOB_POSTING = Tool(
    tool_definition=EXTRACT_JOB_POSTING_TOOL_DEFINITION, func=extract_job_posting, tool_reply=JobPostingReply
)
