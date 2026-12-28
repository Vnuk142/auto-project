from bot.tasks import ACCESS, TASKS

def test_source_only():
    assert set(TASKS) == set(ACCESS)
    assert [sum(map(len,g.values())) for g in TASKS.values()] == [4,8,12,12]
    for gender, dropped in [('male',{1}), ('female',{1,2,19})]:
        ids = [idx for deck in TASKS.values() for idx in deck[gender]]
        assert len(ids) == len(set(ids))
        assert set(ids) == set(range(20)) - dropped

def test_legacy_entitlements():
    assert ACCESS == {"easy":"easy", "medium":"medium", "passion":"hard", "hard":"hard"}
