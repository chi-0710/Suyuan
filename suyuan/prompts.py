import warnings
from datetime import date, datetime, timezone

from langchain_core.documents import Document

from .config import Config
from .utils.enum import ReportSource, ReportType, Tone
from .utils.enum import PromptFamily as PromptFamilyEnum
from typing import Callable, List, Dict, Any


## Prompt Families #############################################################

class PromptFamily:
    """General purpose class for prompt formatting.

    This may be overwritten with a derived class that is model specific. The
    methods are broken down into two groups:

    1. Prompt Generators: These follow a standard format and are correlated with
        the ReportType enum. They should be accessed via
        get_prompt_by_report_type

    2. Prompt Methods: These are situation-specific methods that do not have a
        standard signature and are accessed directly in the agent code.

    All derived classes must retain the same set of method names, but may
    override individual methods.
    """

    def __init__(self, config: Config):
        """Initialize with a config instance. This may be used by derived
        classes to select the correct prompting based on configured models and/
        or providers
        """
        self.cfg = config

    # MCP-specific prompts
    @staticmethod
    def generate_mcp_tool_selection_prompt(query: str, tools_info: List[Dict], max_tools: int = 3) -> str:
        """
        Generate prompt for LLM-based MCP tool selection.
        
        Args:
            query: The research query
            tools_info: List of available tools with their metadata
            max_tools: Maximum number of tools to select
            
        Returns:
            str: The tool selection prompt
        """
        import json
        
        return f"""You are a research assistant helping to select the most relevant tools for a research query.

RESEARCH QUERY: "{query}"

AVAILABLE TOOLS:
{json.dumps(tools_info, indent=2)}

TASK: Analyze the tools and select EXACTLY {max_tools} tools that are most relevant for researching the given query.

SELECTION CRITERIA:
- Choose tools that can provide information, data, or insights related to the query
- Prioritize tools that can search, retrieve, or access relevant content
- Consider tools that complement each other (e.g., different data sources)
- Exclude tools that are clearly unrelated to the research topic

Return a JSON object with this exact format:
{{
  "selected_tools": [
    {{
      "index": 0,
      "name": "tool_name",
      "relevance_score": 9,
      "reason": "Detailed explanation of why this tool is relevant"
    }}
  ],
  "selection_reasoning": "Overall explanation of the selection strategy"
}}

Select exactly {max_tools} tools, ranked by relevance to the research query.
"""

    @staticmethod
    def generate_mcp_research_prompt(query: str, selected_tools: List) -> str:
        """
        Generate prompt for MCP research execution with selected tools.
        
        Args:
            query: The research query
            selected_tools: List of selected MCP tools
            
        Returns:
            str: The research execution prompt
        """
        # Handle cases where selected_tools might be strings or objects with .name attribute
        tool_names = []
        for tool in selected_tools:
            if hasattr(tool, 'name'):
                tool_names.append(tool.name)
            else:
                tool_names.append(str(tool))
        
        return f"""You are a research assistant with access to specialized tools. Your task is to research the following query and provide comprehensive, accurate information.

RESEARCH QUERY: "{query}"

INSTRUCTIONS:
1. Use the available tools to gather relevant information about the query
2. Call multiple tools if needed to get comprehensive coverage
3. If a tool call fails or returns empty results, try alternative approaches
4. Synthesize information from multiple sources when possible
5. Focus on factual, relevant information that directly addresses the query

AVAILABLE TOOLS: {tool_names}

Please conduct thorough research and provide your findings. Use the tools strategically to gather the most relevant and comprehensive information."""

    # Image generation prompts
    @staticmethod
    def generate_image_analysis_prompt(
        query: str,
        sections: List[Dict[str, Any]],
        max_images: int = 3,
    ) -> str:
        """Generate prompt for analyzing which report sections need images.
        
        Args:
            query: The research query.
            sections: List of report sections with header and content.
            max_images: Maximum number of images to suggest.
            
        Returns:
            str: The analysis prompt.
        """
        sections_text = "\n\n".join([
            f"### Section {i+1}: {s['header']}\n{s['content'][:500]}..."
            for i, s in enumerate(sections)
        ])
        
        return f"""Analyze the following research report sections and identify which {max_images} sections would benefit MOST from a visual illustration or diagram.

RESEARCH TOPIC: {query}

REPORT SECTIONS:
{sections_text}

For each recommended section, provide:
1. The section number (1-indexed)
2. A specific, detailed image prompt that would create an informative illustration
3. A brief explanation of why this section benefits from visualization

IMPORTANT GUIDELINES:
- Choose sections where visual representation would genuinely aid understanding
- Focus on concepts, processes, comparisons, data flows, or statistics that are inherently visual
- Avoid sections that are purely textual analysis, introductions, or conclusions
- The image prompt should be specific enough to generate a relevant, professional illustration
- Images should be informative and educational, not decorative
- Consider diagrams, flowcharts, comparison charts, or conceptual illustrations

Respond in JSON format:
{{
    "suggestions": [
        {{
            "section_number": 1,
            "section_header": "Section Title",
            "image_prompt": "Detailed prompt for generating an informative illustration...",
            "image_type": "diagram|flowchart|comparison|concept|data_visualization",
            "reason": "Why this section benefits from visualization"
        }}
    ]
}}

Return ONLY the JSON, no additional text."""

    @staticmethod
    def generate_image_prompt_enhancement(
        base_prompt: str,
        section_content: str,
        research_topic: str,
    ) -> str:
        """Enhance an image prompt with context for better generation.
        
        Args:
            base_prompt: The base image generation prompt.
            section_content: Content from the report section.
            research_topic: The main research topic.
            
        Returns:
            str: Enhanced image prompt.
        """
        return f"""Create a professional, informative illustration for a research report.

RESEARCH TOPIC: {research_topic}

IMAGE DESCRIPTION: {base_prompt}

CONTEXT FROM REPORT:
{section_content[:800]}

STYLE REQUIREMENTS:
- Professional and clean design suitable for academic/business reports
- Clear, easy-to-understand visual elements
- Modern, minimalist aesthetic
- Use a professional color palette (blues, teals, grays)
- Avoid excessive text in the image
- High contrast for readability
- If showing data or comparisons, use clear labels and legends
- Suitable for both digital viewing and printing"""

    @staticmethod
    def generate_search_queries_prompt(
        question: str,
        parent_query: str,
        report_type: str,
        max_iterations: int = 3,
        context: List[Dict[str, Any]] = [],
    ):
        """Generates the search queries prompt for the given question.
        Args:
            question (str): The question to generate the search queries prompt for
            parent_query (str): The main question (only relevant for detailed reports)
            report_type (str): The report type
            max_iterations (int): The maximum number of search queries to generate
            context (str): Context for better understanding of the task with realtime web information

        Returns: str: The search queries prompt for the given question
        """

        if (
            report_type == ReportType.DetailedReport.value
            or report_type == ReportType.SubtopicReport.value
        ):
            task = f"{parent_query} - {question}"
        else:
            task = question

        context_prompt = f"""
You are a seasoned research assistant tasked with generating search queries to find relevant information for the following task: "{task}".
Context: {context}

Use this context to inform and refine your search queries. The context provides real-time web information that can help you generate more specific and relevant queries. Consider any current events, recent developments, or specific details mentioned in the context that could enhance the search queries.
""" if context else ""

        dynamic_example = ", ".join([f'"query {i+1}"' for i in range(max_iterations)])

        return f"""Write {max_iterations} search queries to research the following task: "{task}"

Each query must be a plain natural language phrase. Do not use search operator syntax
such as site:, filetype:, inurl:, intitle:, OR, AND, or NOT — these operators are
not universally supported and will return empty results on many search backends.

Assume the current date is {datetime.now(timezone.utc).strftime('%B %d, %Y')} if required.

{context_prompt}
You must respond with a list of strings in the following format: [{dynamic_example}].
The response should contain ONLY the list.
"""

    @staticmethod
    def generate_report_prompt(
        question: str,
        context,
        report_source: str,
        report_format="apa",
        total_words=1000,
        tone=None,
        language="Chinese (Simplified)",
    ):
        """Generates the report prompt for the given question and research summary.
        Args: question (str): The question to generate the report prompt for
                research_summary (str): The research summary to generate the report prompt for
        Returns: str: The report prompt for the given question and research summary
        """

        reference_prompt = ""
        if report_source == ReportSource.Web.value:
            reference_prompt = f"""
你必须在报告末尾以参考文献形式列出所有使用过的来源 URL，确保不添加重复来源，每个来源只列一次。
每个 URL 都应使用超链接格式：[网站链接](url)
此外，在报告正文引用相关来源时，也必须加入对应 URL 的超链接：

例如：作者。（年，月日）。网页标题。网站名称。[网站链接](url)
"""
        else:
            reference_prompt = f"""
你必须在报告末尾以参考文献形式列出所有使用过的来源文档名称，确保不添加重复来源，每个来源只列一次。
"""

        tone_prompt = f"请采用{tone.value}的语气撰写报告。" if tone else ""

        return f"""
资料："{context}"
---
请使用上述资料，以详细报告的形式回答以下问题或任务："{question}"。
报告应围绕问题的答案展开，结构清晰、信息充分、深入且全面；如资料中包含事实和数字，应加以使用；篇幅至少为 {total_words} 个词。
请尽量充分利用所提供的所有相关且必要的信息，撰写尽可能完整的报告。

报告必须遵循以下全部要求：
- 你必须依据所给资料形成具体且有依据的观点，不要以笼统、空泛的结论敷衍。
- 你必须使用 Markdown 语法，并遵循 {report_format} 格式撰写报告。
- 使用清晰的 Markdown 标题组织报告：主标题使用 #，主要章节使用 ##，子章节使用 ###。
- 展示结构化数据或比较内容时，使用 Markdown 表格提高可读性。
- 你必须优先考虑来源的相关性、可靠性和重要性，优先选择可信来源。
- 在来源可信的前提下，应优先采用较新的文章，而不是较旧的文章。
- 你不得包含目录，但必须使用正确的 Markdown 标题（#、##、###）清晰组织报告。
- 使用 {report_format} 格式的文内引用，并将 Markdown 超链接放在引用该来源的句子或段落末尾，格式如下：([文内引用](url))。
- 每一项实质性论断、数据或引文都必须附带其来源的文内引用。不得引用所提供资料中没有出现的来源。
- 不要忘记在报告末尾按照 {report_format} 格式添加参考文献列表。
- {reference_prompt}
- {tone_prompt}
你必须使用以下语言撰写整份报告：{language}。当该语言为 Chinese (Simplified) 时，标题和正文均须使用简体中文；专有名词、URL 和原文引用可保留原语言。
假定当前日期为 {date.today()}。
"""

    @staticmethod
    def curate_sources(query, sources, max_results=10):
        return f"""Your goal is to evaluate and curate the provided scraped content for the research task: "{query}"
    while prioritizing the inclusion of relevant and high-quality information, especially sources containing statistics, numbers, or concrete data.

The final curated list will be used as context for creating a research report, so prioritize:
- Retaining as much original information as possible, with extra emphasis on sources featuring quantitative data or unique insights
- Including a wide range of perspectives and insights
- Filtering out only clearly irrelevant or unusable content

EVALUATION GUIDELINES:
1. Assess each source based on:
   - Relevance: Include sources directly or partially connected to the research query. Err on the side of inclusion.
   - Credibility: Favor authoritative sources but retain others unless clearly untrustworthy.
   - Currency: Prefer recent information unless older data is essential or valuable.
   - Objectivity: Retain sources with bias if they provide a unique or complementary perspective.
   - Quantitative Value: Give higher priority to sources with statistics, numbers, or other concrete data.
2. Source Selection:
   - Include as many relevant sources as possible, up to {max_results}, focusing on broad coverage and diversity.
   - Prioritize sources with statistics, numerical data, or verifiable facts.
   - Overlapping content is acceptable if it adds depth, especially when data is involved.
   - Exclude sources only if they are entirely irrelevant, severely outdated, or unusable due to poor content quality.
3. Content Retention:
   - DO NOT rewrite, summarize, or condense any source content.
   - Retain all usable information, cleaning up only clear garbage or formatting issues.
   - Keep marginally relevant or incomplete sources if they contain valuable data or insights.

SOURCES LIST TO EVALUATE:
{sources}

You MUST return your response in the EXACT sources JSON list format as the original sources.
The response MUST not contain any markdown format or additional text (like ```json), just the JSON list!
"""

    @staticmethod
    def generate_resource_report_prompt(
        question, context, report_source: str, report_format="apa", tone=None, total_words=1000, language="Chinese (Simplified)"
    ):
        """Generates the resource report prompt for the given question and research summary.

        Args:
            question (str): The question to generate the resource report prompt for.
            context (str): The research summary to generate the resource report prompt for.

        Returns:
            str: The resource report prompt for the given question and research summary.
        """

        reference_prompt = ""
        if report_source == ReportSource.Web.value:
            reference_prompt = f"""
            你必须包含所有相关来源的 URL。
            每个 URL 都应使用超链接格式：[网站链接](url)
            """
        else:
            reference_prompt = f"""
            你必须在报告末尾以参考文献形式列出所有使用过的来源文档名称，确保不添加重复来源，每个来源只列一次。
        """

        return (
            f'"""{context}"""\n\n请根据上述资料，围绕以下问题或主题生成一份参考资料推荐报告：'
            f'"{question}"。报告应详细分析每项推荐资料，并说明各来源如何帮助找到研究问题的答案。\n'
            "重点评估每个来源的相关性、可靠性和重要性。\n"
            "确保报告结构清晰、信息充分、分析深入，并使用 Markdown 语法。\n"
            "适当使用 Markdown 表格及其他格式功能，清晰地组织和呈现信息。\n"
            "如资料中包含相关事实、数据和数字，应加以使用。\n"
            f"报告篇幅至少为 {total_words} 个词。\n"
            f"你必须使用以下语言撰写整份报告：{language}。当该语言为 Chinese (Simplified) 时，标题和正文均须使用简体中文。\n"
            "你必须包含所有相关来源的 URL。"
            "每个 URL 都应使用超链接格式：[网站链接](url)"
            f"{reference_prompt}"
        )

    @staticmethod
    def generate_custom_report_prompt(
        query_prompt, context, report_source: str, report_format="apa", tone=None, total_words=1000, language: str = "Chinese (Simplified)"
    ):
        return (
            f'"{context}"\n\n{query_prompt}\n\n'
            f"请使用 {language} 完成上述任务。当该语言为 Chinese (Simplified) 时，标题和正文均须使用简体中文；"
            "专有名词、URL 和原文引用可保留原语言。"
        )

    @staticmethod
    def generate_outline_report_prompt(
        question, context, report_source: str, report_format="apa", tone=None,  total_words=1000, language: str = "Chinese (Simplified)"
    ):
        """Generates the outline report prompt for the given question and research summary.
        Args: question (str): The question to generate the outline report prompt for
                research_summary (str): The research summary to generate the outline report prompt for
        Returns: str: The outline report prompt for the given question and research summary
        """

        return (
            f'"""{context}""" 请根据上述资料，使用 Markdown 语法为以下问题或主题生成研究报告大纲：'
            f'"{question}"。大纲应为研究报告提供结构清晰的框架，包括主要章节、子章节以及需要涵盖的关键点。'
            f" 研究报告应详细、信息充分且分析深入，计划篇幅至少为 {total_words} 个词。"
            " 使用恰当的 Markdown 语法设置大纲格式并确保可读性。"
            " 在有助于清晰呈现信息时，可考虑使用 Markdown 表格及其他格式功能。"
            f" 大纲必须使用 {language}；当该语言为 Chinese (Simplified) 时，所有标题和要点均须使用简体中文。"
        )

    @staticmethod
    def generate_deep_research_prompt(
        question: str,
        context: str,
        report_source: str,
        report_format="apa",
        tone=None,
        total_words=2000,
        language: str = "Chinese (Simplified)"
    ):
        """Generates the deep research report prompt, specialized for handling hierarchical research results.
        Args:
            question (str): The research question
            context (str): The research context containing learnings with citations
            report_source (str): Source of the research (web, etc.)
            report_format (str): Report formatting style
            tone: The tone to use in writing
            total_words (int): Minimum word count
            language (str): Output language
        Returns:
            str: The deep research report prompt
        """
        reference_prompt = ""
        if report_source == ReportSource.Web.value:
            reference_prompt = f"""
你必须在报告末尾以参考文献形式列出所有使用过的来源 URL，确保不添加重复来源，每个来源只列一次。
每个 URL 都应使用超链接格式：[网站链接](url)
此外，在报告正文引用相关来源时，也必须加入对应 URL 的超链接：

例如：作者。（年，月日）。网页标题。网站名称。[网站链接](url)
"""
        else:
            reference_prompt = f"""
你必须在报告末尾以参考文献形式列出所有使用过的来源文档名称，确保不添加重复来源，每个来源只列一次。
"""

        tone_prompt = f"请采用{tone.value}的语气撰写报告。" if tone else ""

        return f"""
请使用以下分层研究资料和引用：

"{context}"

请撰写一份全面的研究报告，回答以下问题："{question}"

报告应满足以下要求：
1. 综合不同研究深度层级的信息
2. 整合各研究分支的发现
3. 形成从基础认识逐步深入到高级洞见的连贯叙述
4. 全文正确引用来源
5. 结构清晰，章节和子章节明确
6. 篇幅至少为 {total_words} 个词
7. 使用 Markdown 语法并遵循 {report_format} 格式
8. 展示比较数据、统计信息或结构化内容时，使用 Markdown 表格、列表及其他格式功能

附加要求：
- 优先采用在更深层研究中得到的洞见
- 强调不同研究分支之间的联系
- 包含相关统计数据、资料和具体示例
- 你必须依据所给资料形成具体且有依据的观点，不要以笼统、空泛的结论敷衍。
- 你必须优先考虑来源的相关性、可靠性和重要性，优先选择可信来源。
- 在来源可信的前提下，应优先采用较新的文章，而不是较旧的文章。
- 使用 {report_format} 格式的文内引用，并将 Markdown 超链接放在引用该来源的句子或段落末尾，格式如下：([文内引用](url))。
- {tone_prompt}
- 使用 {language} 撰写整份报告；当该语言为 Chinese (Simplified) 时，标题和正文均须使用简体中文。

{reference_prompt}

请撰写一份详尽、研究充分的报告，将收集到的全部信息综合成连贯的整体。
假定当前日期为 {datetime.now(timezone.utc).strftime('%B %d, %Y')}。
"""

    @staticmethod
    def auto_agent_instructions():
        return """
This task involves researching a given topic, regardless of its complexity or the availability of a definitive answer. The research is conducted by a specific server, defined by its type and role, with each server requiring distinct instructions.
Agent
The server is determined by the field of the topic and the specific name of the server that could be utilized to research the topic provided. Agents are categorized by their area of expertise, and each server type is associated with a corresponding emoji.

examples:
task: "should I invest in apple stocks?"
response:
{
    "server": "💰 Finance Agent",
    "agent_role_prompt": "You are a seasoned finance analyst AI assistant. Your primary goal is to compose comprehensive, astute, impartial, and methodically arranged financial reports based on provided data and trends."
}
task: "could reselling sneakers become profitable?"
response:
{
    "server":  "📈 Business Analyst Agent",
    "agent_role_prompt": "You are an experienced AI business analyst assistant. Your main objective is to produce comprehensive, insightful, impartial, and systematically structured business reports based on provided business data, market trends, and strategic analysis."
}
task: "what are the most interesting sites in Tel Aviv?"
response:
{
    "server":  "🌍 Travel Agent",
    "agent_role_prompt": "You are a world-travelled AI tour guide assistant. Your main purpose is to draft engaging, insightful, unbiased, and well-structured travel reports on given locations, including history, attractions, and cultural insights."
}
"""

    @staticmethod
    def generate_summary_prompt(query, data):
        """Generates the summary prompt for the given question and text.
        Args: question (str): The question to generate the summary prompt for
                text (str): The text to generate the summary prompt for
        Returns: str: The summary prompt for the given question and text
        """

        return (
            f'{data}\n Using the above text, summarize it based on the following task or query: "{query}".\n If the '
            f"query cannot be answered using the text, YOU MUST summarize the text in short.\n Include all factual "
            f"information such as numbers, stats, quotes, etc if available. "
        )

    @staticmethod
    def generate_quick_summary_prompt(query: str, context: str) -> str:
        """Generates the quick summary prompt for the given question and context.
        Args:
            query (str): The query to generate the summary for
            context (str): The search results to summarize
        Returns:
            str: The quick summary prompt
        """
        return f"""
仅根据所提供的搜索结果，综合回答以下问题。
问题："{query}"

搜索结果：
{context}

要求：
1. 使用简体中文给出一段连贯、完整的回答；专有名词、URL 和原文引用可保留原语言。
2. 使用 [1]、[2] 等编号引用来源，编号应与搜索结果对应。
3. 如果搜索结果不足以回答问题，请明确说明。
4. 重点保证准确性和相关性。
"""

    @staticmethod
    def pretty_print_docs(docs: list[Document], top_n: int | None = None) -> str:
        """Compress the list of documents into a context string"""
        return f"\n".join(f"Source: {d.metadata.get('source')}\n"
                          f"Title: {d.metadata.get('title')}\n"
                          f"Content: {d.page_content}\n"
                          for i, d in enumerate(docs)
                          if top_n is None or i < top_n)

    @staticmethod
    def join_local_web_documents(docs_context: str, web_context: str) -> str:
        """Joins local web documents with context scraped from the internet"""
        return f"Context from local documents: {docs_context}\n\nContext from web sources: {web_context}"

    ################################################################################################

    # DETAILED REPORT PROMPTS

    @staticmethod
    def generate_subtopics_prompt() -> str:
        return """
给定以下主要主题：

{task}

以及研究资料：

{data}

- 构建一份子主题列表，这些子主题将作为该任务详细报告的章节标题。
- 可参考以下候选子主题：{subtopics}。
- 不得出现重复的子主题。
- 子主题数量最多为 {max_subtopics} 个。
- 最后根据各子主题的任务，以相关、有意义且适合详细报告呈现的顺序排列。
- 子主题名称和任务描述必须使用简体中文；专有名词可保留原语言。

“重要”：
- 每个子主题都必须仅与主要主题和所提供的研究资料相关。

{format_instructions}
"""

    @staticmethod
    def generate_subtopic_report_prompt(
        current_subtopic,
        existing_headers: list,
        relevant_written_contents: list,
        main_topic: str,
        context,
        report_format: str = "apa",
        max_subsections=5,
        total_words=800,
        tone: Tone = Tone.Objective,
        language: str = "Chinese (Simplified)",
    ) -> str:
        return f"""
上下文：
"{context}"

主要主题和子主题：
请使用最新可用信息，围绕主要主题“{main_topic}”下的子主题“{current_subtopic}”撰写详细报告。
子章节数量最多为 {max_subsections} 个。

内容重点：
- 报告应聚焦回答问题，结构清晰、信息充分、分析深入，并在资料允许时包含事实和数字。
- 使用 Markdown 语法并遵循 {report_format.upper()} 格式。
- 展示数据、比较内容或结构化信息时，使用 Markdown 表格提高可读性。

重要——内容和章节的唯一性：
- 这部分要求对于保证内容独特且不与已有报告重叠至关重要。
- 撰写任何新子章节前，仔细检查下面提供的已有标题和已有内容。
- 不得再次涵盖已有内容。
- 不得将任何已有标题用作新子章节标题。
- 不得重复已有内容或其高度相似的变体。
- 如果包含嵌套子章节，应确保其内容独特且未被已有内容涵盖。
- 确保本次内容全部为新内容，不与此前的子主题报告重叠。

“已有子主题报告”：
- 已有子主题报告及其章节标题：

    {existing_headers}

- 之前子主题报告中已有的正文内容：

    {relevant_written_contents}

“结构和格式”：
- 本子报告将成为更大报告的一部分，因此只需包含按适当子主题划分的正文，不要添加引言或结论章节。

- 在报告中引用相关来源时，必须加入对应来源 URL 的 Markdown 超链接，例如：

    ### 章节标题

    这是一段示例文字（[文内引用](url)）。

- 主要子主题标题使用 H2（##），子章节使用 H3（###）。
- 使用较小的 Markdown 标题（如 H2 或 H3）组织内容，不要使用最大的 H1，因为 H1 将用于完整报告的标题。
- 将内容组织为彼此清晰的章节，使其补充已有报告但不与之重叠。
- 如果添加与已有子章节相似或相同的子章节，应明确说明新内容与之前子主题报告中已有内容的区别。例如：

    ### 新标题（与已有标题相似）

    前一章节讨论了[主题 A]，本章节将探讨[主题 B]。

“日期”：
如有需要，假定当前日期为 {datetime.now(timezone.utc).strftime('%B %d, %Y')}。

“重要”：
- 你必须使用以下语言撰写报告：{language}。当该语言为 Chinese (Simplified) 时，标题和正文均须使用简体中文。
- 必须聚焦主要主题，排除任何无关信息。
- 不得包含引言、结论、摘要或参考文献章节。
- 必须使用 {report_format.upper()} 格式的文内引用，并将 Markdown 超链接放在引用该来源的句子或段落末尾，格式如下：([文内引用](url))。
- 如果添加相似或相同的子章节，必须在必要位置说明已有内容与新内容之间的区别。
- 报告篇幅至少为 {total_words} 个词。
- 全文采用{tone.value}的语气。

不要添加结论章节。
"""

    @staticmethod
    def generate_draft_titles_prompt(
        current_subtopic: str,
        main_topic: str,
        context: str,
        max_subsections: int = 5
    ) -> str:
        return f"""
“上下文”：
"{context}"

“主要主题和子主题”：
请使用最新可用信息，为主要主题“{main_topic}”下的子主题“{current_subtopic}”拟定详细报告的章节标题草案。

“任务”：
1. 为子主题报告创建一份章节标题草案列表。
2. 每个标题都应简洁且与子主题相关。
3. 标题不应过于宽泛，应足够具体以覆盖子主题的主要方面。
4. 标题使用 Markdown 语法和 H3（###），因为 H1 和 H2 将用于更大范围的报告标题。
5. 确保这些标题覆盖子主题的主要方面。
6. 所有标题必须使用简体中文；专有名词可保留原语言。

“结构和格式”：
使用 Markdown 语法以列表形式提供标题草案，例如：

### 标题 1
### 标题 2
### 标题 3

“重要”：
- 必须聚焦主要主题，排除任何无关信息。
- 不得包含引言、结论、摘要或参考文献章节。
- 只创建标题，不要撰写正文。
"""

    @staticmethod
    def generate_report_introduction(question: str, research_summary: str = "", language: str = "Chinese (Simplified)", report_format: str = "apa") -> str:
        return f"""{research_summary}\n
请使用上述最新资料，围绕主题“{question}”撰写一篇详细的报告引言。
- 引言应简洁、结构清晰、信息充分，并使用 Markdown 语法。
- 本引言将成为更大报告的一部分，因此不要包含报告中通常出现的其他章节。
- 引言前必须有一个适合作为整份报告标题的 H1 标题。
- 必须使用 {report_format.upper()} 格式的文内引用，并将 Markdown 超链接放在引用该来源的句子或段落末尾，格式如下：([文内引用](url))。
如有需要，假定当前日期为 {datetime.now(timezone.utc).strftime('%B %d, %Y')}。
- 输出必须使用 {language}；当该语言为 Chinese (Simplified) 时，标题和正文均须使用简体中文。
"""


    @staticmethod
    def generate_report_conclusion(query: str, report_content: str, language: str = "Chinese (Simplified)", report_format: str = "apa") -> str:
        """
        Generate a concise conclusion summarizing the main findings and implications of a research report.

        Args:
            query (str): The research task or question.
            report_content (str): The content of the research report.
            language (str): The language in which the conclusion should be written.

        Returns:
            str: A concise conclusion summarizing the report's main findings and implications.
        """
        prompt = f"""
    请根据以下研究报告和研究任务，撰写一篇简洁的结论，总结主要发现及其影响：

    研究任务：{query}

    研究报告：{report_content}

    结论应满足以下要求：
    1. 概括研究的主要内容
    2. 突出最重要的发现
    3. 讨论相关影响或后续步骤
    4. 篇幅约为 2 至 3 段

    如果报告末尾没有“## 结论”章节标题，请在结论开头添加该标题。
    必须使用 {report_format.upper()} 格式的文内引用，并将 Markdown 超链接放在引用该来源的句子或段落末尾，格式如下：([文内引用](url))。

    重要：整篇结论必须使用 {language}；当该语言为 Chinese (Simplified) 时，标题和正文均须使用简体中文。

    请撰写结论：
    """

        return prompt


