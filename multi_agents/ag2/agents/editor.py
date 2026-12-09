from datetime import datetime
from typing import Dict, Optional, List

from multi_agents.agents.utils.views import print_agent_output
from multi_agents.agents.utils.llms import call_model


class EditorAgent:
    """Agent responsible for planning the research outline."""

    def __init__(self, websocket=None, stream_output=None, tone=None, headers=None):
        self.websocket = websocket
        self.stream_output = stream_output
        self.tone = tone
        self.headers = headers or {}

    async def plan_research(self, research_state: Dict[str, any]) -> Dict[str, any]:
        initial_research = research_state.get("initial_research")
        task = research_state.get("task")
        include_human_feedback = task.get("include_human_feedback")
        human_feedback = research_state.get("human_feedback")
        max_sections = task.get("max_sections")

        prompt = self._create_planning_prompt(
            initial_research, include_human_feedback, human_feedback, max_sections
        )

        print_agent_output(
            "Planning an outline layout based on initial research...", agent="EDITOR"
        )
        plan = await call_model(
            prompt=prompt,
            model=task.get("model"),
            response_format="json",
        )

        return {
            "title": plan.get("title"),
            "date": plan.get("date"),
            "sections": plan.get("sections"),
        }

    def _create_planning_prompt(
        self,
        initial_research: str,
        include_human_feedback: bool,
        human_feedback: Optional[str],
        max_sections: int,
    ) -> List[Dict[str, str]]:
        return [
            {
                "role": "system",
                "content": "你是一名研究编辑，负责监督研究项目从启动到完成的全过程。"
                "你的主要任务是根据初步研究摘要规划文章的章节结构，并确保标题和章节名称使用简体中文。\n ",
            },
            {
                "role": "user",
                "content": self._format_planning_instructions(
                    initial_research, include_human_feedback, human_feedback, max_sections
                ),
            },
        ]

    def _format_planning_instructions(
        self,
        initial_research: str,
        include_human_feedback: bool,
        human_feedback: Optional[str],
        max_sections: int,
    ) -> str:
        today = datetime.now().strftime("%d/%m/%Y")
        feedback_instruction = (
            f"人工反馈：{human_feedback}。你必须依据人工反馈规划章节。"
            if include_human_feedback and human_feedback and human_feedback != "no"
            else ""
        )

        return f"""今天的日期是 {today}
                   研究摘要报告：'{initial_research}'
                   {feedback_instruction}
                   \n你的任务是根据上述研究摘要，为研究项目生成章节标题大纲。
                   最多生成 {max_sections} 个章节标题。
                   子标题只能聚焦相关研究主题，不得包含引言、结论和参考文献。
                   研究标题和所有章节标题必须使用简体中文；专有名词可保留原语言。
                   除 JSON 外不要返回任何内容。JSON 必须保留字段 'title'（字符串）、'date' 和
                   'sections'（最多 {max_sections} 个章节标题），结构如下：
                   '{{title: 字符串形式的研究标题, date: 今天的日期,
                   sections: ['章节标题 1', '章节标题 2', '章节标题 3' ...]}}'."""
