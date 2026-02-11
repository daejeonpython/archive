"""
LangGraph workflow definition
"""
from langgraph.graph import StateGraph, END
from .models import WFState
from .nodes import (
    n_extract_doctor,
    n_extract_clinical_info_llm,
    n_has_diagnosis,
    n_save_general_visit,
    n_is_existing,
    n_create_thread,
    n_load_thread,
    n_has_doctor_guideline,
    n_summarize_doctor,
    n_tavily_search,
    n_tavily_to_guidelines_llm,
    n_safety_check,
    n_save_thread_note,
    n_create_reminders,
    n_detect_closure_llm,
    n_close_thread,
    n_finalize,
)


# Branch functions
def br_has_diagnosis(s: WFState) -> str:
    """진단 유무에 따른 분기"""
    return "diag_yes" if s.get("has_diagnosis") else "diag_no"


def br_existing(s: WFState) -> str:
    """기존 스레드 유무에 따른 분기"""
    return "load" if s.get("is_existing") else "create"


def br_has_guideline(s: WFState) -> str:
    """의사 지침 유무에 따른 분기"""
    return "guideline_yes" if s.get("has_guideline") else "guideline_no"


def br_should_close(s: WFState) -> str:
    """스레드 종료 여부에 따른 분기"""
    return "close" if s.get("should_close") else "keep"


def build_graph(llm, tavily):
    """
    Build and compile the LangGraph workflow

    Args:
        llm: Language model instance
        tavily: Tavily search instance

    Returns:
        Compiled graph ready for execution
    """
    g = StateGraph(WFState)

    # Add all nodes (with LLM/Tavily injection via lambda)
    g.add_node("extract_doctor", lambda s: n_extract_doctor(s, llm))
    g.add_node("extract_clinical", lambda s: n_extract_clinical_info_llm(s, llm))
    g.add_node("has_diagnosis", lambda s: n_has_diagnosis(s, llm))
    g.add_node("save_general_visit", lambda s: n_save_general_visit(s, llm))

    g.add_node("is_existing", lambda s: n_is_existing(s, llm))
    g.add_node("create_thread", lambda s: n_create_thread(s, llm))
    g.add_node("load_thread", lambda s: n_load_thread(s, llm))

    g.add_node("has_guideline", lambda s: n_has_doctor_guideline(s, llm))
    g.add_node("summarize", lambda s: n_summarize_doctor(s, llm))
    g.add_node("tavily_search", lambda s: n_tavily_search(s, llm, tavily))
    g.add_node("tavily_to_guidelines", lambda s: n_tavily_to_guidelines_llm(s, llm))

    g.add_node("safety", lambda s: n_safety_check(s, llm))
    g.add_node("save_note", lambda s: n_save_thread_note(s, llm))
    g.add_node("reminders", lambda s: n_create_reminders(s, llm))
    g.add_node("detect_closure", lambda s: n_detect_closure_llm(s, llm))
    g.add_node("close_thread", lambda s: n_close_thread(s, llm))

    g.add_node("finalize", lambda s: n_finalize(s, llm))

    # Define edges
    g.set_entry_point("extract_doctor")
    g.add_edge("extract_doctor", "extract_clinical")
    g.add_edge("extract_clinical", "has_diagnosis")

    g.add_conditional_edges("has_diagnosis", br_has_diagnosis, {
        "diag_no": "save_general_visit",
        "diag_yes": "is_existing",
    })
    g.add_edge("save_general_visit", "finalize")

    g.add_conditional_edges("is_existing", br_existing, {
        "create": "create_thread",
        "load": "load_thread",
    })
    g.add_edge("create_thread", "has_guideline")
    g.add_edge("load_thread", "has_guideline")

    g.add_conditional_edges("has_guideline", br_has_guideline, {
        "guideline_yes": "safety",
        "guideline_no": "summarize",
    })
    g.add_edge("summarize", "tavily_search")
    g.add_edge("tavily_search", "tavily_to_guidelines")
    g.add_edge("tavily_to_guidelines", "safety")

    g.add_edge("safety", "save_note")
    g.add_edge("save_note", "reminders")
    g.add_edge("reminders", "detect_closure")

    g.add_conditional_edges("detect_closure", br_should_close, {
        "close": "close_thread",
        "keep": "finalize",
    })
    g.add_edge("close_thread", "finalize")
    g.add_edge("finalize", END)

    return g.compile()
