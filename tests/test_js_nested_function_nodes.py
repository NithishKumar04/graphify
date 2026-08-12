"""Regression coverage for named functions declared inside JS/TS functions (#2653)."""

from pathlib import Path

from graphify.extract import extract


def _write(path: Path, source: str) -> Path:
    path.write_text(source, encoding="utf-8")
    return path


def _node_id(result: dict, label: str) -> str:
    matches = [node["id"] for node in result["nodes"] if node.get("label") == label]
    assert len(matches) == 1, f"expected one {label!r} node, found {matches}"
    return matches[0]


def test_tsx_nested_handler_is_a_contained_callable(tmp_path: Path):
    panel = _write(
        tmp_path / "Panel.tsx",
        "function doThing() {}\n"
        "export function Panel() {\n"
        "  function handleClick() {\n"
        "    doThing()\n"
        "  }\n"
        "  return <button onClick={handleClick} />\n"
        "}\n",
    )

    result = extract([panel], root=tmp_path, parallel=False)

    panel_id = _node_id(result, "Panel()")
    handler_id = _node_id(result, "handleClick()")
    helper_id = _node_id(result, "doThing()")
    assert any(
        edge["source"] == panel_id
        and edge["target"] == handler_id
        and edge["relation"] == "contains"
        for edge in result["edges"]
    )
    assert any(
        edge["source"] == handler_id
        and edge["target"] == helper_id
        and edge["relation"] == "calls"
        for edge in result["edges"]
    )

    node_ids = {node["id"] for node in result["nodes"]}
    assert all(
        edge["source"] in node_ids and edge["target"] in node_ids
        for edge in result["edges"]
    )


def test_same_named_nested_functions_resolve_in_their_lexical_owner(tmp_path: Path):
    module = _write(
        tmp_path / "scopes.ts",
        "function left() {}\n"
        "function right() {}\n"
        "function outerA() {\n"
        "  function run() { left() }\n"
        "  run()\n"
        "}\n"
        "function outerB() {\n"
        "  if (true) { function run() { right() } run() }\n"
        "}\n",
    )

    result = extract([module], root=tmp_path, parallel=False)
    labels = {node["id"]: node.get("label") for node in result["nodes"]}
    calls = {
        (labels.get(edge["source"]), labels.get(edge["target"]), edge["source"], edge["target"])
        for edge in result["edges"]
        if edge.get("relation") == "calls"
    }

    run_nodes = [node for node in result["nodes"] if node.get("label") == "run()"]
    assert len(run_nodes) == 2
    run_by_parent = {
        edge["source"]: edge["target"]
        for edge in result["edges"]
        if edge.get("relation") == "contains"
        and edge["target"] in {node["id"] for node in run_nodes}
    }
    outer_a = _node_id(result, "outerA()")
    outer_b = _node_id(result, "outerB()")
    left = _node_id(result, "left()")
    right = _node_id(result, "right()")

    assert run_by_parent.keys() >= {outer_a, outer_b}
    run_a = run_by_parent[outer_a]
    run_b = run_by_parent[outer_b]
    call_pairs = {(source, target) for _, _, source, target in calls}
    assert (outer_a, run_a) in call_pairs
    assert (outer_b, run_b) in call_pairs
    assert (run_a, left) in call_pairs
    assert (run_b, right) in call_pairs
    assert (outer_a, run_b) not in call_pairs
    assert (outer_b, run_a) not in call_pairs


def test_nested_function_is_not_resolved_as_an_importable_symbol(tmp_path: Path):
    owner = _write(
        tmp_path / "owner.ts",
        "export function outer() { function hidden() {} return hidden }\n",
    )
    consumer = _write(
        tmp_path / "consumer.ts",
        "import './owner'\nexport function caller() { hidden() }\n",
    )

    result = extract([owner, consumer], root=tmp_path, parallel=False)
    labels = {node["id"]: node.get("label") for node in result["nodes"]}
    caller = _node_id(result, "caller()")
    hidden = _node_id(result, "hidden()")

    assert not any(
        edge["source"] == caller
        and edge["target"] == hidden
        and edge["relation"] == "calls"
        for edge in result["edges"]
    ), f"function-local symbol leaked into module resolution: {labels}"
