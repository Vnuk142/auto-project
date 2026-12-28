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
            old = [] if level == 'hard' else TASKS[level][gender]
            assert [c['text'] for c in cards[:len(old)]] == old
            for card in cards:
                assert card['tags'] and set(card['tags']) <= known
                assert card['text'] not in seen
                seen.add(card['text'])
                used.update(card['tags'])
    assert len(seen)==140
    assert all(any(tag.startswith(k) for tag in used) for k in DIRECTED)

def test_direction():
    group=cards_for('hard')
    assert all('dance' not in c['tags'] and 'танц' not in c['text'].lower() for rows in group.values() for c in rows)
    for gender, cards in cards_for('passion').items():
        assert [c['text'] for c in cards] == TASKS['passion'][gender]+TASKS['hard'][gender]
    assert all('slapM' in card['tags'] for cards in group.values() for card in cards if 'шл' in card['text'] and 'ягодицам' in card['text'])
    assert any('soloF' in c['tags'] for c in group['male'])
    assert any('soloM' in c['tags'] for c in group['female'])
