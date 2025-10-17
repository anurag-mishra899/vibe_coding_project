from __future__ import annotations

from typing import Literal

from langchain_core.tools import BaseTool, tool
from langfuse import observe
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.types import Command, Send

from .clients import create_embeddings, create_llm
from .config import Settings
from .models import (
    Conclusion,
    FinishPresentation,
    FinishResearch,
    Introduction,
    PresentationState,
    PresentationStateOutput,
    Slide,
    SlideOutputState,
    SlideState,
    Slides,
)
from .powerpoint import PowerPointGenerator
from .prompts import RESEARCH_INSTRUCTIONS, SUPERVISOR_INSTRUCTIONS
from .search import TavilySearchService, make_tavily_search_tool


def build_workflow(settings: Settings):
    """
    Build the LangGraph workflow for the deep researcher system.

    The workflow is composed of a supervisor agent that orchestrates
    slide creation and a pool of research agents responsible for
    writing individual slides.
    """

    llm = create_llm(settings.azure)
    embeddings = create_embeddings(settings.azure)

    search_service = TavilySearchService(embeddings=embeddings)
    search_tool = make_tavily_search_tool(search_service)
    search_tool.metadata = {**(search_tool.metadata or {}), "type": "search"}

    ppt_generator = PowerPointGenerator(template_path=settings.ppt_template_path)

    @observe()
    async def get_research_tools() -> list[BaseTool]:
        tools: list[BaseTool] = [tool(Slide), tool(FinishResearch)]
        tools.append(search_tool)
        return tools

    @observe()
    async def get_supervisor_tools() -> list[BaseTool]:
        tools: list[BaseTool] = [
            tool(Slides),
            tool(Introduction),
            tool(Conclusion),
            tool(FinishPresentation),
        ]
        tools.append(search_tool)
        return tools

    @observe()
    async def research_agent(state: SlideState):
        research_tools = await get_research_tools()
        system_prompt = RESEARCH_INSTRUCTIONS.format(
            topic=state["topic"],
            section_description=state["slide"],
            number_of_queries=1,
            today=_get_today_str(),
        )

        messages = state.get("messages", [])
        if not messages:
            messages = [
                {
                    "role": "user",
                    "content": f"Please research and write the slide: {state['slide']}",
                }
            ]

        llm_with_tools = llm.bind_tools(
            research_tools,
            parallel_tool_calls=False,
            tool_choice="any",
        )

        response = await llm_with_tools.ainvoke(
            [{"role": "system", "content": system_prompt}] + messages
        )
        return {"messages": [response]}

    @observe()
    async def research_agent_tools(state: SlideState):
        research_tools = await get_research_tools()
        tools_by_name = {tool_item.name: tool_item for tool_item in research_tools}
        search_tool_names = {
            tool_item.name
            for tool_item in research_tools
            if tool_item.metadata and tool_item.metadata.get("type") == "search"
        }

        result_messages = []
        completed_slide = None
        source_str = ""

        for tool_call in state["messages"][-1].tool_calls:
            current_tool = tools_by_name[tool_call["name"]]
            try:
                observation = await current_tool.ainvoke(tool_call["args"])
            except NotImplementedError:
                observation = current_tool.invoke(tool_call["args"])

            result_messages.append(
                {
                    "role": "tool",
                    "content": observation,
                    "name": tool_call["name"],
                    "tool_call_id": tool_call["id"],
                }
            )

            if tool_call["name"] == "Slide":
                completed_slide = observation
            elif tool_call["name"] in search_tool_names:
                source_str += observation

        state_update: dict = {"messages": result_messages}
        if completed_slide:
            state_update["completed_slides"] = [completed_slide]
        if source_str:
            state_update["source_str"] = source_str

        return state_update

    @observe()
    async def supervisor(state: PresentationState):
        if "topic" in state:
            topic = state["topic"]
        else:
            topic = state["messages"][0].content

        messages = state["messages"]

        if state.get("completed_slides") and not state.get("final_presentation"):
            slides_summary = "\n\n".join(
                slide.content for slide in state["completed_slides"]
            )
            messages = messages + [
                {
                    "role": "user",
                    "content": (
                        "Research is complete. Now write the introduction and conclusion "
                        f"slides for the powerpoint presentation. Here are the completed "
                        f"main body slides: \n\n{slides_summary}"
                    ),
                }
            ]

        supervisor_tools = await get_supervisor_tools()
        llm_with_tools = llm.bind_tools(
            supervisor_tools,
            parallel_tool_calls=False,
            tool_choice="any",
        )

        system_prompt = SUPERVISOR_INSTRUCTIONS.format(today=_get_today_str())
        response = await llm_with_tools.ainvoke(
            [{"role": "system", "content": system_prompt}] + messages
        )

        return {"messages": [response], "topic": topic}

    @observe()
    async def supervisor_tools(state: PresentationState) -> Command[
        Literal["supervisor", "research_team", "__end__"]
    ]:
        supervisor_tools_list = await get_supervisor_tools()
        tools_by_name = {tool_item.name: tool_item for tool_item in supervisor_tools_list}
        search_tool_names = {
            tool_item.name
            for tool_item in supervisor_tools_list
            if tool_item.metadata and tool_item.metadata.get("type") == "search"
        }

        result_messages = []
        slide_titles: list[str] = []
        intro_content = None
        conclusion_content = None
        source_str = ""

        for tool_call in state["messages"][-1].tool_calls:
            current_tool = tools_by_name[tool_call["name"]]
            try:
                observation = await current_tool.ainvoke(tool_call["args"])
            except NotImplementedError:
                observation = current_tool.invoke(tool_call["args"])

            result_messages.append(
                {
                    "role": "tool",
                    "content": observation,
                    "name": tool_call["name"],
                    "tool_call_id": tool_call["id"],
                }
            )

            match tool_call["name"]:
                case "Question":
                    question_obj = observation
                    result_messages.append(
                        {"role": "assistant", "content": question_obj.question}
                    )
                    return Command(goto=END, update={"messages": result_messages})
                case "Slides":
                    slide_titles = observation.slides
                case "Introduction":
                    intro_content = observation.content
                case "Conclusion":
                    conclusion_content = observation.content
                case _ if tool_call["name"] in search_tool_names:
                    source_str += observation

        if slide_titles:
            topic = state["topic"]
            send_payload = [
                Send("research_team", {"slide": title, "topic": topic})
                for title in slide_titles
            ]
            return Command(
                goto=send_payload,
                update={"messages": result_messages},
            )

        state_update: dict = {"messages": result_messages}

        if intro_content:
            state_update["final_presentation"] = intro_content
            result_messages.append(
                {
                    "role": "user",
                    "content": "Introduction written. Now write a conclusion slide.",
                }
            )
        elif conclusion_content:
            intro = state.get("final_presentation", "")
            slide_bodies = "\n\n".join(
                slide.content for slide in state.get("completed_slides", [])
            )
            complete_report = f"{intro}\n\n{slide_bodies}\n\n{conclusion_content}"

            ppt_generator.generate(
                slides=state.get("completed_slides", []),
                intro=intro,
                conclusion=conclusion_content,
                output_path=settings.ppt_output_path,
            )

            result_messages.append(
                {
                    "role": "user",
                    "content": (
                        "Powerpoint Presentation is now complete with introduction, "
                        "body slides, and conclusion."
                    ),
                }
            )
            state_update.update(
                {
                    "final_presentation": complete_report,
                    "slides": state.get("completed_slides", []),
                    "Introduction": intro,
                    "Conclusion": conclusion_content,
                }
            )

        if source_str:
            state_update["source_str"] = source_str

        return Command(goto="supervisor", update=state_update)

    @observe()
    async def research_agent_should_continue(state: SlideState) -> str:
        last_message = state["messages"][-1]
        if (
            last_message.tool_calls
            and last_message.tool_calls[0]["name"] == "FinishResearch"
        ):
            return END
        return "research_agent_tools"

    @observe()
    async def supervisor_should_continue(state: PresentationState) -> str:
        last_message = state["messages"][-1]
        if not last_message.tool_calls or (
            len(last_message.tool_calls) == 1
            and last_message.tool_calls[0]["name"] == "FinishPresentation"
        ):
            return END
        return "supervisor_tools"

    research_builder = StateGraph(SlideState, output=SlideOutputState)
    research_builder.add_node("research_agent", research_agent)
    research_builder.add_node("research_agent_tools", research_agent_tools)
    research_builder.add_edge(START, "research_agent")
    research_builder.add_conditional_edges(
        "research_agent", research_agent_should_continue, ["research_agent_tools", END]
    )
    research_builder.add_edge("research_agent_tools", "research_agent")

    supervisor_builder = StateGraph(
        PresentationState, input=MessagesState, output=PresentationStateOutput
    )
    supervisor_builder.add_node("supervisor", supervisor)
    supervisor_builder.add_node("supervisor_tools", supervisor_tools)
    supervisor_builder.add_node("research_team", research_builder.compile())
    supervisor_builder.add_edge(START, "supervisor")
    supervisor_builder.add_conditional_edges(
        "supervisor", supervisor_should_continue, ["supervisor_tools", END]
    )
    supervisor_builder.add_edge("research_team", "supervisor")

    return supervisor_builder.compile()


def _get_today_str() -> str:
    """Return the current date in a friendly string format."""
    import datetime

    now = datetime.datetime.now()
    return now.strftime("%a %b %d, %Y").replace(" 0", " ")


__all__ = ["build_workflow"]
