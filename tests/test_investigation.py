from aibi.service import investigation_agent


def test_every_breakdown_adds_up_to_the_change():
    result = investigation_agent.investigate()
    for dimension in ("region", "product", "customer"):
        assert sum(result[f"change_by_{dimension}"].values()) == result["change"]
    assert result["findings"]