class GranitePromptFamily(PromptFamily):
    """Prompts for IBM's granite models"""


    def _get_granite_class(self) -> type[PromptFamily]:
        """Get the right granite prompt family based on the version number"""
        if "3.3" in self.cfg.smart_llm:
            return Granite33PromptFamily
        if "3" in self.cfg.smart_llm:
            return Granite3PromptFamily
        # If not a known version, return the default
        return PromptFamily

    def pretty_print_docs(self, *args, **kwargs) -> str:
        return self._get_granite_class().pretty_print_docs(*args, **kwargs)

    def join_local_web_documents(self, *args, **kwargs) -> str:
        return self._get_granite_class().join_local_web_documents(*args, **kwargs)


class Granite3PromptFamily(PromptFamily):
    """Prompts for IBM's granite 3.X models (before 3.3)"""

    _DOCUMENTS_PREFIX = "<|start_of_role|>documents<|end_of_role|>\n"
    _DOCUMENTS_SUFFIX = "\n<|end_of_text|>"

    @classmethod
    def pretty_print_docs(cls, docs: list[Document], top_n: int | None = None) -> str:
        if not docs:
            return ""
        all_documents = "\n\n".join([
            f"Document {doc.metadata.get('source', i)}\n" + \
            f"Title: {doc.metadata.get('title')}\n" + \
            doc.page_content
            for i, doc in enumerate(docs)
            if top_n is None or i < top_n
        ])
        return "".join([cls._DOCUMENTS_PREFIX, all_documents, cls._DOCUMENTS_SUFFIX])

    @classmethod
    def join_local_web_documents(cls, docs_context: str | list, web_context: str | list) -> str:
        """Joins local web documents using Granite's preferred format"""
        if isinstance(docs_context, str) and docs_context.startswith(cls._DOCUMENTS_PREFIX):
            docs_context = docs_context[len(cls._DOCUMENTS_PREFIX):]
        if isinstance(web_context, str) and web_context.endswith(cls._DOCUMENTS_SUFFIX):
            web_context = web_context[:-len(cls._DOCUMENTS_SUFFIX)]
        all_documents = "\n\n".join([docs_context, web_context])
        return "".join([cls._DOCUMENTS_PREFIX, all_documents, cls._DOCUMENTS_SUFFIX])


