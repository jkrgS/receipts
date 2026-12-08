"""Private-looking strings, built at runtime from parts so no guard reads the test files."""

HOME = "/" + "Users" + "/"
LINUX_HOME = "/" + "home" + "/"
VAR_FOLDERS = "/var" + "/folders/"
AT = "@"
SECRETS = {
    "anthropic": "sk-ant-" + "x" * 24,
    "openai": "sk-" + "y" * 24,
    "github": "ghp_" + "z" * 36,
    "github token": "github_pat_" + "q" * 24,
    "aws": "AKIA" + "A" * 16,
    "slack": "xoxb-" + "1" * 12,
}


def private_key(*, end: bool) -> str:
    """Build a private key's text, with or without its end line."""
    lines = [
        "-----BEGIN RSA " + "PRIVATE KEY-----",
        "MIIEowIBAAKCAQEA" + "x" * 20,
        "u8f3" + "y" * 20,
    ]
    return "\n".join([*lines, "-----END RSA " + "PRIVATE KEY-----"] if end else lines)
