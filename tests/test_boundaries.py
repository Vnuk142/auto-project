import json
import pytest

@pytest.fixture(autouse=True)
def deck_config(monkeypatch):
    for g in ("male", "female"):
        monkeypatch.setenv("PAIR_CARDS_" + g.upper(), json.dumps([f"{g} {i}" for i in range(20)]))

from bot.boundaries import SHARED, DIRECTED, FIXED, cards_for
from bot.tasks import TASKS

def test_full_catalog():
    known = set(SHARED) | set(FIXED) | {k+d for k in DIRECTED for d in 'MF'}
    used = set()
    seen = set()
    for level in TASKS:
        for gender, cards in cards_for(level).items():
            assert [c['text'] for c in cards] == [f"{gender} {pos}" for pos in TASKS[level][gender]]
            for card in cards:
                assert card['tags'] and set(card['tags']) <= known
                assert card['text'] not in seen
                seen.add(card['text'])
                used.update(card['tags'])
    assert len(seen)==36
    assert all(any(tag.startswith(k) for tag in used) for k in DIRECTED)

def test_direction():
    groups = [cards_for(level) for level in TASKS]
    assert all('dance' not in c['tags'] for g in groups for rows in g.values() for c in rows)
    assert all('soloF' not in c['tags'] for c in groups[0]['male'])
    assert all('soloM' not in c['tags'] for c in groups[0]['female'])