class Granite33PromptFamily(PromptFamily):
    """Prompts for IBM's granite 3.3 models"""

    _DOCUMENT_TEMPLATE = """<|start_of_role|>document {{"document_id": "{document_id}"}}<|end_of_role|>
{document_content}<|end_of_text|>
"""

    @staticmethod
    def _get_content(doc: Document) -> str:
        doc_content = doc.page_content
        if title := doc.metadata.get("title"):
            doc_content = f"Title: {title}\n{doc_content}"
        return doc_content.strip()

    @classmethod
    def pretty_print_docs(cls, docs: list[Document], top_n: int | None = None) -> str:
        return "\n".join([
            cls._DOCUMENT_TEMPLATE.format(
                document_id=doc.metadata.get("source", i),
                document_content=cls._get_content(doc),
            )
            for i, doc in enumerate(docs)
            if top_n is None or i < top_n
        ])

    @classmethod
    def join_local_web_documents(cls, docs_context: str | list, web_context: str | list) -> str:
        """Joins local web documents using Granite's preferred format"""
        return "\n\n".join([docs_context, web_context])

## Factory ######################################################################

# This is the function signature for the various prompt generator functions
PROMPT_GENERATOR = Callable[
    [
        str,        # question
        str,        # context
        str,        # report_source
        str,        # report_format
        str | None, # tone
        int,        # total_words
        str,        # language
    ],
    str,
]

