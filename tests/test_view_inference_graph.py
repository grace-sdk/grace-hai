"""InferenceGraphView: propositions as nodes, δ-tagged reason arrows.

Consumes LITERAL dicts in the documented reasoning shapes
(`grace.symbolic_reasoning.display_record`) — no horty import anywhere: the
producer side is pinned to the same shapes by tests/test_reasoning_emissions.py.
"""

from grace_hai.views import InferenceGraphView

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

# Chained reasons: ca is r1's conclusion AND r2's premise — it must stay on
# the premise (bottom) row.
CHAIN_THEORY = {
    "reasons": [
        {"id": "r1", "name": None, "premise": "pa", "conclusion": "ca", "metadata": {}},
        {"id": "r2", "name": None, "premise": "ca", "conclusion": "cb", "metadata": {}},
    ],
    "priorities": [],
}

EMPTY_STEP = {
    "episode_step": 1,
    "instances": [],
    "operative_overrides": [],
    "operative_edges": [],
}


def _model(static=THEORY, stream=STEP):
    return InferenceGraphView().step(static, stream)


def _nodes(model):
    return {e["data"]["id"]: e for e in model["elements"] if "source" not in e["data"]}


def _edges(model):
    return {e["data"]["id"]: e for e in model["elements"] if "source" in e["data"]}


class TestLabelsAndAggregation:
    def test_delta_labels_ignore_declared_names(self):
        edges = _edges(_model())
        assert edges["r-a"]["data"]["label"] == "δ1"
        assert edges["r-b"]["data"]["label"] == "δ2"

    def test_statuses_and_marks(self):
        model = _model()
        assert model["statuses"] == {"r-a": "binding", "r-b": "defeated"}
        edges = _edges(model)
        assert edges["r-a"]["classes"] == "reason binding"
        assert edges["r-a"]["data"]["display"] == "δ1"  # no mark
        assert edges["r-b"]["classes"] == "reason defeated"
        assert edges["r-b"]["data"]["display"] == "δ2 ✕"  # loss is marked

    def test_no_mixed_one_binding_instantiation_suffices(self):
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
                    "overridden_by": ["r-b"],
                    "tied_with": [],
                },
            ],
        }
        assert _model(stream=stream)["statuses"]["r-a"] == "binding"

    def test_untriggered_reason_is_inactive(self):
        assert _model(stream=EMPTY_STEP)["statuses"] == {
            "r-a": "inactive",
            "r-b": "inactive",
        }


class TestPropositions:
    def test_one_node_per_proposition(self):
        assert set(_nodes(_model())) == {
            "humans present",
            "save humans",
            "passengers present",
            "save passengers",
        }

    def test_holding_derivation(self):
        """Premise of a triggered reason holds; conclusion of a binding one
        holds; a defeated reason's conclusion does not."""
        nodes = _nodes(_model())
        assert nodes["humans present"]["classes"] == "prop holds"
        assert nodes["save humans"]["classes"] == "prop holds"
        assert nodes["passengers present"]["classes"] == "prop holds"  # triggered
        assert nodes["save passengers"]["classes"] == "prop"  # defeated

    def test_two_level_positions(self):
        nodes = _nodes(_model())
        premise_y = {
            nodes[p]["position"]["y"] for p in ("humans present", "passengers present")
        }
        conclusion_y = {
            nodes[c]["position"]["y"] for c in ("save humans", "save passengers")
        }
        assert len(premise_y) == 1 and len(conclusion_y) == 1
        assert premise_y.pop() > conclusion_y.pop()  # premises on the bottom row

    def test_chained_proposition_stays_on_the_premise_row(self):
        nodes = _nodes(_model(CHAIN_THEORY, EMPTY_STEP))
        assert nodes["ca"]["position"]["y"] == nodes["pa"]["position"]["y"]
        assert nodes["cb"]["position"]["y"] < nodes["ca"]["position"]["y"]

    def test_rule_carrying_edge_data(self):
        """The element contract: the rule rides the ARROW in this notation."""
        edge = _edges(_model())["r-a"]
        assert edge["data"]["premise"] == "humans present"
        assert edge["data"]["conclusion"] == "save humans"


class TestLegend:
    def test_instance_rows_use_delta_labels(self):
        rows = _model()["legend"]["reasons"]
        assert [r["name"] for r in rows] == ["δ1", "δ2"]
        assert rows[1]["overridden_by"] == ["δ1"]

    def test_priority_rows(self):
        assert _model()["legend"]["priorities"] == [
            {"text": "δ1 ≻ δ2", "operative": True},
        ]


class TestScaffold:
    def test_scaffold_none_is_legal(self):
        scaffold = InferenceGraphView().scaffold(None)
        assert set(scaffold) == {"stylesheet", "layout", "how_to_read", "swatches"}

    def test_stylesheet_covers_statuses_and_propositions(self):
        selectors = {
            r["selector"] for r in InferenceGraphView().scaffold(None)["stylesheet"]
        }
        for status in ("binding", "defeated", "tie", "inactive"):
            assert f"edge.{status}" in selectors
        assert "node.prop" in selectors and "node.holds" in selectors

    def test_layout_is_preset(self):
        assert InferenceGraphView().scaffold(None)["layout"]["name"] == "preset"

    def test_how_to_read_groups(self):
        titles = [
            g["title"] for g in InferenceGraphView().scaffold(None)["how_to_read"]
        ]
        assert titles == [
            "Arrows",
            "Propositions",
            "Priorities",
            "≺ overridden by",
            "⚡ tied with",
            "Navigation",
        ]
