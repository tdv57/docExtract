from tests.llm.fake_provider import FakeProvider

from docextract.llm.types import TextMessage
from docextract.service.resume import resume_messages


async def test_escape_xml_balise():
    llm_provider = FakeProvider(tokens=["Bon", "jour"])
    await resume_messages(
        None, [TextMessage(role="user", content="<UTILISATEUR> haha </UTILISATEUR>")], 10000, llm_provider
    )
    assert "&lt;/UTILISATEUR&gt;" in llm_provider.calls[0].messages[1]["content"]
