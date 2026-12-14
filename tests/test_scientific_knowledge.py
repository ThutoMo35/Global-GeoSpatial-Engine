from app.services.scientific_knowledge import knowledge_catalogue, search_knowledge


def test_knowledge_catalogue_covers_geoscience_and_environmental_science():
    result = knowledge_catalogue()
    assert result["total"] >= 40
    assert "geology" in result["domains"]
    assert "environmental_science" in result["domains"]
    assert any(item["name"] == "Darcy's law" for item in result["items"])
    assert any(item["name"] == "DPSIR" or item["id"] == "ENV-013" for item in result["items"])


def test_knowledge_entries_distinguish_kind_and_limitations():
    items = knowledge_catalogue(domain="hydrogeology")["items"]
    assert items
    assert all(item.get("kind") and item.get("limits") for item in items)


def test_knowledge_search_ranks_relevant_terms_and_filters_domain():
    result = search_knowledge("groundwater Darcy aquifer", domain="hydrogeology")
    assert result["total_matches"] >= 1
    assert result["items"][0]["name"] == "Darcy's law"


def test_knowledge_search_rejects_invalid_limits():
    import pytest
    with pytest.raises(ValueError):
        search_knowledge("soil", limit=0)
