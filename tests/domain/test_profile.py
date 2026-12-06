from receipts.domain.profile import LEVEL_NAMES, Goal, GoalKind, Profile, SkillLevel


def test_goal_kinds_are_the_lowercase_member_names() -> None:
    assert [kind.value for kind in GoalKind] == ["role", "project", "stack"]


def test_level_names_run_from_basics_to_expert() -> None:
    assert LEVEL_NAMES == {1: "Basics", 2: "Working", 3: "Practitioner", 4: "Advanced", 5: "Expert"}


def test_level_is_zero_for_a_skill_the_profile_lacks() -> None:
    profile = Profile(
        id=1,
        handle="maya",
        experience_years=5,
        daily_minutes=20,
        skills={7: SkillLevel(skill_id=7, level=4, years=5)},
        goal=Goal(GoalKind.STACK, "stack:python", "New stack: Python", {75: 3}),
    )

    assert profile.level(7) == 4
    assert profile.level(8) == 0
