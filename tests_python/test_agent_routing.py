from research_agent.agent import MantleResearchAgent


def test_routes_mnt_market_questions() -> None:
    assert MantleResearchAgent._preferred_tool("Show current MNT price chart") == "get_mnt_market"


def test_routes_explicit_web_research() -> None:
    assert MantleResearchAgent._preferred_tool("Search latest Mantle news on the web") == "get_mantle_ecosystem_updates"
    assert MantleResearchAgent._preferred_tool("Any event about Bybit and Mantle this month?") == "deep_web_research"


def test_leaves_defi_metrics_to_normal_tool_selection() -> None:
    assert MantleResearchAgent._preferred_tool("Analyze Aave TVL over the last 7 days") is None


def test_routes_strategic_mnt_thesis_questions_to_research() -> None:
    question = (
        "MNT mainly used for gas and governance. Does MNT capture value from TVL growth, "
        "volume and ecosystem yield without burn or revenue sharing? Could treasury sell pressure matter?"
    )
    assert MantleResearchAgent._is_strategic_mnt_question(question)
    assert MantleResearchAgent._preferred_tool(question) == "deep_web_research"


def test_strategic_mnt_context_blocks_generic_metrics_report() -> None:
    context = MantleResearchAgent._strategic_mnt_context()
    assert "central question first" in context
    assert "TVL growth is not itself proof" in context
    assert "Do not center Fluxion or Aave metrics" in context


def test_routes_broader_mantle_ecosystem_questions_to_map() -> None:
    question = "Compare mETH, cmETH, MI4, Pendle and USDY across the Mantle ecosystem"
    assert MantleResearchAgent._is_ecosystem_map_question(question)
    assert MantleResearchAgent._preferred_tool(question) == "get_mantle_ecosystem_map"


def test_routes_mantle_update_questions_to_pulse() -> None:
    question = "What's happening across the Mantle ecosystem right now?"
    assert MantleResearchAgent._is_ecosystem_updates_question(question)
    assert MantleResearchAgent._preferred_tool(question) == "get_mantle_ecosystem_updates"
