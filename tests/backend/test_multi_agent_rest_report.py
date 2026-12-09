import pytest

from backend.server import app as server_app


@pytest.mark.asyncio
async def test_multi_agent_rest_report_exports_the_complete_report(monkeypatch):
    report = "# Complete multi-agent report\n\nAll sections are present."
    exported = {}

    async def fake_run_agent(**kwargs):
        assert kwargs["report_type"] == "multi_agents"
        assert kwargs["return_researcher"] is True
        return report

    async def fake_write_word(content, research_id):
        exported["docx"] = content
        return f"outputs/{research_id}.docx"

    async def fake_write_pdf(content, research_id):
        exported["pdf"] = content
        return f"outputs/{research_id}.pdf"

    monkeypatch.setattr(server_app, "run_agent", fake_run_agent)
    monkeypatch.setattr(server_app, "write_md_to_word", fake_write_word)
    monkeypatch.setattr(server_app, "write_md_to_pdf", fake_write_pdf)

    request = server_app.ResearchRequest(
        task="Test the multi-agent REST response",
        report_type="multi_agents",
        report_source="web",
        tone="Objective",
        repo_name="",
        branch_name="",
        generate_in_background=False,
    )

    response = await server_app.write_report(request, "research-id")

    assert response["report"] == report
    assert exported == {"docx": report, "pdf": report}
