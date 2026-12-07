import pytest

from receipts.evidence.redact import redact

# Built at run time, so no literal in the repository looks like a real key.
ANTHROPIC_KEY = "sk-ant-" + "x" * 24
OPENAI_KEY = "sk-proj-" + "a1" * 12
GITHUB_TOKEN = "ghp_" + "A" * 36
GITHUB_PAT = "github_pat_" + "b" * 22
AWS_KEY = "AKIA" + "A1" * 8
SLACK_TOKEN = "xoxb-" + "1" * 12
PRIVATE_KEY = (
    "-----BEGIN " + "RSA PRIVATE KEY-----\nMIIEow\nabcdef\n-----END " + "RSA PRIVATE KEY-----"
)
MASK = "«redacted»"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param(f"key = {ANTHROPIC_KEY}", f"key = {MASK}", id="anthropic-key"),
        pytest.param(f"use {OPENAI_KEY}.", f"use {MASK}.", id="openai-project-key"),
        pytest.param(f"t = {GITHUB_TOKEN}", f"t = {MASK}", id="github-token"),
        pytest.param(f"t = {GITHUB_PAT}", f"t = {MASK}", id="github-fine-grained-token"),
        pytest.param(f"id = {AWS_KEY}", f"id = {MASK}", id="aws-access-key-id"),
        pytest.param(f"hook {SLACK_TOKEN}", f"hook {MASK}", id="slack-token"),
        pytest.param("mail maya@example.com now", f"mail {MASK} now", id="email"),
        pytest.param("a.b+c@sub.example.org", MASK, id="email-with-dots-and-plus"),
    ],
)
def test_redact_replaces_each_token_pattern(text: str, expected: str) -> None:
    assert redact(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param('JWT_SECRET = "hunter2hunter2"', f'JWT_SECRET = "{MASK}"', id="jwt-secret"),
        pytest.param("SECRET_KEY = 'abcdef123'", f"SECRET_KEY = '{MASK}'", id="secret-key"),
        pytest.param('OPENAI_API_KEY="abcdef123"', f'OPENAI_API_KEY="{MASK}"', id="api-key"),
        pytest.param('DB_PASSWORD = "p4ssw0rd!"', f'DB_PASSWORD = "{MASK}"', id="db-password"),
        pytest.param('{"password": "hunter2hunter2"}', f'{{"password": "{MASK}"}}', id="dict-key"),
        pytest.param(
            'SECRET_KEY: str = "abcdef123"', f'SECRET_KEY: str = "{MASK}"', id="annotated-name"
        ),
        pytest.param(
            'os.getenv("JWT_SECRET", "abcdef123")',
            f'os.getenv("JWT_SECRET", "{MASK}")',
            id="environment-default",
        ),
        pytest.param(
            f'OPENAI_API_KEY = "{OPENAI_KEY}"', f'OPENAI_API_KEY = "{MASK}"', id="key-as-a-value"
        ),
        pytest.param('auth_token: "abcdef"', f'auth_token: "{MASK}"', id="yaml-style-colon"),
        pytest.param(
            'PASSWORD =\n    "hunter2hunter2"', f'PASSWORD =\n    "{MASK}"', id="value-on-next-line"
        ),
    ],
)
def test_redact_removes_only_the_value_of_an_assigned_secret(text: str, expected: str) -> None:
    assert redact(text) == expected


def test_a_private_key_becomes_one_mask_per_line() -> None:
    text = f"before\n{PRIVATE_KEY}\nafter"

    assert redact(text) == f"before\n{MASK}\n{MASK}\n{MASK}\n{MASK}\nafter"
    assert redact(text).count("\n") == text.count("\n")


@pytest.mark.parametrize(
    "text",
    [
        pytest.param('TOKEN = "abc"', id="value-under-six-characters"),
        pytest.param('os.getenv("API_KEY")', id="name-without-a-value"),
        pytest.param('title = "hello world"', id="not-a-secret-name"),
        pytest.param("def add(a: int, b: int) -> int:\n    return a + b", id="plain-code"),
        pytest.param("@app.get('/items')", id="decorator"),
        pytest.param("sk-short", id="short-sk-prefix"),
        pytest.param("task-force-alpha-beta-gamma-delta", id="sk-inside-a-word"),
        pytest.param("", id="empty"),
    ],
)
def test_redact_leaves_other_text_alone(text: str) -> None:
    assert redact(text) == text


def test_redact_is_idempotent() -> None:
    once = redact(f'API_KEY = "{ANTHROPIC_KEY}"\nmail maya@example.com')

    assert redact(once) == once
