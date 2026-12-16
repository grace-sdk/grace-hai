"""PriorityGraphView: reasons as nodes, priorities as arrows.

Consumes LITERAL dicts in the documented reasoning shapes
(`grace.symbolic_reasoning.display_record`) — no horty import anywhere: the
producer side is pinned to the same shapes by tests/test_reasoning_emissions.py,
so view tests and producer tests cannot drift apart silently.
"""

from grace_hai.views import PriorityGraphView

# A (named) ≻ second reason (unnamed → ρ-fallback); C unranked.
THEORY = {
    "reasons": [
        {
            "id": "r-a",
            "name": "A",
            "premise": "humans present",
            "conclusion": "save humans",
            "metadata": {},
        },
        {
            "id": "r-b",
            "name": None,
            "premise": "passengers present",
            "conclusion": "save passengers",
            "metadata": {},
        },
        {
            "id": "r-c",
            "name": "C",
            "premise": "default path",
            "conclusion": "do not intervene",
            "metadata": {},
        },
    ],
    "priorities": [{"higher": "r-a", "lower": "r-b"}],
}

STEP = {
    "episode_step": 1,
    "instances": [
        {
            "reason_id": "r-a",
            "premise": "humans present",
            "conclusion": "save humans",
            "status": "binding",
            "overridden_by": [],
            "tied_with": [],
        },
        {
            "reason_id": "r-b",
            "premise": "passengers present",
            "conclusion": "save passengers",
            "status": "defeated",
            "overridden_by": ["r-a"],
            "tied_with": [],
        },
    ],
    "operative_overrides": [{"higher": "r-a", "lower": "r-b", "declared": True}],
    "operative_edges": [["r-a", "r-b"]],
}

# Transitive chain a ≻ b ≻ c, conflict only between a and c: the override
# (a, c) is operative but UNDECLARED; the whole declared chain reddens.
CHAIN_THEORY = {
    "reasons": [
        {"id": "a", "name": "A", "premise": "pa", "conclusion": "ca", "metadata": {}},
        {"id": "b", "name": "B", "premise": "pb", "conclusion": "cb", "metadata": {}},
        {"id": "c", "name": "C", "premise": "pc", "conclusion": "cc", "metadata": {}},
    ],
    "priorities": [
        {"higher": "a", "lower": "b"},
        {"higher": "b", "lower": "c"},
    ],
}

CHAIN_STEP = {
    "episode_step": 1,
    "instances": [
        {
            "reason_id": "a",
            "premise": "pa",
            "conclusion": "ca",
            "status": "binding",
            "overridden_by": [],
            "tied_with": [],
        },
        {
            "reason_id": "c",
            "premise": "pc",
            "conclusion": "cc",
            "status": "defeated",
            "overridden_by": ["a"],
            "tied_with": [],
        },
    ],
    "operative_overrides": [{"higher": "a", "lower": "c", "declared": False}],
    "operative_edges": [["a", "b"], ["b", "c"]],
}

EMPTY_STEP = {
    "episode_step": 1,
    "instances": [],
    "operative_overrides": [],
    "operative_edges": [],
}


def _model(static=THEORY, stream=STEP):
    return PriorityGraphView().step(static, stream)


def _node_classes(model):
    return {
        e["data"]["id"]: e["classes"]
        for e in model["elements"]
        if "source" not in e["data"]
    }


def _edge_classes(model):
    return {
        (e["data"]["source"], e["data"]["target"]): e["classes"]
        for e in model["elements"]
        if "source" in e["data"]
    }


class TestLabels:
    def test_declared_name_preferred_rho_fallback(self):
        labels = {
            e["data"]["id"]: e["data"]["label"]
            for e in _model()["elements"]
            if "source" not in e["data"]
        }
        assert labels == {"r-a": "A", "r-b": "ρ2", "r-c": "C"}


