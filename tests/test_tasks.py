from bot.tasks import ACCESS, TASKS

def test_hundred_tasks():
    counts = {"easy":20, "medium":25, "passion":30, "hard":25}
    assert set(counts) == set(TASKS) == set(ACCESS)
    cards = []
    for name, group in TASKS.items():
        assert set(group) == {"male", "female"}
        assert sum(map(len, group.values())) == counts[name]
        for tasks in group.values():
            assert tasks
            cards.extend(tasks)
    assert len(cards) == len(set(cards)) == 100

def test_legacy_entitlements():
    assert ACCESS == {"easy":"easy", "medium":"medium", "passion":"hard", "hard":"hard"}
