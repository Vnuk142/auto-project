from bot.tasks import TASKS


def test_hundred_tasks():
    assert set(TASKS) == {"easy", "medium", "hard"}
    assert sum(len(tasks) for group in TASKS.values() for tasks in group.values()) == 100
    for name, group in TASKS.items():
        assert set(group) == {"male", "female"}
        for tasks in group.values():
            assert len(tasks) == (20 if name == "hard" else 15)
            assert len(tasks) == len(set(tasks))
