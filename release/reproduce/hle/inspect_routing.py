"""Direct native regex_judge + model_graded_qa checks with native mock transport.

No task, solver, evaluation runner, external endpoint, or semantic judge executes.
Only hashes of the actual formatted judge input leave memory.
"""
from __future__ import annotations
import asyncio
import copy


def check(*, default_samples, unfiltered_samples, default_args, response,
          module_loader, digest, digest_bytes, loop):
    import sys
    import inspect_evals_utils.code as native_code
    from inspect_ai.model import get_model, ModelName, ModelOutput, ModelUsage
    from inspect_ai.scorer import Target
    from inspect_ai.solver import TaskState

    sys.modules["inspect_evals.utils.code"] = native_code
    module_loader("inspect_evals.utils.scorers", "inspect_scorers_wrapper.py")
    judges = module_loader("inspect_evals.hle.scorers", "inspect_scorers.py")
    GOLD = "66eaa401c7a3252f0f3fe535"
    REVISION = "66ecf59741de2844089fc54b"
    defaults = {s.metadata["uid"]: s for s in default_samples}
    restored = {s.metadata["uid"]: s for s in unfiltered_samples}
    assert GOLD in defaults and REVISION not in defaults
    calls = []
    def mock_output(input, tools, tool_choice, config):
        calls.append(input)
        output = ModelOutput.from_content("mockllm/offline_fixture", "FIXTURE. GRADE: I")
        output.usage = ModelUsage(input_tokens=0, output_tokens=0, total_tokens=0)
        return output
    mock = get_model("mockllm/offline_fixture", custom_outputs=mock_output, memoize=False)
    # Only grader selection changes. The regex_judge, no-response wrapper,
    # model_graded_qa template rendering and regex parser are all native.
    roles_seen = []
    def resolve(role):
        assert role in default_args["scorer"]["graders"]
        roles_seen.append(role)
        return mock
    judges._resolve_grader = resolve
    conditions = [("default_gold", defaults[GOLD]),
                  ("filter_off_gold", restored[GOLD]),
                  ("filter_off_revision", restored[REVISION])]
    results = []
    async def run():
        for role in default_args["scorer"]["graders"]:
            scorer = judges.regex_judge(grader_role=role, **default_args["scorer"]["args"])
            for condition, sample in conditions:
                state = TaskState(model=ModelName("mockllm/fixed_response"), sample_id=sample.id,
                                  epoch=1, input=copy.deepcopy(sample.input),
                                  messages=copy.deepcopy(sample.input),
                                  target=Target(sample.target), metadata=sample.metadata,
                                  output=ModelOutput.from_content("mockllm/fixed_response", response))
                before = len(calls)
                score = await scorer(state, Target(sample.target))
                assert len(calls) == before + 1, "Expected exactly one fixture call"
                prompt = "\n".join(m.text for m in calls[-1])
                # Verify exact native rendering, rather than substring matches.
                expected = judges._prompt(default_args["scorer"]["args"]["template"]).prompt.format(
                    question=state.input_text, answer=response, criterion=sample.target,
                    instructions=judges._prompt(default_args["scorer"]["args"]["instructions"]).prompt)
                assert len(calls[-1]) == 1 and calls[-1][0].role == "user"
                assert calls[-1][0].text == expected
                assert score.value == {"score": "I", "confidence": 100}
                assert score.metadata["judge_attempts"] == 1
                results.append({"condition": condition, "id": sample.metadata["uid"],
                                "grader_role": role, "fixture_calls": 1,
                                "actual_prompt_sha256": digest_bytes(prompt.encode()),
                                "question_sha256": digest_bytes(state.input_text.encode()),
                                "target_sha256": digest_bytes(sample.target.encode()),
                                "response_sha256": digest_bytes(response.encode()),
                                "fixture_value": score.value, "judge_attempts": 1,
                                "prompt_exact_native_template_question_target_response": True})
    loop.run_until_complete(run())
    assert len(calls) == len(roles_seen) == 6
    for role in default_args["scorer"]["graders"]:
        by_cond = {r["condition"]: r for r in results if r["grader_role"] == role}
        assert by_cond["default_gold"]["actual_prompt_sha256"] == by_cond["filter_off_gold"]["actual_prompt_sha256"]
    return {"status": "PASS", "native_factory": "inspect_evals.hle.scorers.regex_judge",
            "native_inner_scorer": "inspect_ai.scorer.model_graded_qa",
            "native_fixture_provider": "inspect_ai mockllm/offline_fixture",
            "default_revision_excluded_before_scoring": True,
            "default_revision_scorer_calls": 0,
            "calls": results, "total_fixture_calls": len(calls),
            "external_calls": 0, "semantic_accuracy_measured": False,
            "limitations": ["Grader role resolution is replaced with a deterministic native mockllm fixture.",
                            "The fixture always emits GRADE: I; its value is not an HLE result.",
                            "This calls native scorers directly, not the Inspect task/evaluation scheduler."]}