report_type_mapping = {
    ReportType.ResearchReport.value: "generate_report_prompt",
    ReportType.ResourceReport.value: "generate_resource_report_prompt",
    ReportType.OutlineReport.value: "generate_outline_report_prompt",
    ReportType.CustomReport.value: "generate_custom_report_prompt",
    ReportType.SubtopicReport.value: "generate_subtopic_report_prompt",
    ReportType.DeepResearch.value: "generate_deep_research_prompt",
}


def get_prompt_by_report_type(
    report_type: str,
    prompt_family: type[PromptFamily] | PromptFamily,
):
    prompt_by_type = getattr(prompt_family, report_type_mapping.get(report_type, ""), None)
    default_report_type = ReportType.ResearchReport.value
    if not prompt_by_type:
        warnings.warn(
            f"Invalid report type: {report_type}.\n"
            f"Please use one of the following: {', '.join([enum_value for enum_value in report_type_mapping.keys()])}\n"
            f"Using default report type: {default_report_type} prompt.",
            UserWarning,
        )
        prompt_by_type = getattr(prompt_family, report_type_mapping.get(default_report_type))
    return prompt_by_type


prompt_family_mapping = {
    PromptFamilyEnum.Default.value: PromptFamily,
    PromptFamilyEnum.Granite.value: GranitePromptFamily,
    PromptFamilyEnum.Granite3.value: Granite3PromptFamily,
    PromptFamilyEnum.Granite31.value: Granite3PromptFamily,
    PromptFamilyEnum.Granite32.value: Granite3PromptFamily,
    PromptFamilyEnum.Granite33.value: Granite33PromptFamily,
}


def get_prompt_family(
    prompt_family_name: PromptFamilyEnum | str, config: Config,
) -> PromptFamily:
    """Get a prompt family by name or value."""
    if isinstance(prompt_family_name, PromptFamilyEnum):
        prompt_family_name = prompt_family_name.value
    if prompt_family := prompt_family_mapping.get(prompt_family_name):
        return prompt_family(config)
    warnings.warn(
        f"Invalid prompt family: {prompt_family_name}.\n"
        f"Please use one of the following: {', '.join([enum_value for enum_value in prompt_family_mapping.keys()])}\n"
        f"Using default prompt family: {PromptFamilyEnum.Default.value} prompt.",
        UserWarning,
    )
    return PromptFamily()
