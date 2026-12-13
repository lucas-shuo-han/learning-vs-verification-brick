from brickwright.driver.loop import AgentRuntime, run_agent


def test_runtime_seeds_complete_icl_conversation(
    record, config, patch_complete, response
):
    class ICLRuntime(AgentRuntime):
        def initial_messages(self, record, config):
            return [
                {"role": "system", "content": "SDK"},
                {"role": "user", "content": "example"},
                {"role": "assistant", "content": "example code"},
                {"role": "user", "content": "target"},
            ]

    seen = []

    def complete(**kwargs):
        seen.extend(kwargs["messages"])
        return response(content="done", cost=0.0)

    patch_complete(complete)
    run_agent(record, config, runtime=ICLRuntime())
    assert [m["content"] for m in seen[:4]] == [
        "SDK",
        "example",
        "example code",
        "target",
    ]