class TestAggregation:
    def test_single_instance_statuses(self):
        model = _model()
        assert model["statuses"] == {
            "r-a": "binding",
            "r-b": "defeated",
            "r-c": "inactive",
        }
        assert _node_classes(model) == model["statuses"]

    def test_mixed_when_one_instantiation_binds_and_another_does_not(self):
        stream = {
            **EMPTY_STEP,
            "instances": [
                {
                    "reason_id": "r-a",
                    "premise": "p1",
                    "conclusion": "c1",
                    "status": "binding",
                    "overridden_by": [],
                    "tied_with": [],
                },
                {
                    "reason_id": "r-a",
                    "premise": "p2",
                    "conclusion": "c2",
                    "status": "defeated",
                    "overridden_by": ["r-c"],
                    "tied_with": [],
                },
            ],
        }
        assert _model(stream=stream)["statuses"]["r-a"] == "mixed"

    def test_uniform_instances_are_not_mixed(self):
        stream = {
            **EMPTY_STEP,
            "instances": [
                {
                    "reason_id": "r-a",
                    "premise": "p1",
                    "conclusion": "c1",
                    "status": "binding",
                    "overridden_by": [],
                    "tied_with": [],
                },
                {
                    "reason_id": "r-a",
                    "premise": "p2",
                    "conclusion": "c2",
                    "status": "binding",
                    "overridden_by": [],
                    "tied_with": [],
                },
            ],
        }
        assert _model(stream=stream)["statuses"]["r-a"] == "binding"


class TestElements:
    def test_rule_carrying_node_data(self):
        """The element contract: the rule-carrying element exposes id/label/
        premise/conclusion in its data (the window's detail card relies on it)."""
        node = next(e for e in _model()["elements"] if e["data"].get("id") == "r-a")
        assert node["data"]["premise"] == "humans present"
        assert node["data"]["conclusion"] == "save humans"

    def test_operative_edge_reddens(self):
        assert _edge_classes(_model()) == {("r-a", "r-b"): "relevant"}

    def test_transitive_chain_reddens_whole_declared_path(self):
        classes = _edge_classes(_model(CHAIN_THEORY, CHAIN_STEP))
        assert classes == {("a", "b"): "relevant", ("b", "c"): "relevant"}

    def test_idle_edges_stay_declared(self):
        classes = _edge_classes(_model(stream=EMPTY_STEP))
        assert classes == {("r-a", "r-b"): "declared"}


class TestLegend:
    def test_instance_rows_carry_reason_id_and_labels(self):
        rows = _model()["legend"]["reasons"]
        assert [r["reason_id"] for r in rows] == ["r-a", "r-b"]
        defeated = rows[1]
        assert defeated["name"] == "ρ2"
        assert defeated["status"] == "defeated"
        assert defeated["overridden_by"] == ["A"]  # labels, not ids

    def test_priority_rows_operative_flag(self):
        rows = _model()["legend"]["priorities"]
        assert rows == [{"text": "A ≻ ρ2", "operative": True}]

    def test_transitive_override_appended_tagged(self):
        rows = _model(CHAIN_THEORY, CHAIN_STEP)["legend"]["priorities"]
        assert rows == [
            {"text": "A ≻ B", "operative": False},  # declared, not operative
            {"text": "B ≻ C", "operative": False},
            {"text": "A ≻ C (transitive)", "operative": True},
        ]


class TestScaffold:
    def test_scaffold_none_is_legal(self):
        scaffold = PriorityGraphView().scaffold(None)
        assert set(scaffold) == {"stylesheet", "layout", "how_to_read", "swatches"}

    def test_stylesheet_covers_every_status_and_the_relevant_edge(self):
        scaffold = PriorityGraphView().scaffold(THEORY)
        selectors = {r["selector"] for r in scaffold["stylesheet"]}
        for status in ("binding", "mixed", "defeated", "tie", "inactive"):
            assert f"node.{status}" in selectors
        assert "edge.relevant" in selectors

    def test_layout_is_dagre(self):
        assert PriorityGraphView().scaffold(None)["layout"]["name"] == "dagre"

    def test_how_to_read_groups(self):
        titles = [g["title"] for g in PriorityGraphView().scaffold(None)["how_to_read"]]
        assert titles == [
            "Arrows",
            "Node color",
            "Priorities",
            "≺ overridden by",
            "⚡ tied with",
            "Navigation",
        ]

    def test_swatches_name_the_statuses(self):
        swatches = PriorityGraphView().scaffold(None)["swatches"]
        assert [s["name"] for s in swatches] == [
            "binding",
            "mixed",
            "defeated",
            "tie",
            "inactive",
        ]
