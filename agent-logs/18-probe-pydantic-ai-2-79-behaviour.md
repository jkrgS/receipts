# Probe pydantic-ai 2.79 behaviour

general · anthropic/claude-opus-5-5 · 2026-12-07 11:02 UTC · parent: 15-continuing-a-stalled-plan-from-prior-session.md

**User**

> You are a subagent spawned by another session.
> You are researching for a spec. Find out, by running small probe scripts, exactly how pydantic-ai 2.79.0 behaves in the situations below, and report the facts. You write no project code.
>
> Project: `~/projects/proxify-hackathon-2026` (Python 3.13; `pydantic-ai-slim[anthropic]` 2.79.0 is installed in its venv). The design to check is `docs/specs/2026-12-06-receipts-examiner.md` §2, §3, §5 and §6: read them first.
>
> Hard rules:
> - Do not modify anything inside the repository: no file writes there, no git commands that change state, no `uv add`/`uv sync`/`uv lock`. Never read `.env` or print environment variables.
> - Write probe scripts only in a fresh directory made with `mktemp -d /tmp/pai-probe.XXXXXX`, and run each with `uv run --project ~/projects/proxify-hackathon-2026 --locked python -I <script>`.
> - No network and no real model requests: use `FunctionModel` (or `TestModel`) only.
> - You may read the installed package under `.venv/lib/python3.13/site-packages/pydantic_ai/` to understand what you observe, but every claim in your report must come from a run, not only from reading.
>
> Use an output type like the spec's `Verdict` (a Pydantic model with a list of `Citation`s) and a small frozen dataclass as deps. Answer each question with the exact classes, attribute names, messages and request counts you observed:
>
> 1. Construction: does `Agent(model, output_type=Verdict, deps_type=Ctx, instructions="...", retries={"output": 2}, model_settings=ModelSettings(request_timeout=..., max_tokens=1200, temperature=0.0), capabilities=[ModelFallback(fallback)])` work as written? What does `retries` accept? If `{"output": 2}` is wrong, what gives an output-retry budget of 2 (three tries in all)?
> 2. `@agent.output_validator` taking `RunContext[Ctx]` and raising `ModelRetry`: invalid once then valid (success after one retry?); always invalid (which exception, its message, how many requests).
> 3. `FunctionModel`: how to name it (so a fake can be called "claude-sonnet-5-5 (simulated)"); how to answer with the output tool (`info.output_tools[0].name` and `ToolCallPart`); what `result.response.model_name` reports.
> 4. Fallback where the primary raises `ModelAPIError` (show how to construct one) and the fallback answers: `result.output`, `result.response.model_name`, and `result.response.failed_attempts` (its type and fields: how to read each failed model's name and its error).
> 5. Both models raise `ModelAPIError`: the exception raised, its `.exceptions`, its `.attempts` and their fields, and how to read each failed model's name and error.
> 6. Timeouts: an async `FunctionModel` function that sleeps longer than `ModelSettings(request_timeout=...)`. Does the timeout fire for a `FunctionModel`? Which exception (`ModelRequestTimeout`, `ModelTimeoutError` or other), with what message and attributes? With a fallback that sleeps too, what is raised, and how long does the whole run take?
> 7. `run_sync(..., timeout=X)` with X shorter than the model's sleep: is `RunTimedOut` raised? Its message and attributes.
> 8. A refusal: the function returns `ModelResponse(parts=[], finish_reason="content_filter")`. What is raised with no fallback, and with a fallback that refuses too (the group and what it holds)?
> 9. Plain text with no tool call while the output type is a Pydantic model: does it retry, and what is raised when the budget runs out?
> 10. `UsageLimits(request_limit=4)`: does a fallback attempt count as a request? When the validator always fails, and when the primary always fails over to an answering fallback whose answers the validator rejects, which limit or exception comes first?
> 11. `ModelHTTPError` with status 401 and with 429: which classes come out (the categorized subclasses?), and their `status_code`, `model_name` and message.
> 12. Anything else in examiner §2, §5 and §6 that is wrong for 2.79.0. For example, `ResponseRejected` doesn't exist in `pydantic_ai.exceptions`: say what a rejected (refused, empty or cut-off) response raises instead.
>
> Report in under 150 lines: one short entry per question with the observed behaviour and the minimal code that produced it, then a list of every spec statement that is wrong for 2.79.0 with the correct API. Leave the temp directory in place and give its path.

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-examiner.md
```

````
Read file ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-examiner.md, lines 1-281
1: ---
2: status: ready
3: date: 2026-12-06
4: prd: ../prds/receipts.prd.md
5: siblings: ./2026-12-06-receipts-architecture.md, ./2026-12-06-receipts-evidence.md
6: ---
7: 
8: # receipts: the examiner (agent feature)
9: 
10: The examiner reads the code behind a receipt and judges it against the step's rubric. Later it asks
11: the learner to explain that code. It does real work: reading code, grading against a rubric, and
12: writing feedback on that exact code. Its verdicts are typed, grounded in the evidence, and optional:
13: receipts still works when the examiner is down, and says so.
14: 
15: ## 1. Contracts (`examiner/schema.py`)
16: 
17: ```python
18: class Citation(BaseModel):
19:     path: str
20:     line: int = Field(ge=1)
21:     quote: str = Field(min_length=3, max_length=160)     # copied exactly from that line
22: 
23: class Verdict(BaseModel):
24:     """The examiner's judgement of one receipt."""
25:     outcome: Literal["pass", "needs_work", "not_evidence"]
26:     demonstrated_level: int = Field(ge=0, le=5)
27:     reasoning: str = Field(max_length=600)
28:     citations: list[Citation] = Field(min_length=1, max_length=5)
29:     strengths: list[str] = Field(default_factory=list, max_length=3)
````

… 252 more lines

→ `shell`

```
command: mktemp -d /tmp/pai-probe.XXXXXX
```

```
/tmp/pai-probe.zPctM2
```

→ `shell`

```
command: ls ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/ | grep -i -E "pydantic|anthropic|genai|logfire"
```

```
anthropic
anthropic-2.17.0.dist-info
genai_prices
genai_prices-0.3.0.dist-info
logfire_api
logfire_api-6.2.0.dist-info
pydantic
pydantic_ai
pydantic_ai_slim-2.79.0.dist-info
pydantic_core
pydantic_core-2.50.5.dist-info
pydantic_graph
pydantic_graph-2.79.0.dist-info
pydantic-2.14.4.dist-info
```

→ `shell`

```
command: ls ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/ ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/models ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/capabilities 2>&1 | head -150
```

```
~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/:
__init__.py
__main__.py
__pycache__
_agent_graph.py
_appended_messages.py
_cache_health.py
_cancel.py
_canonical_system.py
_capability_loads.py
_capability_parts.py
_cli
_compaction_requests.py
_compaction_view.py
_content_filter.py
_context_size.py
_conversation_marks.py
_deferred_capabilities.py
_deferred.py
_display.py
_durable_replay.py
_enqueue.py
_event_registry.py
_fallback.py
_file_input.py
_framing.py
_function_schema.py
_gateway_cost.py
_genai_prices.py
_griffe.py
```

… 120 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/exceptions.py
```

```
Read file ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/exceptions.py, lines 1-1109
1: from __future__ import annotations as _annotations
2: 
3: import json
4: from collections.abc import Mapping, Sequence
5: from datetime import UTC, datetime
6: from email.utils import parsedate_to_datetime
7: from typing import TYPE_CHECKING, Any, ClassVar, Literal, TypeAlias, cast
8: 
9: import pydantic_core
10: from pydantic_core import core_schema
11: 
12: from ._warnings import (
13:     CostCalculationFailedWarning as CostCalculationFailedWarning,
14:     CostNotFoundWarning as CostNotFoundWarning,
15:     PydanticAIDeprecationWarning as PydanticAIDeprecationWarning,
16:     UsageExtractionFailedWarning as UsageExtractionFailedWarning,
17:     UsageLimitUnavailableWarning as UsageLimitUnavailableWarning,
18: )
19: 
20: if TYPE_CHECKING:
21:     from .conversation import Conversation
22:     from .messages import (
23:         ModelMessage,
24:         ModelRequestAttempt,
25:         ModelResponse,
26:         RetryFeedbackPart,
27:         RetryPromptPart,  # pyright: ignore[reportDeprecated]  # TODO(v3): remove RetryPromptPart
28:         ToolReturnPart,
29:     )
```

… 1081 more lines

**Loaded .venv/lib/python3.13/site-packages/pydantic_ai/AGENTS.md**

Instructions from: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/AGENTS.md
<!-- braindump: rules extracted from PR review patterns -->

# pydantic_ai_slim/pydantic_ai/ Guidelines

For non-trivial changes to this package, also read [Pydantic AI Slim Architecture](../../agent_docs/pydantic-ai-slim.md). For anything that adds to, edits, or renders message history, instructions or tools, also read [Message History & Prompt Caching](../../agent_docs/message-history-and-caching.md).

## API Design

<!-- rule:587 -->
- Add capability flags to model profile classes instead of inline `isinstance()` checks — prevents scattered feature detection logic — Centralizing feature support as boolean flags (e.g., `bedrock_supports_prompt_caching`) in profile classes makes capability detection maintainable and prevents duplicating provider/model type checks across usage sites.
<!-- rule:716 -->
- Configure provider-specific API features in `Provider.model_profile()`, not in model profile functions — model profiles should contain only intrinsic model characteristics — Keeps provider-agnostic model traits separate from provider-specific API behaviors, enabling models to work consistently across different providers
<!-- rule:264 -->
- Store provider-specific metadata in structured `provider_details` or `provider_metadata` fields, not in `id`, `content`, or `args` — Prevents semantic field overloading and enables consistent provider behavior interpretation while keeping main fields normalized across providers
<!-- rule:17 -->
- In `_otel_*.py` modules, implement only spec-defined features — no custom additions from internal concepts or other standards — Prevents spec drift and ensures compatibility with external tooling that expects standard-compliant telemetry data
<!-- rule:266 -->
- Store provider metadata (`provider_details`, `provider_name`, `id`, `signature`) in dedicated `provider_metadata` fields, not encoded in string fields — Prevents data loss during JSON serialization/deserialization cycles across storage, UI exchange, and provider round-trips — structured metadata survives where encoded strings lose type information
<!-- rule:987 -->
- Extend `WrapperToolset` for cross-cutting toolset behavior — don't modify base classes or individual toolset implementations — Composable wrappers (like `ApprovalRequiredToolset`, `DeferredLoadingToolset`) apply features to any toolset without coupling or duplication

## Type System

<!-- rule:185 -->
- End exhaustive `if`/`elif` chains with `else: assert_never(value)` for typed unions — Catches unhandled union variants at type-check time when unions are extended, preventing runtime errors from missing cases
<!-- rule:60 -->
- Avoid `Any` type annotations — use `Union`, `Protocol`, `TypeVar`, or schema-derived types for precision — Precise types catch bugs at type-check time and improve IDE autocomplete; when `Any` is unavoidable due to external constraints, document expected structure in docstrings
<!-- rule:238 -->
- Use `TypedDict` or dataclass instead of `dict[str, Any]` when structure is known — Enables static type checking, eliminates `cast()` calls, provides runtime validation, and self-documents expected structure

## Code Style

<!-- rule:552 -->
- Consolidate methods with duplicated logic using helpers, delegation, or type overloads — Reduces maintenance burden and prevents bugs from divergent implementations of the same control flow
<!-- rule:41 -->
- Order required fields before optional fields in dataclasses — Python requires non-default args before defaults — This prevents syntax errors since Python's dataclass implementation enforces that fields without defaults must precede fields with defaults

## General

<!-- rule:40 -->
- Use keyword-only params (place `*` after first 1-2 positional args) for optional/config parameters — Prevents breakage when adding parameters and eliminates positional argument confusion in functions with multiple optional parameters
<!-- rule:71 -->
- Prefix provider-specific fields with `{provider}_` in `ModelSettings` subclasses and profiles — prevents confusion about which provider supports which parameters — Clear provider namespacing prevents users from assuming a field works across providers when it's actually provider-specific, reducing API misuse
<!-- rule:894 -->
- Consolidate `try`/`except` blocks catching the same exception into one block — reduces duplication and simplifies control flow — When multiple operations throw the same exception type with similar handling logic, merging the try blocks prevents code duplication and makes error handling easier to maintain and update consistently.


<!-- /braindump -->

## Framing tags

- Render every framework tag that goes into prompt text (`<system>`, `<pyai:tool_result>`, `<pyai:context>`, …) with `_framing.frame()` (or `frame_tags()` around a body that isn't a string), never a hand-built string. The body goes in as written, with no marker attribute. Text from a user, tool or file that resembles a frame gets a note from `prepare_messages`, never an escape. See "One voice tag" in `agent_docs/message-history-and-caching.md`. `tests/test_framing.py` fails on hand-built tag literals and non-snake_case tag names.
- A new core data frame is a private `_framing.framework_tag(name)` constant (rendered as `<pyai:name>`) added to `_framing.DATA_FRAME_TAGS`, so copies of it get lookalike notes. Don't add values to `DataTag`: it stays the public set `wrap()` accepts for extensions, and core itself writes only `'assistant_thinking'` of it. `'system'` is the only voice tag. Code outside core, Pydantic AI Harness included, uses the public `pydantic_ai.framing` module instead: it registers each of its tags once at module level with `register_tag()` and renders them with `wrap()`, which escapes the body. Keep `pydantic_ai.framing` to `wrap`, `open_tag`, `close_tag`, `neutralize_tags`, `register_tag`, `DataTag` and `RegisteredTag`; its rendering functions take data tags only and refuse `'system'`, which only core renders, through the private `_framing` functions. The tag constants stay private.


→ `read`

```
path: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/exceptions.py
offset: 1110
```

```
Read file ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/exceptions.py, lines 1110-1660
1110: def _request_timeout_message(model_name: str, timeout: float, setting: RequestTimeoutSetting) -> str:
1111:     message = f'Request to model {model_name!r} timed out after {timeout:g} seconds'
1112:     if setting == 'first_event_timeout':
1113:         message += ' without producing any output'
1114:     return message
1115: 
1116: 
1117: class ModelHTTPError(ModelAPIError):
1118:     """Raised when a model provider response has a status code of 4xx or 5xx.
1119: 
1120:     An HTTP error that also belongs to an error category is an instance of that category too, e.g.
1121:     `except ModelRateLimitError` catches a 429 and `except ModelHTTPError` still does.
1122: 
1123:     Errors that didn't come with an HTTP status of their own get the status the provider uses for the same error
1124:     where that is clear, so they are handled the same way: xAI maps gRPC status codes (e.g. `RESOURCE_EXHAUSTED`
1125:     to 429), OpenRouter uses the `code` of an error inside a 200 response, and an error inside an open stream gets
1126:     the status of the same error before the stream opened, with
1127:     [`in_stream`][pydantic_ai.exceptions.ModelAPIError.in_stream] set.
1128:     """
1129: 
1130:     status_code: int
1131:     """The HTTP status code returned by the API."""
1132: 
1133:     headers: dict[str, str] | None
1134:     """Response headers from the provider, with keys lowercased for consistent access.
1135: 
1136:     For example, use `exc.headers.get('retry-after')` to read the `Retry-After` header
1137:     regardless of provider casing.  `None` when the provider does not supply headers
1138:     (e.g. gRPC-based providers or synthesised errors).
```

… 522 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/capabilities/model_fallback.py
```

```
Read file ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/capabilities/model_fallback.py, lines 1-501
1: from __future__ import annotations
2: 
3: from collections.abc import AsyncGenerator, Sequence
4: from contextlib import AsyncExitStack, asynccontextmanager
5: from dataclasses import dataclass, field
6: from typing import TYPE_CHECKING, Any, Literal, get_args
7: 
8: from pydantic_ai import exceptions
9: from pydantic_ai._fallback import (
10:     FallbackChain,
11:     FallbackOn,
12:     FallbackPredicates,
13:     SpecModelError,
14:     spec_exception_types,
15:     spec_list,
16: )
17: from pydantic_ai._unsupported_settings import raise_warnings as raise_unsupported_setting_warnings
18: from pydantic_ai._utils import replace_no_init
19: from pydantic_ai.exceptions import (
20:     ContentFilterError,
21:     ModelAPIError,
22:     ModelEmptyResponseError,
23:     OutputTokenLimitExceeded,
24:     RetryModelRequest,
25:     UnsupportedSettingWarning,
26:     UsageLimitExceeded,
27:     UserError,
28: )
29: from pydantic_ai.messages import ModelMessage, ModelResponse
```

… 472 more lines

→ `grep`

```
pattern: class ModelRequestAttempt|failed_attempts|class ModelResponse\b|class ModelResponse\(
path: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/messages.py
```

```
Found 5 matches
~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/messages.py:
  Line 5947: class ModelRequestAttempt:

  Line 5954:     ([`ModelResponse.failed_attempts`][pydantic_ai.messages.ModelResponse.failed_attempts]), or on the

  Line 6013: class ModelResponse:

  Line 6083:     `failed_attempts`, so the total wait for the request is this plus theirs. A response continued over several

  Line 6193:     failed_attempts: list[ModelRequestAttempt] | None = None
```

→ `grep`

```
pattern: retries
path: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/agent/__init__.py
```

```
Found 100 matches
~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/agent/__init__.py:
  Line 582: def _normalize_agent_retries(retries: AgentRetries, *, default: int = 1) -> _ResolvedAgentRetries:

  Line 588:     return _ResolvedAgentRetries(tools=retries.get('tools', default), output=retries.get('output', default))

  Line 591: def _normalize_agent_retry_overrides(retries: int | AgentRetries | None) -> AgentRetries:

  Line 597:     if retries is None:

  Line 599:     if isinstance(retries, int):

  Line 600:         return {'tools': retries, 'output': retries}

  Line 601:     return retries.copy()

  Line 621:     output_retries: int | None

  Line 622:     tool_retries: int | None

  Line 969:     _max_output_retries: int = dataclasses.field(repr=False)

  Line 970:     _max_tool_retries: int = dataclasses.field(repr=False)

  Line 1005:         retries: int | AgentRetries | None = None,

  Line 1029:         retries: int | AgentRetries | None = None,

  Line 1052:         retries: int | AgentRetries | None = None,

```

… 174 more lines

**Loaded .venv/lib/python3.13/site-packages/pydantic_ai/capabilities/AGENTS.md**

Instructions from: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/capabilities/AGENTS.md
# capabilities/ Guidelines

Capabilities are the composable home for cross-cutting agent behavior.

- Prefer a capability over a new `Agent` constructor kwarg when behavior contributes instructions, settings, tools, native tools, wrappers, lifecycle hooks, or event/history processing.
- Keep capabilities provider-agnostic unless the capability is explicitly modeling a provider-native feature; provider-specific facts belong in providers/profiles or provider-native tool classes.
- Preserve composition order. If a capability wraps model/tool/output/event behavior, check how it interacts with `CombinedCapability` and adjacent capabilities.
- Work that depends on which model serves a request (context-window fitting, per-provider translation) belongs in `prepare_model_request`, which runs once per attempt with the serving model; `before_model_request` runs once per step, before a fallback or retry may change the model. In `prepare_model_request`, changes to `request_context` are for that attempt only; changes through `ctx.messages` persist, for state that doesn't depend on the attempt. Compaction belongs in `compact_history`, which runs per attempt after `prepare_model_request`, when compaction was requested.
- Don't warn when two different capabilities contribute to the same thing, such as model settings. Composition order decides the result, and the user chose the order.
- Every capability decides what two of it on one agent mean, by declaring a default `id` or not, as [Building Custom Capabilities](../../../docs/capabilities/custom.md) describes, and records it as the `combine` of its `CASES` entry in `tests/capability_cases.py`. [Deciding What Two Of It Mean](../../../src/pydantic_ai_harness/agent_docs/capability-authoring.md#deciding-what-two-of-it-mean) is the decision guide.
- Don't warn when two capabilities that share an `id` disagree. `combine` resolves the disagreement by its documented rule, or raises `UserError` when no rule fits. The default merge unions collections and otherwise takes the later value; a capability whose fields must agree overrides `combine` and raises, as harness `SubAgents` does.
- For user-facing capabilities, update docs and examples so users discover the capability as the primary API, not an implementation detail.
- Check durable execution and serialized configuration before adding non-serializable state or hidden runtime dependencies. Anything a capability reads from `RunContext` at tool-call time must survive the durable boundary: inside a Temporal activity an uncarried field raises, reads as `None`, or reads as a stated default — `tool_manager` reads as `None`, so `ctx.tools` empties to `{}` instead of raising — and state keyed by `id(...)` or another process-local address misses entirely, because the object it keyed lives in the workflow process. `_GUARDED_FIELDS`, `_NONE_UNLESS_ATTACHED` and `_DEFAULTED_UNLESS_CARRIED` in `durable_exec/_run_context.py` say which a field is (`validation_context` is the exception: it's rebuilt from the agent on first read); prove the behavior with a test in `tests/durable_exec/`.
- Keep `get_wrapper_toolset` repeatable, free of side effects and callable on the instance passed to the agent: under Temporal and Prefect the durability capability also calls it once at agent construction, before any `for_run`, around a placeholder toolset, to register the toolsets it adds, and the tools of the toolsets added then are the ones that run. So they can't depend on the wrapped toolset, and a toolset added for a run under a registered `id` must match: a `FunctionToolset` rebuilt with the same functions (or methods of the same object) and the same settings, any other toolset the same instance, or the run raises a `UserError`. A toolset it adds is recorded only when it has an explicit, stable `id`; a tool the wrapper toolset handles itself runs in the workflow or flow.

## Prompt-cache prefix stability

- Follow [Message History & Prompt Caching](../../../agent_docs/message-history-and-caching.md): history is append-only across steps and runs, per-request nudges are enqueued request-scoped `InstructionCapabilityPart`s, and content goes in the channel that matches who wrote it.
- Keep tool definitions and their ordering stable across steps. Providers serialize tools before instructions and messages.
- Use date-only timestamps in instructions. Finer-grained timestamps invalidate an otherwise stable prefix.


→ `read`

```
path: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/messages.py
offset: 5940
limit: 270
```

```
Read file ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/messages.py, lines 5940-6209
5940:     """Provider that owns the environment."""
5941: 
5942:     id: str
5943:     """Provider-specific identifier for the environment."""
5944: 
5945: 
5946: @dataclass(repr=False, kw_only=True, frozen=True)
5947: class ModelRequestAttempt:
5948:     """An attempt at a model request that did not produce the response it is recorded on.
5949: 
5950:     A [`FallbackModel`][pydantic_ai.models.fallback.FallbackModel] or the
5951:     [`ModelFallback`][pydantic_ai.capabilities.ModelFallback] capability records one for each model it moved on
5952:     from, and the [`RetryOnModelErrors`][pydantic_ai.capabilities.RetryOnModelErrors] capability one for each
5953:     attempt it retried, on the response that answered
5954:     ([`ModelResponse.failed_attempts`][pydantic_ai.messages.ModelResponse.failed_attempts]), or on the
5955:     [`FallbackExceptionGroup`][pydantic_ai.exceptions.FallbackExceptionGroup] when every model failed. So does a
5956:     run that attempts a request again in Tool Output after a
5957:     [`ModelSchemaTooComplexError`][pydantic_ai.exceptions.ModelSchemaTooComplexError]. Retries and fallbacks share
5958:     one list, in the order the attempts were made.
5959:     """
5960: 
5961:     model_name: str
5962:     """The name of the model that was attempted."""
5963: 
5964:     provider_name: str | None = None
5965:     """The name of the provider the attempt was sent to."""
5966: 
5967:     outcome: Literal['error', 'rejected']
5968:     """How the attempt failed.
```

… 242 more lines

→ `grep`

```
pattern: def __init__|class FunctionModel|class AgentInfo|model_name|output_tools|_model_name|def system|profile
path: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/models/function.py
```

```
Found 38 matches
~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/models/function.py:
  Line 42: from ..profiles import ModelProfile, ModelProfileSpec

  Line 58: class FunctionModel(InMemoryBatchModel):

  Line 65:     # mode makes the `profile=` handed to it the whole simulation (no claim still means no channel),

  Line 66:     # instead of requiring a subclass to restate what the profile already says.

  Line 76:     _model_name: str = field(repr=False)

  Line 80:     def __init__(

  Line 84:         model_name: str | None = None,

  Line 85:         profile: ModelProfileSpec | None = None,

  Line 90:     def __init__(

  Line 94:         model_name: str | None = None,

  Line 95:         profile: ModelProfileSpec | None = None,

  Line 100:     def __init__(

  Line 105:         model_name: str | None = None,

  Line 106:         profile: ModelProfileSpec | None = None,

```

… 47 more lines

→ `grep`

```
pattern: request_timeout|first_event_timeout|max_tokens|temperature
path: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/settings.py
```

```
Found 21 matches
~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/settings.py:
  Line 156:     [`UnsupportedSettingWarning`][pydantic_ai.exceptions.UnsupportedSettingWarning]; the others, like `temperature`,

  Line 169:     max_tokens: int

  Line 196:     temperature: float

  Line 199:     Use `temperature` closer to `0.0` for analytical / multiple choice, and closer to a model's

  Line 200:     maximum `temperature` for creative and generative tasks.

  Line 202:     Note that even with `temperature` of `0.0`, the results will not be fully deterministic.

  Line 231:     """An alternative to sampling with temperature, called nucleus sampling, where the model considers the results of the tokens with top_p probability mass.

  Line 235:     You should either alter `temperature` or `top_p`, but not both.

  Line 240:     * Anthropic (not sent below `0.95` with thinking, nor together with a temperature on Claude Haiku 4.5,

  Line 246:     * Bedrock (not sent on Claude below `0.95` with thinking, nor together with a temperature on Claude

  Line 316:     request_timeout: float

  Line 324:     `request_timeout` the schedule-to-close timeout of the whole request.

  Line 334:     first_event_timeout: float

  Line 339:     [`request_timeout`][pydantic_ai.settings.ModelSettings.request_timeout], it covers every attempt the provider SDK

```

… 13 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/settings.py
offset: 290
limit: 75
```

```
Read file ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/settings.py, lines 290-364
290:     Supported by:
291: 
292:     * OpenAI
293:     * OpenAI ChatGPT
294:     * OpenAI Codex
295:     * Anthropic
296:     * Google (GenerateContent accepts numeric seconds only; Interactions also accepts `httpx.Timeout`)
297:     * Groq
298:     * Mistral (numeric seconds only, not `httpx.Timeout`)
299:     * Cerebras
300:     * Crusoe
301:     * DeepSeek
302:     * GitHub Copilot
303:     * Ollama
304:     * OpenRouter
305:     * Snowflake
306:     * Z.AI
307:     * Bedrock Mantle
308:     * Cloudflare
309:     * TypeSafe
310:     * System One
311:     * Cloudflare Decisions
312:     * OpenAI Decisions
313:     * Google Decisions
314:     """
315: 
316:     request_timeout: float
317:     """A deadline for one request to one model, in seconds, enforced by Pydantic AI for every model.
318: 
```

… 47 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/models/function.py
offset: 55
limit: 260
```

```
Read file ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/models/function.py, lines 55-314
55: 
56: 
57: @dataclass(init=False)
58: class FunctionModel(InMemoryBatchModel):
59:     """A model controlled by a local function.
60: 
61:     Apart from `__init__`, all methods are private or match those of the base class.
62:     """
63: 
64:     # A test double has no wire, so its "renderer" is whatever the test simulates: declaring every
65:     # mode makes the `profile=` handed to it the whole simulation (no claim still means no channel),
66:     # instead of requiring a subclass to restate what the profile already says.
67:     supported_tool_deferral_modes = frozenset({'standalone', 'with_tool_search'})
68:     supported_tool_addition_modes = frozenset({'by_reference', 'with_definitions'})
69:     # Nor is there a model to tell what the `<system>` tag means, and the announcement would show up in every
70:     # history a test inspects.
71:     _announces_lookalike_notes = False
72: 
73:     function: FunctionDef | None
74:     stream_function: StreamFunctionDef | None
75: 
76:     _model_name: str = field(repr=False)
77:     _system: str = field(default='function', repr=False)
78: 
79:     @overload
80:     def __init__(
81:         self,
82:         function: FunctionDef,
83:         *,
```

… 232 more lines

**Loaded .venv/lib/python3.13/site-packages/pydantic_ai/models/AGENTS.md**

Instructions from: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/models/AGENTS.md
<!-- braindump: rules extracted from PR review patterns -->

# pydantic_ai_slim/pydantic_ai/models/ Guidelines

Rendering history into a request must be deterministic and must keep every message in its trust channel: see [Message History & Prompt Caching](../../../agent_docs/message-history-and-caching.md), "Canonicalize on send" and "Trust tiers map to channels".

## API Design

<!-- rule:912 -->
- Silently ignore unsupported generic tuning settings (`temperature`, sampling params, penalties, …) at runtime and document them in docstrings — a model that simply no-ops an unsupported knob keeps client code portable across models; failing noisily would break that portability (provider-namespaced settings like `google_*`/`openai_*` are governed by a separate rule below, not this one). Declare every generic setting a model class ignores in its `unsupported_settings` (all but `request_timeout`, `first_event_timeout`, `framing_announcement`, `thinking`, `cache` and `tool_choice`, which are resolved outside the adapter, and `thinking_summary`, an opt-in request for readable thinking that each adapter translates only where its API has a switch and otherwise ignores silently), never with an ad hoc warning: `Model.prepare_request` warns with `UnsupportedSettingWarning` for the ones that change what a request guarantees (`timeout`, `max_retries`, `stop_sequences`, `parallel_tool_calls=False`, `extra_headers`, `extra_body`), and stays silent for the tuning knobs
<!-- rule:81 -->
- Apply identical response processing to both `request()` and `request_stream()` — if `request()` calls `_process_response()`, `request_stream()` must apply it to each chunk — Ensures streaming and non-streaming code paths support the same message types (`ToolCallPart`, `NativeToolCallPart`, `TextPart`, etc.) with consistent behavior, preventing bugs where features work in one mode but fail in the other
<!-- rule:598 -->
- Expose provider-specific data via `ModelResponse.provider_details` or `TextPart.provider_details` — prevents API bloat and maintains consistent provider integration patterns — Keeps the core response interface clean while allowing providers to expose logprobs, safety filters, content filtering, and usage metrics without breaking consistency across integrations
<!-- rule:26 -->
- Don't add preemptive client-side guards that reject provider-namespaced settings (`google_*`, `openai_*`, …) based on assumed capability limits; forward the setting the user opted into and let the provider API surface the actual incompatibility — the API is the authority on what it currently supports, so a client-side guard degrades functionality on outdated assumptions
- Never send a `*_UNSPECIFIED` enum value that the adapter picked itself or translated from another API's enum: leave the field out. The sentinel means no value is set, and the receiving API's enum may not list it. Precedent: `models/google_decisions.py::_input` checks for `MEDIA_RESOLUTION_UNSPECIFIED` before it translates a media resolution. Forward a user's value that the adapter sends in its original form unchanged, under the preemptive-guards rule above. Do not count on the request type to reject the sentinel. A type that unions a `Literal` with an open string type, such as google-genai's `UnrecognizedStr`, accepts any string
<!-- rule:478 -->
- Token counting must mirror actual request parameters (`tools`, `system_prompt`, configs) and use identical message formatting — Ensures token count estimates match actual API usage, preventing billing surprises and quota errors
- Per-request injections or mutations of request content (message blocks, tool defs, instructions, cache breakpoints) must land on a set of positions chosen by message identity, not by history length (e.g. every user message). Never anchor to a position *defined as* the tail — "the last message", or any length-based index — because that position moves every turn, which shifts the cacheable prefix, so the provider silently re-processes the tail instead of reading from cache, a cost/latency regression that surfaces no error. Covering the last message is correct when it falls out of an identity rule that covers the others too; what is forbidden is making the tail itself the anchor. Stability is necessary but not sufficient: pinning to the first user message alone is stable and still wrong when the wire needs the injection later in the conversation, which is how `container_upload` blocks stopped reaching a fresh container (https://github.com/pydantic/pydantic-ai/issues/7775). Cover every position the API acts on *and will accept the injection at*, then check each one is identity-anchored. Those are different sets: Anthropic acts on a `container_upload` in a user message holding only `tool_result` blocks, and rejects the request for it, so that position is excluded on purpose

## Error Handling

<!-- rule:562 -->
- Raise explicit errors for unsupported model features (e.g. function tools, JSON/native output modes) that can't be formed for a given model — never silently skip or degrade — makes capability limits discoverable at runtime; unsupported settings are governed by the settings rules above, and unrepresentable content/message-part types by the rule below
<!-- rule:65 -->
- Use exhaustive pattern matching for message part/content types in model adapters; raise explicit errors for unsupported types instead of filtering or assertions — Prevents silent data loss during message mapping and provides clear feedback when model APIs don't support certain content types (e.g., `FileContent`), making integration failures debuggable rather than mysterious
<!-- rule:433 -->
- Return `ModelResponse` with empty `parts=[]` but populated metadata (`finish_reason`, `timestamp`, `provider_response_id`) for recoverable API failures (content filters, empty content) — enables graceful degradation instead of cascading errors — Allows the system to handle provider-level failures gracefully by preserving response metadata for observability while signaling no usable content, preventing unnecessary exception propagation in model adapters

## Type System

<!-- rule:73 -->
- Use typed settings classes (e.g., `OpenAISettings`, `AnthropicSettings`) with provider-prefixed fields instead of `extra_body` or dict literals — Enables type checking and autocomplete for provider-specific config, preventing runtime errors from typos or invalid values
<!-- rule:972 -->
- Define Pydantic models to validate API responses — avoids `.get()` fragility and catches schema changes early — Prevents runtime errors from missing/malformed fields and provides type safety when parsing external API data

## General

<!-- rule:9 -->
- Place provider-specific code in the provider's own module (`models/{provider}.py`, or the `models/{provider}/` package), not shared modules — add functions consistently across all providers even if some are simple — Maintains clear architectural boundaries and prevents shared compatibility layers from accumulating provider-specific logic that becomes hard to maintain
- Turn a provider module into a `models/{provider}/` package once its module-level helpers form concerns that a reader of the `Model` class can skip. `models/anthropic/` is the reference layout for a provider with one `Model` subclass, and `models/openai/` for a provider with several:
  - With one `Model` subclass, define it in `__init__.py`. With several, give each `Model` subclass and each `StreamedResponse` subclass its own `_*.py` submodule, and define no class in `__init__.py`.
  - `__init__.py` exposes the public API. Import each public API name a submodule defines (`AnthropicStreamedResponse`, `AnthropicStaleThinkingBlockWarning`) into `__init__.py` and list it in `__all__`, along with every name the module exported before it became a package (the `*_content_ta` type adapters): the API docs render an imported name only when `__all__` lists it. Never list any other submodule helper there.
  - Each other concern gets its own `_*.py` submodule. A function in a `_*.py` submodule has no leading underscore, and neither has a class or constant that another module imports: the module name already marks it private.
  - The package's own `AGENTS.md` holds the rules for that provider alone. List it in the root `AGENTS.md`.

A model should read reveal modes through `self.tool_deferral_mode` and
`self.tool_addition_mode`, never directly from the corresponding profile keys. An adapter that
implements a reveal renderer must declare its supported values in
`supported_tool_deferral_modes` and `supported_tool_addition_modes`; the inherited empty sets are
the safe default for adapters with no renderer.

An adapter that honors `CompactionPart`s on the wire declares
`compaction_requires_encrypted_content` and `compaction_retains_standing_prompt`, sets
`_honors_compaction_boundaries = True`, and calls `self._trim_before_compaction()` from its own message-prep
step — never `_trim_messages_before_compaction` directly, and never restating what those declarations imply.
Each of the two `compaction_*` declarations states only what the API does
(does it need the encrypted blob to honor an item; does the item keep serving the window's system
items); turning that into trim behavior belongs to the one helper. The two are independent — today's
two adapters happen to answer both the same way, so don't infer one from the other when adding a
third. The flag and the call go together: the flag is what lets tool dispatch judge a compaction boundary with
the same `accepts_stateless_artifacts` the trim used. Without it, tool dispatch falls back to matching the
response's provider name, which can disagree with what the request kept. The declarations belong on the
adapter, not the profile: eight providers route a profile of their own through `OpenAIResponsesModel`, so a profile key would be absent exactly where the wire format is
most certain. Where in a request build the trim belongs stays adapter mechanics (OpenAI Responses
resolves server-side state from the *untrimmed* history, so it keeps a separate trimmed view).

An adapter whose message mapping refuses a kind of file (image, document, audio, video) declares it
in `_unsupported_file_inputs`, and one that sends only some media types of a kind declares those in
`_supported_media_types` (OpenAI Chat Completions' WAV and MP3 audio, say). `Model.profile` narrows the file-input flags to them after every
other layer, which is what lets `Model.prepare_messages` replace a tool's file the adapter would refuse
with a note instead of failing the run. A refusal that depends on the model rather than the API belongs
in the profile instead (`supports_video_input` and `supported_image_media_types` in `google_model_profile`).

### Third-party model fallback

Custom `Model` subclasses that continue reading `tool_defs` degrade gracefully: all tools are fully
declared and availability deltas fall back to a system-text announcement. Deferral is not withheld
on that model. Reading `declared_tool_defs` and `visibility_of()` opts the adapter into withholding.

<!-- /braindump -->
- When a model forwards a generic `ModelSettings` field, add it to that field's `Supported by:` list in `pydantic_ai/settings.py` and leave it out of the class's `unsupported_settings`, and give a new `Model` class a case in `tests/models/test_model_settings_support.py` — that test probes each class's outgoing request and fails when a list, the declaration and the wire disagree.
- Narrow a capability by client class, never by the client's `base_url`. Where the gateway serves a model it must behave exactly as the provider's canonical API does, and the Pydantic AI Gateway — like an ordinary corporate proxy — reaches that API through the provider's normal SDK client carrying a proxy base URL. A host test therefore splits those callers off from the transport they actually reach and silently degrades them, which is why only one capability here is decided that way, under the exception below. Genuinely separate transports (`AsyncAnthropicBedrock`, `AsyncAnthropicVertex`, `AsyncAnthropicFoundry`, …) are distinct client classes and earn their own gates. Gate on the transport (the client class, or the client's own mode such as `genai.Client.vertexai`) only in the model's `_instance_profile_defaults()` or `profile`: turn the result into a profile flag there. Where the capability is used, read only a profile flag or the adapter's own declaration. A branch that sends one feature in each transport's own wire form is mapping, not a gate. Probe the gateway leg (`Model('<id>', provider='gateway')`) rather than reasoning about it; a model the gateway genuinely does not serve belongs in `UNSUPPORTED_GATEWAY_MODEL_NAMES`, not in a carve-out that leaves the id advertised and degraded.
- Default a capability by host only when all three hold: enabling it wrongly breaks correctness, disabling it wrongly only costs performance, and a proxy or gateway that reaches the canonical API can opt back in through the profile. Read the profile flag first, and fall back to the host only when no profile sets the flag. The one current case is `openai_responses_supports_websocket_stream_id`: named `stream_id` lanes on an endpoint without them hand one conversation another's answers, while lanes off only send concurrent requests over HTTP.
- A base URL is read as identity in two places only. Server-side state is scoped by endpoint through `Provider.shares_server_state_with`, which `Model.accepts_server_state` asks with the response's stored `provider_url`: a stored ID can only be looked up where it was created, a proxy alias overrides the hook, and nothing is read from credentials. The other is `_canonical_system.py::stateless_artifact_system`, for history recorded before responses carried `canonical_system`: a `google` or `google-cloud` response whose `provider_url` is the *other* first-party Google transport's host gets that transport's canonical system, so its thought signatures aren't replayed where they're rejected. It only tells the two Google transports apart, it reads only their first-party hosts, and any other URL, a gateway's or a proxy's included, keeps the name-based behavior. Don't add another: new history carries `canonical_system`.

## Stream state at request boundaries

One stream can carry several provider requests, each opened by its own event. In a `StreamedResponse` that parses such a stream:

- List every piece of state the parser keeps between events: buffers, partial arguments, deferred events, index offsets.
- At each event that starts another request, emit or reset every piece on that list.
- Test each such event with a stream that leaves one part open of every kind the parser buffers.

A piece the boundary skips leaks into the next request. A test whose open part the parser emits at once, without buffering it, passes with the leak in place.

## Adapter structure

Each rule's precedent, and the rules for tool-call IDs, replay data, thinking, empty content, tool-return media and cache markers, are in [Provider Adapters](../../../agent_docs/provider-adapters.md). Read it before you add a part type, a native tool kind or a capability gate to an adapter.

- Map each part type in its own method, called from one exhaustive dispatch per message kind. An arm of one statement stays inline. A new part type adds one arm, never a branch nested in the mapping loop.
- Keep request-wide mapping state in a private dataclass that holds data only, unless a subclass overrides its methods.
- Map each response wire item in one function, called from both `_process_response` and the stream.
- Lower a part type most APIs can't render in `Model.prepare_messages`. An adapter that doesn't render it raises `_unprepared_part_error(part)` in one arm.
- Map native tool parts through one table per adapter, from `kind` to wire name.

## `TestModel`

Changes to the tool-call arguments and text `TestModel` generates are test scaffolding, not application behavior, so the "be scoped to the problem you are solving" and "leave behavior unchanged" requirements in the root `AGENTS.md` don't apply to them. A PR may change these values beyond the schema it was opened for, and may fold in fixes for other schemas `TestModel` crashes on or generates invalid data for, each fix with a test that fails on `main`. Arguments that are valid for their schema on `main` must stay valid, and a run must not newly crash: either is a regression. A changed value in a run that succeeds on `main` is a compatibility impact under [agent_docs/api-design.md](../../../agent_docs/api-design.md): add the `compatibility impact` label and a `[!WARNING]` section whose migration is updating snapshots, or pinning values with `custom_output_text`, `custom_output_args` or `FunctionModel`. Every other requirement still applies, and the exemption does not extend to `TestModel`'s parameters, its tool-call ids, how it estimates usage (usage that moves because the arguments or text changed is covered), its tool-calling flow (which tools it calls, on which request, and how it answers retry prompts), or `FunctionModel`.


→ `grep`

```
pattern: ModelFallback|UsageLimits|ModelSettings|FallbackExceptionGroup|RunTimedOut|ModelRequestTimeout|ContentFilterError|'ModelRequestAttempt'
path: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/__init__.py
```

```
Found 17 matches
~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/__init__.py:
  Line 7:     AgentModelSettings,

  Line 44:     FallbackExceptionGroup,

  Line 61:     ModelRequestTimeout,

  Line 73:     RunTimedOut,

  Line 169:     ModelSettingsDeltaEvent,

  Line 170:     ModelSettingsDeltaPart,

  Line 256: from .settings import ModelSettings, ToolChoice, ToolOrOutput

  Line 287: from .usage import RequestUsage, RunUsage, UsageLimits

  Line 295:     'AgentModelSettings',

  Line 355:     'ModelRequestTimeout',

  Line 358:     'FallbackExceptionGroup',

  Line 362:     'RunTimedOut',

  Line 453:     'ModelRequestAttempt',

  Line 463:     'ModelSettingsDeltaEvent',

```

… 5 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/agent/__init__.py
offset: 560
limit: 65
```

```
Read file ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/agent/__init__.py, lines 560-624
560:     """The source to attribute one of the agent's configured instructions to.
561: 
562:     Only the literal instructions the agent was built with are addressed by the agent's own key: an
563:     instruction function becomes addressable when `@agent.instructions(name=...)` names it, or when it
564:     returns an `InstructionPart` with a `name`, so a bare callable speaks for nobody and stays
565:     unidentified.
566:     """
567:     return _messages.AgentInstructionSource() if isinstance(instruction, (str, _messages.InstructionPart)) else None
568: 
569: 
570: def _run_instruction_source(instruction: _instructions.AgentInstruction[Any]) -> _messages.InstructionSource | None:
571:     """The source to attribute one of the instructions passed to a single run to.
572: 
573:     Only a named `InstructionPart` is addressed, as `'run:<name>'`, so the same block passed to a later
574:     run of the conversation can append its changes. Anything unnamed stays unidentified: nothing says a
575:     later run's unnamed text is the same block.
576:     """
577:     if isinstance(instruction, _messages.InstructionPart) and instruction.name is not None:
578:         return _messages.RunInstructionSource()
579:     return None
580: 
581: 
582: def _normalize_agent_retries(retries: AgentRetries, *, default: int = 1) -> _ResolvedAgentRetries:
583:     """Resolve normalized retry overrides into concrete retry budgets.
584: 
585:     Missing keys in an `AgentRetries` dict fall back to `default`, so internal code can work with a
586:     single concrete shape.
587:     """
588:     return _ResolvedAgentRetries(tools=retries.get('tools', default), output=retries.get('output', default))
```

… 37 more lines

→ `grep`

```
pattern: class AgentRetries|AgentRetries =
path: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai
```

```
No matches found
```

→ `grep`

```
pattern: AgentRetries
path: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai
include: *.py
limit: 10
```

```
Found 2 matches
~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/__init__.py:
  Line 8:     AgentRetries,

  Line 296:     'AgentRetries',
```

→ `grep`

```
pattern: AgentRetries
path: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/agent
limit: 10
```

```
No matches found
```

→ `shell`

```
command: grep -rn "class AgentRetries\|^AgentRetries\|AgentRetries = \|AgentRetries(" --include=*.py . | head -20
workdir: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai
```

```
./agent/abstract.py:120:class AgentRetries(TypedDict, total=False):
./agent/__init__.py:588:    return _ResolvedAgentRetries(tools=retries.get('tools', default), output=retries.get('output', default))
./agent/__init__.py:2975:        retry_overrides: AgentRetries = _normalize_agent_retry_overrides(retries) if _utils.is_set(retries) else {}
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/agent/abstract.py
offset: 115
limit: 30
```

```
Read file ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/agent/abstract.py, lines 115-144
115: 
116: AgentModelSettings = ModelSettings | Callable[[RunContext[AgentDepsT]], ModelSettings]
117: """Type alias for agent model settings — a static `ModelSettings` dict, or a callable receiving `RunContext` that returns one dynamically per request."""
118: 
119: 
120: class AgentRetries(TypedDict, total=False):
121:     """Per-category retry budgets for an [`Agent`][pydantic_ai.agent.Agent].
122: 
123:     Pass to `Agent(retries=...)` as a dict to set different budgets per category.
124: 
125:     A bare `int` is shorthand for setting both `tools` and `output` to that value — the same at
126:     every call site (`Agent(retries=N)`, `run()`, `iter()`, `override()`, and a run-time `spec`).
127:     To set only one budget, pass a dict, e.g. `retries={'tools': ...}` or `retries={'output': ...}`.
128: 
129:     Keys:
130:         tools: Default number of retries for tool calls before raising an error. Applies to function
131:             tools, output tools, and MCP tools, unless a more specific per-tool or per-toolset limit
132:             is set.
133:         output: Maximum number of retries for output validation. On the text path
134:             this is a global per-run budget; on the tool path it is the default
135:             per-tool `max_retries` for each output tool, overridable via
136:             [`ToolOutput(max_retries=...)`][pydantic_ai.output.ToolOutput.max_retries].
137:     """
138: 
139:     tools: int
140:     output: int
141: 
142: 
143: class CompactionOptions(TypedDict, total=False):
```

… 2 more lines

→ `write`

```
path: /tmp/pai-probe.zPctM2/common.py
content: """Shared fixtures for the probes: the spec's Verdict, a frozen deps dataclass, and fake model helpers."""

from __future__ import annotations

import asyncio
import time
import traceback
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, Field

from pydantic_ai import Agent, ModelRetry, RunContext
from pydantic_ai.capabilities import ModelFallback
from pydantic_ai.messages import ModelMessage, ModelResponse, TextPart, ToolCallPart
from pydantic_ai.models.function import AgentInfo, FunctionModel
from pydantic_ai.settings import ModelSettings
from pydantic_ai.usage import UsageLimits


… 90 more lines
```

```
Created file successfully: /tmp/pai-probe.zPctM2/common.py
```

→ `write`

```
path: /tmp/pai-probe.zPctM2/q01_construction.py
content: import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import *  # noqa: E402,F403

import pydantic_ai  # noqa: E402

print("pydantic_ai", pydantic_ai.__version__)


def answer(messages, info):
    return call_output(info, GOOD)


primary = FunctionModel(answer, model_name="claude-sonnet-5-5 (simulated)")
fallback = FunctionModel(answer, model_name="claude-haiku-5-5 (simulated)")

# The spec's construction, as written.
agent = Agent(
… 41 more lines
```

```
Created file successfully: /tmp/pai-probe.zPctM2/q01_construction.py
```

→ `shell`

```
command: uv run --project ~/projects/proxify-hackathon-2026 --locked python -I q01_construction.py 2>&1 | tail -40
workdir: /tmp/pai-probe.zPctM2
timeout: 180000
```

```
pydantic_ai 2.79.0
Traceback (most recent call last):
  File "/private/tmp/pai-probe.zPctM2/q01_construction.py", line 20, in <module>
    agent = Agent(
            ^^^^^
NameError: name 'Agent' is not defined
```

→ `edit`

```
path: /tmp/pai-probe.zPctM2/common.py
oldString:     "AgentInfo", "BAD",
newString:     "Agent", "AgentInfo", "BAD",
```

```
error: Could not find oldString in /tmp/pai-probe.zPctM2/common.py. It must match exactly, including whitespace and indentation.
```

→ `shell`

```
command: uv run --project ~/projects/proxify-hackathon-2026 --locked python -I q01_construction.py 2>&1 | tail -40
workdir: /tmp/pai-probe.zPctM2
timeout: 180000
```

```
pydantic_ai 2.79.0
Traceback (most recent call last):
  File "/private/tmp/pai-probe.zPctM2/q01_construction.py", line 20, in <module>
    agent = Agent(
            ^^^^^
NameError: name 'Agent' is not defined
```

→ `grep`

```
pattern: AgentInfo", "BAD
path: /tmp/pai-probe.zPctM2/common.py
literal: true
```

```
No matches found
```

→ `read`

```
path: /tmp/pai-probe.zPctM2/common.py
offset: 95
```

```
Read file /tmp/pai-probe.zPctM2/common.py, lines 95-145
95:         "body",
96:         "retry_after",
97:     ):
98:         if hasattr(e, attr):
99:             print(f"{indent}.{attr}={getattr(e, attr)!r}")
100:     if e.__cause__ is not None:
101:         print(f"{indent}__cause__={type(e.__cause__).__name__}: {e.__cause__!s}"[:300])
102:     if isinstance(e, BaseExceptionGroup):
103:         print(f"{indent}.exceptions ({len(e.exceptions)}):")
104:         for sub in e.exceptions:
105:             show_exc(sub, indent + "    ")
106:         attempts = getattr(e, "attempts", None)
107:         print(
108:             f"{indent}.attempts type={type(attempts).__name__} len={len(attempts) if attempts is not None else None}"
109:         )
110:         for a in attempts or ():
111:             print(f"{indent}    {a!r}")
112: 
113: 
114: def requests_of(messages: list[ModelMessage]) -> int:
115:     return sum(isinstance(m, ModelResponse) for m in messages)
116: 
117: 
118: __all__ = [
119:     "AgentInfo",
120:     "BAD",
121:     "CTX",
122:     "Citation",
123:     "Ctx",
```

… 22 more lines

→ `edit`

```
path: /tmp/pai-probe.zPctM2/common.py
oldString: __all__ = [
    "AgentInfo",
newString: __all__ = [
    "Agent",
    "AgentInfo",
```

```
Edited /tmp/pai-probe.zPctM2/common.py (1 replacement)
```

→ `shell`

```
command: uv run --project ~/projects/proxify-hackathon-2026 --locked python -I q01_construction.py 2>&1 | tail -40
workdir: /tmp/pai-probe.zPctM2
timeout: 180000
```

```
                 pydantic-ai v2.79.0 • Python 3.13.4

      / \        agent: agent • model: function:claude-sonnet-5-5 (simulated) • output: Verdict
     /   \         tools: 0 • capabilities: 1
   /___.___\
  /    |    \    observability: off — see every model and tool call live, with cost
/      |      \    set it up free with Pydantic Logfire: uvx logfire-cli wizard --task pydantic-ai
`---.._|_..---'    or use any OpenTelemetry backend: https://pydantic.dev/docs/ai/logfire/#otel

                 goes away once observability is on — or PYDANTIC_AI_NO_BANNER=1
pydantic_ai 2.79.0
constructed: Agent
output: outcome='pass' demonstrated_level=3 reasoning='ok' citations=[Citation(path='app.py', line=1, quote='def f():')] strengths=[] gaps=[] next_micro_task='x'
model_name: claude-sonnet-5-5 (simulated) failed_attempts: None
agent._max_output_retries: 2 agent._max_tool_retries: 1
output toolset max_retries: 2
retries=2: ok, output=2, tools=2
retries={'output': 2}: ok, output=2, tools=1
retries={'tools': 1}: ok, output=1, tools=1
retries={}: ok, output=1, tools=1
retries=None: ok, output=1, tools=1
retries={'outputs': 2}: ok, output=1, tools=1
retries='2': AttributeError: 'str' object has no attribute 'copy'
retries=2.0: AttributeError: 'float' object has no attribute 'copy'
capabilities=[] ok: pass
ModelFallback(): UserError `ModelFallback` requires at least one model to fall back to.
ModelFallback(None) constructed; run: pass
```

→ `shell`

```
command: grep -rn "PYDANTIC_AI_NO_BANNER" --include=*.py . | head; grep -rn "def _should_show_banner\|isatty\|sys.stderr\|sys.stdout" _display.py | head -30
workdir: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai
```

```
./__init__.py:597:Set it to `False` before the first agent run; `PYDANTIC_AI_NO_BANNER` does the same from the
./_display.py:92:_HIDE_LINE = 'goes away once observability is on — or PYDANTIC_AI_NO_BANNER=1'
./_display.py:292:        or 'PYDANTIC_AI_NO_BANNER' in os.environ
_display.py:392:    stderr = sys.stderr
_display.py:421:        # Written to the stream that was checked, rather than to whatever `sys.stderr` is by now.
_display.py:459:    `sys.stderr` is `None` under `pythonw` and in some frozen and embedded interpreters, where
_display.py:464:        return sys.stderr is not None and sys.stderr.isatty()
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/_display.py
offset: 270
limit: 200
```

```
Read file ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/_display.py, lines 270-469
270:             return not below_event_loop
271:         elif not filename.startswith(stdlib_dirs):
272:             return False
273:         frame = frame.f_back
274:     return False
275: 
276: 
277: @cache
278: def _stdlib_dirs() -> tuple[str, ...]:
279:     """Where the standard library lives, whose frames (`asyncio`, `contextlib`) are passed over like ours."""
280:     paths = sysconfig.get_paths()
281:     return tuple(os.path.join(paths[key], '') for key in ('stdlib', 'platstdlib'))
282: 
283: 
284: def _banner_suppressed() -> bool:
285:     """Whether the user or the environment has asked not to be shown the banner."""
286:     # Read from the package rather than kept here, so that setting `pydantic_ai.BANNER_ENABLED` is
287:     # what turns the banner off. Imported at call time for the same reason as in `_version_line`.
288:     from . import BANNER_ENABLED
289: 
290:     return (
291:         not BANNER_ENABLED
292:         or 'PYDANTIC_AI_NO_BANNER' in os.environ
293:         or 'CI' in os.environ
294:         # A test run is nobody's first run, and its output is captured and read back only when
295:         # something fails. Without this, an agent running a suite would attach a banner to whichever
296:         # test happened to go first.
297:         or 'PYTEST_VERSION' in os.environ
298:     )
```

… 172 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/__init__.py
offset: 585
limit: 30
```

```
Read file ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/__init__.py, lines 585-603
585:     'AgentRunEvents',
586:     'AgentRunResult',
587:     'AgentRunResultEvent',
588:     'CompactionRunResult',
589:     'Conversation',
590:     'ConversationTypeAdapter',
591: )
592: __version__ = _metadata_version('pydantic_ai_slim')
593: 
594: BANNER_ENABLED = True
595: """Whether the first-run banner may be shown, for a program that would rather own its output.
596: 
597: Set it to `False` before the first agent run; `PYDANTIC_AI_NO_BANNER` does the same from the
598: environment. Neither is needed to keep the banner out of an application's way: it is only ever shown
599: once per process, to a terminal or a coding agent, and never at all once instrumentation is
600: configured, under `pytest`, in CI, or for a run an installed package (a library or platform built
601: on Pydantic AI) starts by calling the agent itself. A library that hands runs to a framework or task
602: of its own may still want to set it.
603: """
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/_display.py
offset: 150
limit: 125
```

```
Read file ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/_display.py, lines 150-274
150: """What an agent this table doesn't know can set to announce itself, the value naming it."""
151: 
152: _UNNAMED_AGENT_VALUES = frozenset({'1', 'true', 'yes'})
153: """Values of those that say an agent is present without saying which."""
154: 
155: 
156: class BannerDisplay(Protocol):
157:     """Displays the banner for a run, once it knows what the agent alone couldn't say."""
158: 
159:     def __call__(self, *, model: str, tools: int) -> None: ...
160: 
161: 
162: def banner_pending() -> bool:
163:     """Whether a banner could still be shown in this process.
164: 
165:     Asked before gathering what a banner would say, on a path every agent run takes, so it stays
166:     down to reading a flag and the environment. Once a banner has been shown — or turned away for
167:     a reason a process doesn't change its mind about — the claim is spent and this stays False.
168:     """
169:     return not _banner_displayed and not _banner_suppressed()
170: 
171: 
172: def banner_available(*, is_terminal: bool) -> bool:
173:     """Whether this process still owes the user a banner, claiming it for the caller if so.
174: 
175:     Every would-be display asks this, so that the claim is spent last — only once a banner is
176:     actually about to be shown, and never by a caller that was going to be turned away anyway.
177: 
178:     Args:
```

… 97 more lines

→ `write`

```
path: /tmp/pai-probe.zPctM2/q02_validator.py
content: import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import pydantic_ai  # noqa: E402

pydantic_ai.BANNER_ENABLED = False
from common import *  # noqa: E402,F403

from pydantic_ai import capture_run_messages  # noqa: E402
from pydantic_ai.messages import ModelRequest  # noqa: E402

calls: list[str] = []


def invalid_once(messages, info):
    calls.append("call")
    return call_output(info, BAD if len(calls) == 1 else GOOD)


… 40 more lines
```

```
Created file successfully: /tmp/pai-probe.zPctM2/q02_validator.py
```

→ `shell`

```
command: uv run --project ~/projects/proxify-hackathon-2026 --locked python -I q02_validator.py 2>&1 | tail -60
workdir: /tmp/pai-probe.zPctM2
timeout: 180000
```

```
== invalid once, then valid ==
output.outcome: pass | model calls: 2 | usage.requests: 2
  request part: UserPromptPart 'hi'
  request part: ToolReturnPart 'Your citations must quote the numbered evidence exactly: app.py:999 is not in the evidence'
  request part: ToolReturnPart 'Final result processed.'
== always invalid, retries={'output': 2} ==
type=pydantic_ai.exceptions.UnexpectedModelBehavior mro(pydantic_ai)=['UnexpectedModelBehavior', 'AgentRunError']
str='Exceeded maximum output retries (2)'
.message='Exceeded maximum output retries (2)'
.body=None
__cause__=ModelRetry: Your citations must quote the numbered evidence exactly: app.py:999 is not in the evidence
__cause__ type: ModelRetry | __context__: NoneType
model calls: 3 | responses in captured history: 3
== always invalid, retries default (none given) ==
UnexpectedModelBehavior | Exceeded maximum output retries (1) | model calls: 2
```

→ `write`

```
path: /tmp/pai-probe.zPctM2/q03_function_model.py
content: import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import pydantic_ai  # noqa: E402

pydantic_ai.BANNER_ENABLED = False
from common import *  # noqa: E402,F403

seen: dict[str, object] = {}


def answer(messages, info: AgentInfo):
    seen["output_tools"] = [(t.name, t.kind) for t in info.output_tools]
    seen["allow_text_output"] = info.allow_text_output
    seen["model_settings"] = info.model_settings
    seen["instructions"] = info.instructions
    return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, GOOD)])


… 24 more lines
```

```
Created file successfully: /tmp/pai-probe.zPctM2/q03_function_model.py
```

→ `shell`

```
command: uv run --project ~/projects/proxify-hackathon-2026 --locked python -I q03_function_model.py 2>&1 | tail -60
workdir: /tmp/pai-probe.zPctM2
timeout: 180000
```

```
fake.model_name: claude-sonnet-5-5 (simulated) | fake.system: function | fake.model_id: function:claude-sonnet-5-5 (simulated)
info.output_tools: [('final_result', 'output')]
info.allow_text_output: False
info.model_settings: {'request_timeout': 0.5, 'max_tokens': 1200, 'temperature': 0.0}
info.instructions: You review code.
result.response.model_name: claude-sonnet-5-5 (simulated)
result.response.model_id: function:claude-sonnet-5-5 (simulated)
result.response.provider_name: None
result.response.failed_attempts: None
output: Verdict pass
json-string args: needs_work
default name: function:answer:
```

→ `write`

```
path: /tmp/pai-probe.zPctM2/q04_fallback_ok.py
content: import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import pydantic_ai  # noqa: E402

pydantic_ai.BANNER_ENABLED = False
from common import *  # noqa: E402,F403

from pydantic_ai.exceptions import ModelAPIError  # noqa: E402

PRIMARY = "claude-sonnet-5-5 (simulated)"


def down(messages, info):
    raise ModelAPIError(model_name=PRIMARY, message="simulated outage")


def answer(messages, info):
    return call_output(info, GOOD)
… 27 more lines
```

```
Created file successfully: /tmp/pai-probe.zPctM2/q04_fallback_ok.py
```

→ `shell`

```
command: uv run --project ~/projects/proxify-hackathon-2026 --locked python -I q04_fallback_ok.py 2>&1 | tail -60
workdir: /tmp/pai-probe.zPctM2
timeout: 180000
```

```
constructed: ModelAPIError('simulated outage') | .model_name: claude-sonnet-5-5 (simulated) | .message: simulated outage | str: simulated outage
output.outcome: pass
response.model_name: claude-haiku-5-5 | response.model_id: function:claude-haiku-5-5
failed_attempts type: list len: 1
   pydantic_ai.messages.ModelRequestAttempt ModelRequestAttempt(model_name='claude-sonnet-5-5 (simulated)', provider_name='function', outcome='error', error='ModelAPIError: simulated outage', timestamp=datetime.datetime(2026, 12, 7, 11, 11, 22, 429851, tzinfo=datetime.timezone.utc), duration=datetime.timedelta(microseconds=669))
   .model_name: claude-sonnet-5-5 (simulated) | .provider_name: function | .outcome: error | .error: ModelAPIError: simulated outage | .kind: fallback | .duration: 0:00:00.000669 | .usage: None
usage.requests: 1
RuntimeError on primary -> RuntimeError bug in fake
```

→ `write`

```
path: /tmp/pai-probe.zPctM2/q05_fallback_both_fail.py
content: import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import pydantic_ai  # noqa: E402

pydantic_ai.BANNER_ENABLED = False
from common import *  # noqa: E402,F403

from pydantic_ai import capture_run_messages  # noqa: E402
from pydantic_ai.exceptions import FallbackExceptionGroup, ModelAPIError  # noqa: E402


def down(name):
    def fn(messages, info):
        raise ModelAPIError(name, f"{name} is down")

    return fn


… 33 more lines
```

```
Created file successfully: /tmp/pai-probe.zPctM2/q05_fallback_both_fail.py
```

→ `shell`

```
command: uv run --project ~/projects/proxify-hackathon-2026 --locked python -I q05_fallback_both_fail.py 2>&1 | tail -60
workdir: /tmp/pai-probe.zPctM2
timeout: 180000
```

```
isinstance ExceptionGroup: True | AgentRunError? False
str(e): 'All models from ModelFallback failed (2 sub-exceptions)' | e.message: 'All models from ModelFallback failed'
type=pydantic_ai.exceptions.FallbackExceptionGroup mro(pydantic_ai)=['FallbackExceptionGroup']
str='All models from ModelFallback failed (2 sub-exceptions)'
.message='All models from ModelFallback failed'
.exceptions (2):
    type=pydantic_ai.exceptions.ModelAPIError mro(pydantic_ai)=['ModelAPIError', 'AgentRunError']
    str='claude-sonnet-5-5 (simulated) is down'
    .message='claude-sonnet-5-5 (simulated) is down'
    .model_name='claude-sonnet-5-5 (simulated)'
    .body=None
    .retry_after=None
    type=pydantic_ai.exceptions.ModelAPIError mro(pydantic_ai)=['ModelAPIError', 'AgentRunError']
    str='claude-haiku-5-5 (simulated) is down'
    .message='claude-haiku-5-5 (simulated) is down'
    .model_name='claude-haiku-5-5 (simulated)'
    .body=None
    .retry_after=None
.attempts type=list len=2
    ModelRequestAttempt(model_name='claude-sonnet-5-5 (simulated)', provider_name='function', outcome='error', error='ModelAPIError: claude-sonnet-5-5 (simulated) is down', timestamp=datetime.datetime(2026, 12, 7, 11, 11, 46, 599907, tzinfo=datetime.timezone.utc), duration=datetime.timedelta(microseconds=519))
    ModelRequestAttempt(model_name='claude-haiku-5-5 (simulated)', provider_name='function', outcome='error', error='ModelAPIError: claude-haiku-5-5 (simulated) is down', timestamp=datetime.datetime(2026, 12, 7, 11, 11, 46, 600834, tzinfo=datetime.timezone.utc), duration=datetime.timedelta(microseconds=342))
per exception -> (model_name, message): [('claude-sonnet-5-5 (simulated)', 'claude-sonnet-5-5 (simulated) is down'), ('claude-haiku-5-5 (simulated)', 'claude-haiku-5-5 (simulated) is down')]
per attempt -> (model_name, error): [('claude-sonnet-5-5 (simulated)', 'ModelAPIError: claude-sonnet-5-5 (simulated) is down'), ('claude-haiku-5-5 (simulated)', 'ModelAPIError: claude-haiku-5-5 (simulated) is down')]
attempts is tuple/list: <class 'list'>
e.__cause__: None | e.__context__: claude-haiku-5-5 (simulated) is down
responses in captured history: 0
match: FallbackExceptionGroup arm
except* ModelAPIError caught group type: ExceptionGroup 2
```

→ `write`

```
path: /tmp/pai-probe.zPctM2/q06_timeouts.py
content: import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import pydantic_ai  # noqa: E402

pydantic_ai.BANNER_ENABLED = False
from common import *  # noqa: E402,F403

from pydantic_ai.exceptions import ModelAPIError, ModelRequestTimeout, ModelTimeoutError  # noqa: E402

P, F = "claude-sonnet-5-5 (simulated)", "claude-haiku-5-5 (simulated)"
TIMEOUT = 0.5
ms = ModelSettings(request_timeout=TIMEOUT, max_tokens=1200, temperature=0.0)


def slow(seconds):
    async def fn(messages, info):
        await asyncio.sleep(seconds)
        return call_output(info, GOOD)
… 36 more lines
```

```
Created file successfully: /tmp/pai-probe.zPctM2/q06_timeouts.py
```

→ `shell`

```
command: uv run --project ~/projects/proxify-hackathon-2026 --locked python -I q06_timeouts.py 2>&1 | tail -80
workdir: /tmp/pai-probe.zPctM2
timeout: 180000
```

```
== async sleep 1.5 s, request_timeout 0.5, no fallback ==
  type=pydantic_ai.exceptions.ModelRequestTimeout mro(pydantic_ai)=['ModelRequestTimeout', 'ModelAPIError', 'AgentRunError']
  str="Request to model 'claude-sonnet-5-5 (simulated)' timed out after 0.5 seconds"
  .message="Request to model 'claude-sonnet-5-5 (simulated)' timed out after 0.5 seconds"
  .model_name='claude-sonnet-5-5 (simulated)'
  .timeout=0.5
  .setting='request_timeout'
  .body=None
  .retry_after=None
  isinstance ModelAPIError: True | ModelTimeoutError: False
  elapsed: 0.51 s
== async sleep 1.5 s both, with fallback ==
  type=pydantic_ai.exceptions.FallbackExceptionGroup mro(pydantic_ai)=['FallbackExceptionGroup']
  str='All models from ModelFallback failed (2 sub-exceptions)'
  .message='All models from ModelFallback failed'
  .exceptions (2):
      type=pydantic_ai.exceptions.ModelRequestTimeout mro(pydantic_ai)=['ModelRequestTimeout', 'ModelAPIError', 'AgentRunError']
      str="Request to model 'claude-sonnet-5-5 (simulated)' timed out after 0.5 seconds"
      .message="Request to model 'claude-sonnet-5-5 (simulated)' timed out after 0.5 seconds"
      .model_name='claude-sonnet-5-5 (simulated)'
      .timeout=0.5
      .setting='request_timeout'
      .body=None
      .retry_after=None
      type=pydantic_ai.exceptions.ModelRequestTimeout mro(pydantic_ai)=['ModelRequestTimeout', 'ModelAPIError', 'AgentRunError']
      str="Request to model 'claude-haiku-5-5 (simulated)' timed out after 0.5 seconds"
      .message="Request to model 'claude-haiku-5-5 (simulated)' timed out after 0.5 seconds"
      .model_name='claude-haiku-5-5 (simulated)'
      .timeout=0.5
      .setting='request_timeout'
```

… 39 more lines

→ `write`

```
path: /tmp/pai-probe.zPctM2/q07_run_timeout.py
content: import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import pydantic_ai  # noqa: E402

pydantic_ai.BANNER_ENABLED = False
from common import *  # noqa: E402,F403

from pydantic_ai.exceptions import RunCancelled, RunTimedOut  # noqa: E402

P, F = "claude-sonnet-5-5 (simulated)", "claude-haiku-5-5 (simulated)"


def slow(seconds):
    async def fn(messages, info):
        await asyncio.sleep(seconds)
        return call_output(info, GOOD)

    return fn
… 38 more lines
```

```
Created file successfully: /tmp/pai-probe.zPctM2/q07_run_timeout.py
```

→ `shell`

```
command: uv run --project ~/projects/proxify-hackathon-2026 --locked python -I q07_run_timeout.py 2>&1 | tail -80
workdir: /tmp/pai-probe.zPctM2
timeout: 180000
```

```
== run timeout 0.5, model sleeps 2, no request_timeout ==
  type=pydantic_ai.exceptions.RunTimedOut mro(pydantic_ai)=['RunTimedOut', 'RunCancelled', 'AgentRunError']
  str='The agent run timed out.'
  .message='The agent run timed out.'
  __cause__=CancelledError: 
  isinstance RunCancelled: True | TimeoutError: True
  .usage: RunUsage() | .run_id set: True | messages: 1
  elapsed: 0.50 s
== spec ratio: request_timeout 0.4, run timeout 1.0, both sleep 1.4 ==
  type=pydantic_ai.exceptions.FallbackExceptionGroup mro(pydantic_ai)=['FallbackExceptionGroup']
  str='All models from ModelFallback failed (2 sub-exceptions)'
  .message='All models from ModelFallback failed'
  .exceptions (2):
      type=pydantic_ai.exceptions.ModelRequestTimeout mro(pydantic_ai)=['ModelRequestTimeout', 'ModelAPIError', 'AgentRunError']
      str="Request to model 'claude-sonnet-5-5 (simulated)' timed out after 0.4 seconds"
      .message="Request to model 'claude-sonnet-5-5 (simulated)' timed out after 0.4 seconds"
      .model_name='claude-sonnet-5-5 (simulated)'
      .timeout=0.4
      .setting='request_timeout'
      .body=None
      .retry_after=None
      type=pydantic_ai.exceptions.ModelRequestTimeout mro(pydantic_ai)=['ModelRequestTimeout', 'ModelAPIError', 'AgentRunError']
      str="Request to model 'claude-haiku-5-5 (simulated)' timed out after 0.4 seconds"
      .message="Request to model 'claude-haiku-5-5 (simulated)' timed out after 0.4 seconds"
      .model_name='claude-haiku-5-5 (simulated)'
      .timeout=0.4
      .setting='request_timeout'
      .body=None
      .retry_after=None
  .attempts type=list len=2
```

… 12 more lines

→ `shell`

```
command: grep -rn "The agent run timed out" --include=*.py . | head; grep -rn "RunTimedOut(" --include=*.py . | head
workdir: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai
```

```
./ui/vercel_ai/_event_stream.py:246:            yield AbortChunk(reason='The agent run timed out.')
./agent/__init__.py:5413:                raise self._run_cancelled('The agent run timed out in a nested run.', timed_out=True) from exc
./agent/__init__.py:5419:                    raise self._run_cancelled('The agent run timed out.', timed_out=True) from exc
./durable_exec/_toolset.py:691:            raise RunTimedOut(result.message)
./exceptions.py:563:class RunTimedOut(RunCancelled, TimeoutError):
```

→ `write`

```
path: /tmp/pai-probe.zPctM2/q08_refusal.py
content: import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import pydantic_ai  # noqa: E402

pydantic_ai.BANNER_ENABLED = False
from common import *  # noqa: E402,F403

from pydantic_ai import capture_run_messages  # noqa: E402
from pydantic_ai.exceptions import ContentFilterError, ModelAPIError, UnexpectedModelBehavior  # noqa: E402

P, F = "claude-sonnet-5-5 (simulated)", "claude-haiku-5-5 (simulated)"
calls: list[str] = []


def refuse(name):
    def fn(messages, info):
        calls.append(name)
        return ModelResponse(parts=[], finish_reason="content_filter")
… 67 more lines
```

```
Created file successfully: /tmp/pai-probe.zPctM2/q08_refusal.py
```

→ `shell`

```
command: uv run --project ~/projects/proxify-hackathon-2026 --locked python -I q08_refusal.py 2>&1 | tail -150
workdir: /tmp/pai-probe.zPctM2
timeout: 180000
```

```
== refusal, no fallback ==
  type=pydantic_ai.exceptions.ContentFilterError mro(pydantic_ai)=['ContentFilterError', 'UnexpectedModelBehavior', 'AgentRunError']
  str='Content filter triggered., body:\n[\n  {\n    "parts": [],\n    "usage": {\n      "input_tokens": 51,\n      "cache_write_tokens": 0,\n      "cache_write_1h_tokens": 0,\n      "cache_read_tokens": 0,\n      "output_tokens": 0,\n      "output_reasoning_tokens": 0,\n      "input_audio_tokens": 0,\n      "cache_audio_read_tokens": 0,\n      "output_audio_tokens": 0,\n      "audio_seconds": 0.0,\n      "details": {},\n      "cost": null\n    },\n    "model_name": "claude-sonnet-5-5 (simulated)",\n    "model_id": "function:claude-sonnet-5-5 (simulated)",\n    "timestamp": "2026-12-07T11:13:46.904602Z",\n    "request_timestamp": "2026-12-07T11:13:46.904248Z",\n    "duration": "PT0.000489S",\n    "kind": "response",\n    "provider_name": null,\n    "provider_url": null,\n    "pricing_provider": null,\n    "canonical_system": null,\n    "provider_details": null,\n    "provider_response_id": null,\n    "finish_reason": "content_filter",\n    "run_id": "01a25035-b58c-7734-a787-d4caae85d883",\n    "conversation_id": "01a25035-b58c-7734-a787-d4cbceeedcac",\n    "metadata": null,\n    "workspace_ref": null,\n    "history_digest": null,\n    "failed_attempts": null,\n    "state": "complete"\n  }\n]'
  .message='Content filter triggered.'
  .body='[\n  {\n    "parts": [],\n    "usage": {\n      "input_tokens": 51,\n      "cache_write_tokens": 0,\n      "cache_write_1h_tokens": 0,\n      "cache_read_tokens": 0,\n      "output_tokens": 0,\n      "output_reasoning_tokens": 0,\n      "input_audio_tokens": 0,\n      "cache_audio_read_tokens": 0,\n      "output_audio_tokens": 0,\n      "audio_seconds": 0.0,\n      "details": {},\n      "cost": null\n    },\n    "model_name": "claude-sonnet-5-5 (simulated)",\n    "model_id": "function:claude-sonnet-5-5 (simulated)",\n    "timestamp": "2026-12-07T11:13:46.904602Z",\n    "request_timestamp": "2026-12-07T11:13:46.904248Z",\n    "duration": "PT0.000489S",\n    "kind": "response",\n    "provider_name": null,\n    "provider_url": null,\n    "pricing_provider": null,\n    "canonical_system": null,\n    "provider_details": null,\n    "provider_response_id": null,\n    "finish_reason": "content_filter",\n    "run_id": "01a25035-b58c-7734-a787-d4caae85d883",\n    "conversation_id": "01a25035-b58c-7734-a787-d4cbceeedcac",\n    "metadata": null,\n    "workspace_ref": null,\n    "history_digest": null,\n    "failed_attempts": null,\n    "state": "complete"\n  }\n]'
  isinstance UnexpectedModelBehavior: True | ModelAPIError: False
  model calls: ['claude-sonnet-5-5 (simulated)'] | responses in history: 1
== refusal, fallback refuses too ==
  type=pydantic_ai.exceptions.FallbackExceptionGroup mro(pydantic_ai)=['FallbackExceptionGroup']
  str='All models from ModelFallback failed (1 sub-exception)'
  .message='All models from ModelFallback failed'
  .exceptions (1):
      type=pydantic_ai._fallback.ResponseRejected mro(pydantic_ai)=['ResponseRejected']
      str='2 model response(s) rejected by fallback_on handler'
  .attempts type=list len=2
      ModelRequestAttempt(model_name='claude-sonnet-5-5 (simulated)', provider_name='function', outcome='rejected', timestamp=datetime.datetime(2026, 12, 7, 11, 13, 46, 944455, tzinfo=datetime.timezone.utc), duration=datetime.timedelta(microseconds=1090), usage=RequestUsage(input_tokens=51))
      ModelRequestAttempt(model_name='claude-haiku-5-5 (simulated)', provider_name='function', outcome='rejected', timestamp=datetime.datetime(2026, 12, 7, 11, 13, 46, 945937, tzinfo=datetime.timezone.utc), duration=datetime.timedelta(microseconds=354), usage=RequestUsage(input_tokens=51))
  isinstance UnexpectedModelBehavior: False | ModelAPIError: False
  model calls: ['claude-sonnet-5-5 (simulated)', 'claude-haiku-5-5 (simulated)'] | responses in history: 0
== refusal, fallback answers ==
  succeeded: claude-haiku-5-5 (simulated) | failed_attempts: [ModelRequestAttempt(model_name='claude-sonnet-5-5 (simulated)', provider_name='function', outcome='rejected', timestamp=datetime.datetime(2026, 12, 7, 11, 13, 46, 950732, tzinfo=datetime.timezone.utc), duration=datetime.timedelta(microseconds=526), usage=RequestUsage(input_tokens=51))]
  model calls: ['claude-sonnet-5-5 (simulated)', 'fallback-answer'] | responses in history: 1
== refusal with text, no fallback ==
  type=pydantic_ai.exceptions.UnexpectedModelBehavior mro(pydantic_ai)=['UnexpectedModelBehavior', 'AgentRunError']
  str='Exceeded maximum output retries (2)'
  .message='Exceeded maximum output retries (2)'
  .body=None
  __cause__=ToolRetryError: 1 validation error
__root__
  Invalid JSON: expected ident at line 1 column 2 [type=json_invalid, input_value="I can't help with that."]
```

… 57 more lines

→ `shell`

```
command: grep -n "class ResponseRejected" -A 30 _fallback.py; grep -n "ResponseRejected(" _fallback.py ../pydantic_ai/*.py | head
workdir: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai
```

```
202:class ResponseRejected(Exception):
203-    """Raised within a `FallbackExceptionGroup` when model responses are rejected by a response handler."""
204-
205-    def __init__(self, rejected_count: int):
206-        super().__init__(f'{rejected_count} model response(s) rejected by fallback_on handler')
207-
208-
209-def _is_exception_type(value: Any) -> TypeGuard[type[Exception]]:
210-    """Check if value is a single exception type."""
211-    return isinstance(value, type) and issubclass(value, Exception)
212-
213-
214-def _exception_types_to_handler(exception_types: tuple[type[Exception], ...]) -> ExceptionHandler:
215-    """Create an exception handler from a tuple of exception types."""
216-
217-    def handler(exc: Exception) -> bool:
218-        return isinstance(exc, exception_types)
219-
220-    return handler
221-
222-
223-def has_no_actionable_output(response: ModelResponse) -> bool:
224-    """Whether `response` has nothing the agent can act on: no parts, or only thinking and empty text.
225-
226-    Unless the agent ends the run first, as for a refusal, it sends such a response the retry prompt, or, when the
227-    output type allows `None`, accepts it as `None`.
228-    """
229-    # An empty `TextPart` carries no text output: adapters keep such parts (e.g. when a gateway returns a text item
230-    # with `text: null`) so their IDs round-trip.
231-    return all(isinstance(p, ThinkingPart) or (isinstance(p, TextPart) and not p.content) for p in response.parts)
```

… 5 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/_fallback.py
offset: 300
limit: 110
```

```
Read file ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/_fallback.py, lines 300-409
300:                 if _is_exception_type(item):
301:                     predicates._add_exception_type(item, param=param, judges_settings=judges_settings)
302:                 elif callable(item):
303:                     predicates._add_handler(item)
304:                 else:
305:                     # Types guarantee all items are exception types or callables
306:                     assert_never(item)
307:         else:
308:             assert_never(fallback_on)  # type: ignore[arg-type]  # pyright can't narrow str/bytes exclusion
309: 
310:         if not predicates.exception_handlers and not predicates.response_handlers:
311:             raise UserError(
312:                 f'`{owner}` created with an empty `{param}`: all exceptions will propagate and all responses '
313:                 f'will be accepted. Use `{param}={default}` for the default behavior.'
314:             )
315:         return predicates
316: 
317:     def _add_exception_type(self, exception_type: type[Exception], *, param: str, judges_settings: bool) -> None:
318:         self.exception_handlers.append(_exception_types_to_handler((exception_type,)))
319:         # Only the class itself and its subclasses: `UnexpectedModelBehavior`, `ModelAPIError` or `Exception` doesn't
320:         # name refusals, cut-off or empty responses. `IncompleteToolCall` names only a cut-off tool call, not every
321:         # cut-off response.
322:         if issubclass(exception_type, ContentFilterError):
323:             self.content_filter = True
324:         elif issubclass(exception_type, ModelEmptyResponseError):
325:             self.empty_error_response = True
326:         elif issubclass(exception_type, OutputTokenLimitExceeded) and not issubclass(
327:             exception_type, IncompleteToolCall
328:         ):
```

… 82 more lines

→ `write`

```
path: /tmp/pai-probe.zPctM2/q09_plain_text.py
content: import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import pydantic_ai  # noqa: E402

pydantic_ai.BANNER_ENABLED = False
from common import *  # noqa: E402,F403

from pydantic_ai import capture_run_messages  # noqa: E402
from pydantic_ai.messages import ModelRequest  # noqa: E402

P, F = "claude-sonnet-5-5 (simulated)", "claude-haiku-5-5 (simulated)"
calls: list[str] = []


def text(name):
    def fn(messages, info):
        calls.append(name)
        return ModelResponse(parts=[TextPart("Looks good to me, pass.")])
… 34 more lines
```

```
Created file successfully: /tmp/pai-probe.zPctM2/q09_plain_text.py
```

→ `shell`

```
command: uv run --project ~/projects/proxify-hackathon-2026 --locked python -I q09_plain_text.py 2>&1 | tail -80
workdir: /tmp/pai-probe.zPctM2
timeout: 180000
```

```
== plain text, no fallback ==
  type=pydantic_ai.exceptions.UnexpectedModelBehavior mro(pydantic_ai)=['UnexpectedModelBehavior', 'AgentRunError']
  str='Exceeded maximum output retries (2)'
  .message='Exceeded maximum output retries (2)'
  .body=None
  __cause__=ToolRetryError: 1 validation error
__root__
  Invalid JSON: expected value at line 1 column 1 [type=json_invalid, input_value='Looks good to me, pass.']
  model calls: ['claude-sonnet-5-5 (simulated)', 'claude-sonnet-5-5 (simulated)', 'claude-sonnet-5-5 (simulated)']
  retry part: RetryFeedbackPart 'Your previous response failed the application\'s validation (this is automated feedback, not a message from the user):\n<pyai:validation_errors>\n[{"type":"json_invalid","loc":[],"msg":"Invalid JSON: expected value at line 1 column 1","input":"Looks good to me, pass."}]\n</pyai:validation_errors>'
  retry part: RetryFeedbackPart 'Your previous response failed the application\'s validation (this is automated feedback, not a message from the user):\n<pyai:validation_errors>\n[{"type":"json_invalid","loc":[],"msg":"Invalid JSON: expected value at line 1 column 1","input":"Looks good to me, pass."}]\n</pyai:validation_errors>'
== plain text, fallback configured ==
  type=pydantic_ai.exceptions.UnexpectedModelBehavior mro(pydantic_ai)=['UnexpectedModelBehavior', 'AgentRunError']
  str='Exceeded maximum output retries (2)'
  .message='Exceeded maximum output retries (2)'
  .body=None
  __cause__=ToolRetryError: 1 validation error
__root__
  Invalid JSON: expected value at line 1 column 1 [type=json_invalid, input_value='Looks good to me, pass.']
  model calls: ['claude-sonnet-5-5 (simulated)', 'claude-sonnet-5-5 (simulated)', 'claude-sonnet-5-5 (simulated)']
  retry part: RetryFeedbackPart 'Your previous response failed the application\'s validation (this is automated feedback, not a message from the user):\n<pyai:validation_errors>\n[{"type":"json_invalid","loc":[],"msg":"Invalid JSON: expected value at line 1 column 1","input":"Looks good to me, pass."}]\n</pyai:validation_errors>'
  retry part: RetryFeedbackPart 'Your previous response failed the application\'s validation (this is automated feedback, not a message from the user):\n<pyai:validation_errors>\n[{"type":"json_invalid","loc":[],"msg":"Invalid JSON: expected value at line 1 column 1","input":"Looks good to me, pass."}]\n</pyai:validation_errors>'
== JSON text (no tool call), no fallback ==
  model calls: ['json-text']
```

→ `write`

```
path: /tmp/pai-probe.zPctM2/q09b_output_mode.py
content: import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import pydantic_ai  # noqa: E402

pydantic_ai.BANNER_ENABLED = False
from common import *  # noqa: E402,F403

seen = {}


def json_text(messages, info):
    p = info.model_request_parameters
    seen["output_mode"] = p.output_mode
    seen["allow_text_output"] = p.allow_text_output
    seen["output_tools"] = [t.name for t in p.output_tools]
    seen["output_object"] = p.output_object is not None
    return ModelResponse(parts=[TextPart(json.dumps(GOOD))])
… 11 more lines
```

```
Created file successfully: /tmp/pai-probe.zPctM2/q09b_output_mode.py
```

→ `shell`

```
command: uv run --project ~/projects/proxify-hackathon-2026 --locked python -I q09b_output_mode.py 2>&1 | tail -30
workdir: /tmp/pai-probe.zPctM2
timeout: 180000
```

```
{'output_mode': 'tool', 'allow_text_output': False, 'output_tools': ['final_result'], 'output_object': False}
JSON text accepted as output: Verdict pass | requests: 1
plain ModelProfile: {'output_mode': 'tool', 'allow_text_output': False, 'output_tools': ['final_result'], 'output_object': False} -> pass
```

→ `write`

```
path: /tmp/pai-probe.zPctM2/q10_usage_limits.py
content: import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import pydantic_ai  # noqa: E402

pydantic_ai.BANNER_ENABLED = False
from common import *  # noqa: E402,F403

from pydantic_ai import capture_run_messages  # noqa: E402
from pydantic_ai.exceptions import ModelAPIError  # noqa: E402

P, F = "claude-sonnet-5-5 (simulated)", "claude-haiku-5-5 (simulated)"
calls: list[str] = []


def bad(name):
    def fn(messages, info):
        calls.append(name)
        return call_output(info, BAD)
… 58 more lines
```

```
Created file successfully: /tmp/pai-probe.zPctM2/q10_usage_limits.py
```

→ `shell`

```
command: uv run --project ~/projects/proxify-hackathon-2026 --locked python -I q10_usage_limits.py 2>&1 | tail -80
workdir: /tmp/pai-probe.zPctM2
timeout: 180000
```

```
== validator always fails, no fallback | request_limit=4 ==
  raised: UnexpectedModelBehavior | Exceeded maximum output retries (2)
  calls: ['claude-sonnet-5-5 (simulated)', 'claude-sonnet-5-5 (simulated)', 'claude-sonnet-5-5 (simulated)'] | responses kept: 3
== validator always fails, no fallback | request_limit=3 ==
  raised: UnexpectedModelBehavior | Exceeded maximum output retries (2)
  calls: ['claude-sonnet-5-5 (simulated)', 'claude-sonnet-5-5 (simulated)', 'claude-sonnet-5-5 (simulated)'] | responses kept: 3
== validator always fails, no fallback | request_limit=2 ==
  raised: UsageLimitExceeded | The next request would exceed the request_limit of 2. Consider raising the limit, or see the docs on usage limits for budget-aware patterns: https://pydantic.dev/docs/ai/core-concepts/agent/#usage-lim
  calls: ['claude-sonnet-5-5 (simulated)', 'claude-sonnet-5-5 (simulated)'] | responses kept: 2
== primary raises, fallback answers, validator rejects | request_limit=4 ==
  raised: UnexpectedModelBehavior | Exceeded maximum output retries (2)
  calls: ['claude-sonnet-5-5 (simulated):raise', 'claude-haiku-5-5 (simulated)', 'claude-sonnet-5-5 (simulated):raise', 'claude-haiku-5-5 (simulated)', 'claude-sonnet-5-5 (simulated):raise', 'claude-haiku-5-5 (simulated)'] | responses kept: 3
== primary raises, fallback answers, validator rejects | request_limit=3 ==
  raised: UnexpectedModelBehavior | Exceeded maximum output retries (2)
  calls: ['claude-sonnet-5-5 (simulated):raise', 'claude-haiku-5-5 (simulated)', 'claude-sonnet-5-5 (simulated):raise', 'claude-haiku-5-5 (simulated)', 'claude-sonnet-5-5 (simulated):raise', 'claude-haiku-5-5 (simulated)'] | responses kept: 3
== primary raises, fallback answers, validator rejects | request_limit=2 ==
  raised: UsageLimitExceeded | The next request would exceed the request_limit of 2. Consider raising the limit, or see the docs on usage limits for budget-aware patterns: https://pydantic.dev/docs/ai/core-concepts/agent/#usage-lim
  calls: ['claude-sonnet-5-5 (simulated):raise', 'claude-haiku-5-5 (simulated)', 'claude-sonnet-5-5 (simulated):raise', 'claude-haiku-5-5 (simulated)'] | responses kept: 2
== primary raises, fallback answers, validator rejects | request_limit=1 ==
  raised: UsageLimitExceeded | The next request would exceed the request_limit of 1. Consider raising the limit, or see the docs on usage limits for budget-aware patterns: https://pydantic.dev/docs/ai/core-concepts/agent/#usage-lim
  calls: ['claude-sonnet-5-5 (simulated):raise', 'claude-haiku-5-5 (simulated)'] | responses kept: 1
== primary raises, fallback answers good | request_limit=1 ==
  ok: claude-haiku-5-5 (simulated) | usage.requests: 1 | failed_attempts: 1
  calls: ['claude-sonnet-5-5 (simulated):raise', 'claude-haiku-5-5 (simulated)'] | responses kept: 1
== primary refuses, fallback answers, validator rejects | request_limit=4 ==
  raised: UnexpectedModelBehavior | Exceeded maximum output retries (2)
  calls: ['claude-sonnet-5-5 (simulated):refuse', 'claude-haiku-5-5 (simulated)', 'claude-sonnet-5-5 (simulated):refuse', 'claude-haiku-5-5 (simulated)', 'claude-sonnet-5-5 (simulated):refuse', 'claude-haiku-5-5 (simulated)'] | responses kept: 3
== primary refuses, fallback answers, validator rejects | request_limit=2 ==
  raised: UsageLimitExceeded | The next request would exceed the request_limit of 2. Consider raising the limit, or see the docs on usage limits for budget-aware patterns: https://pydantic.dev/docs/ai/core-concepts/agent/#usage-lim
  calls: ['claude-sonnet-5-5 (simulated):refuse', 'claude-haiku-5-5 (simulated)', 'claude-sonnet-5-5 (simulated):refuse', 'claude-haiku-5-5 (simulated)'] | responses kept: 2
```

… 7 more lines

→ `shell`

```
command: ls models/anthropic/ 2>/dev/null; grep -rn "for_category\|def _map_api_error\|def map_api_error\|APIStatusError" models/anthropic/*.py | head -30
workdir: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai
```

```
__init__.py
_batch.py
_bedrock_count_tokens.py
_betas.py
_cache_control.py
_citations.py
_compaction.py
_computer.py
_containers.py
_deferred_loading.py
_errors.py
_message_passes.py
_native_tools.py
_request_params.py
_response.py
_streaming.py
_thinking_binding.py
_thinking_type.py
_threads.py
AGENTS.md
models/anthropic/__init__.py:137:        APIStatusError,
models/anthropic/__init__.py:1749:            except (APIStatusError, APIConnectionError) as error:
models/anthropic/__init__.py:1765:                    except (APIStatusError, APIConnectionError) as fallback_error:
models/anthropic/__init__.py:1848:        except (APIStatusError, APIConnectionError) as error:
models/anthropic/__init__.py:1882:        except (APIStatusError, APIConnectionError) as error:
models/anthropic/__init__.py:2572:            except (APIStatusError, APIConnectionError) as error:
models/anthropic/_bedrock_count_tokens.py:74:    `.post()` raises the SDK's `APIStatusError` on non-2xx).
models/anthropic/_errors.py:9:from anthropic import APIConnectionError, APIStatusError, APITimeoutError
models/anthropic/_errors.py:56:def status_and_body(error: APIStatusError | APIConnectionError) -> tuple[int, object | None] | None:
models/anthropic/_errors.py:62:    if isinstance(error, APIStatusError):
```

… 3 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/models/anthropic/_errors.py
```

```
Read file ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/models/anthropic/_errors.py, lines 1-239
1: """Mapping Anthropic API errors to Pydantic AI exceptions."""
2: 
3: from __future__ import annotations as _annotations
4: 
5: from collections.abc import Generator
6: from contextlib import contextmanager
7: 
8: import httpx2
9: from anthropic import APIConnectionError, APIStatusError, APITimeoutError
10: 
11: from ... import _model_errors, _utils
12: from ...exceptions import (
13:     ModelAPIError,
14:     ModelContextWindowExceededError,
15:     ModelHTTPError,
16:     ModelOverloadedError,
17:     ModelQuotaExceededError,
18:     ModelRateLimitError,
19:     ModelSchemaTooComplexError,
20: )
21: from .. import (
22:     _suggest_known_model_id_from_provider_error,  # pyright: ignore[reportPrivateUsage]
23: )
24: from .._anthropic_schema_limits import SCHEMA_TOO_COMPLEX_HINT, is_schema_too_complex_error
25: from .._transport_errors import transport_error_message
26: 
27: # https://platform.claude.com/docs/en/api/errors#http-errors
28: ERROR_TYPE_STATUS_CODES = {
29:     'invalid_request_error': 400,
```

… 210 more lines

**Loaded .venv/lib/python3.13/site-packages/pydantic_ai/models/anthropic/AGENTS.md**

Instructions from: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/models/anthropic/AGENTS.md
# pydantic_ai_slim/pydantic_ai/models/anthropic/ Guidelines

These rules add to [`models/AGENTS.md`](../AGENTS.md) and apply to the Anthropic package only.

- Keep `AnthropicModel` one class in `__init__.py`. Put a module-level helper in the `_*.py` submodule whose docstring names its concern. Do not split the class's methods into mixins: a mixin spreads one object's state across files.
- Never import from `__init__.py` at runtime in a submodule. `__init__.py` imports every submodule, so that import is circular. Import the name under `TYPE_CHECKING` instead, as `_streaming.py` does for `AnthropicModelName`.
- Import every submodule inside the `try` block of `__init__.py` that imports the `anthropic` SDK. A missing SDK then raises the install hint, not a bare `ImportError`.
- In a test, patch a name in the module that calls it: `pydantic_ai.models.anthropic.<name>` for a call in `__init__.py`, `pydantic_ai.models.anthropic._streaming.<name>` for a call in `_streaming.py`. Each `from ._x import name` creates its own binding, so a patch on the defining submodule reaches only calls inside that submodule.


→ `write`

```
path: /tmp/pai-probe.zPctM2/q11_http_errors.py
content: import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import pydantic_ai  # noqa: E402

pydantic_ai.BANNER_ENABLED = False
from common import *  # noqa: E402,F403

from pydantic_ai.exceptions import (  # noqa: E402
    FallbackExceptionGroup,
    ModelAPIError,
    ModelAuthenticationError,
    ModelHTTPError,
    ModelRateLimitError,
)

P, F = "claude-sonnet-5-5 (simulated)", "claude-haiku-5-5 (simulated)"


… 67 more lines
```

```
Created file successfully: /tmp/pai-probe.zPctM2/q11_http_errors.py
```

→ `shell`

```
command: uv run --project ~/projects/proxify-hackathon-2026 --locked python -I q11_http_errors.py 2>&1 | tail -80
workdir: /tmp/pai-probe.zPctM2
timeout: 180000
```

```
== FunctionModel raises plain ModelHTTPError(401), no fallback ==
  class=ModelHTTPError (real: pydantic_ai.exceptions.None) | ModelHTTPError=True | ModelAuthenticationError=False | ModelRateLimitError=False
  status_code=401 model_name='claude-sonnet-5-5 (simulated)' retry_after=None
  message="status_code: 401, model_name: claude-sonnet-5-5 (simulated), body: {'error': {'type': 'authentication_error'}}"
  str="status_code: 401, model_name: claude-sonnet-5-5 (simulated), body: {'error': {'type': 'authentication_error'}}"
== FunctionModel raises for_category(ModelAuthenticationError, 401), no fallback ==
  class=ModelAuthenticationError (real: pydantic_ai.exceptions.None) | ModelHTTPError=True | ModelAuthenticationError=True | ModelRateLimitError=False
  status_code=401 model_name='claude-sonnet-5-5 (simulated)' retry_after=None
  message="status_code: 401, model_name: claude-sonnet-5-5 (simulated), body: {'error': {'type': 'authentication_error'}}"
  str="status_code: 401, model_name: claude-sonnet-5-5 (simulated), body: {'error': {'type': 'authentication_error'}}"
== FunctionModel raises for_category(ModelRateLimitError, 429, retry-after: 7), no fallback ==
  class=ModelRateLimitError (real: pydantic_ai.exceptions.None) | ModelHTTPError=True | ModelAuthenticationError=False | ModelRateLimitError=True
  status_code=429 model_name='claude-sonnet-5-5 (simulated)' retry_after=7.0
  message='status_code: 429, model_name: claude-sonnet-5-5 (simulated), body: None'
  str='status_code: 429, model_name: claude-sonnet-5-5 (simulated), body: None'
== 401 on both, with fallback ==
  group: All models from ModelFallback failed ['ModelAuthenticationError', 'ModelAuthenticationError'] ["ModelAuthenticationError: status_code: 401, model_name: claude-sonnet-5-5 (simulated), body: {'error': {'type': 'authentication_error'}}", "ModelAuthenticationError: status_code: 401, model_name: claude-sonnet-5-5 (simulated), body: {'error': {'type': 'authentication_error'}}"]
== Anthropic adapter mapping of an SDK AuthenticationError (401) ==
  class=ModelAuthenticationError (real: pydantic_ai.exceptions.None) | ModelHTTPError=True | ModelAuthenticationError=True | ModelRateLimitError=False
  status_code=401 model_name='claude-sonnet-5-5' retry_after=None
  message="status_code: 401, model_name: claude-sonnet-5-5, body: {'type': 'error', 'error': {'type': 'authentication_error', 'message': 'invalid x-api-key'}}"
  str="status_code: 401, model_name: claude-sonnet-5-5, body: {'type': 'error', 'error': {'type': 'authentication_error', 'message': 'invalid x-api-key'}}"
  isinstance ModelAPIError: True
== Anthropic adapter mapping of an SDK PermissionDeniedError (403) ==
  class=ModelAuthenticationError (real: pydantic_ai.exceptions.None) | ModelHTTPError=True | ModelAuthenticationError=True | ModelRateLimitError=False
  status_code=403 model_name='claude-sonnet-5-5' retry_after=None
  message="status_code: 403, model_name: claude-sonnet-5-5, body: {'type': 'error', 'error': {'type': 'permission_error', 'message': 'forbidden'}}"
  str="status_code: 403, model_name: claude-sonnet-5-5, body: {'type': 'error', 'error': {'type': 'permission_error', 'message': 'forbidden'}}"
  isinstance ModelAPIError: True
== Anthropic adapter mapping of an SDK RateLimitError (429) ==
```

… 11 more lines

→ `write`

```
path: /tmp/pai-probe.zPctM2/q12_mixed.py
content: import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import pydantic_ai  # noqa: E402

pydantic_ai.BANNER_ENABLED = False
from common import *  # noqa: E402,F403

from pydantic_ai import exceptions as X  # noqa: E402

P, F = "claude-sonnet-5-5 (simulated)", "claude-haiku-5-5 (simulated)"


def raises(name):
    def fn(messages, info):
        raise X.ModelAPIError(name, f"{name} down")

    return fn

… 48 more lines
```

```
Created file successfully: /tmp/pai-probe.zPctM2/q12_mixed.py
```

→ `shell`

```
command: uv run --project ~/projects/proxify-hackathon-2026 --locked python -I q12_mixed.py 2>&1 | tail -80
workdir: /tmp/pai-probe.zPctM2
timeout: 180000
```

```
== primary refuses, fallback raises ==
  .exceptions: ['ModelAPIError(claude-haiku-5-5 (simulated))', 'ResponseRejected(-)']
  .attempts:   [('claude-sonnet-5-5 (simulated)', 'rejected', None), ('claude-haiku-5-5 (simulated)', 'error', 'ModelAPIError: claude-haiku-5-5 (simulated) down')]
  elapsed 0.02 s
== primary raises, fallback refuses ==
  .exceptions: ['ModelAPIError(claude-sonnet-5-5 (simulated))', 'ResponseRejected(-)']
  .attempts:   [('claude-sonnet-5-5 (simulated)', 'error', 'ModelAPIError: claude-sonnet-5-5 (simulated) down'), ('claude-haiku-5-5 (simulated)', 'rejected', None)]
  elapsed 0.01 s
== primary times out, fallback refuses ==
  .exceptions: ['ModelRequestTimeout(claude-sonnet-5-5 (simulated))', 'ResponseRejected(-)']
  .attempts:   [('claude-sonnet-5-5 (simulated)', 'error', "ModelRequestTimeout: Request to model 'claude-sonnet-5-5 (simulated)' timed out after 0.4 seconds"), ('claude-haiku-5-5 (simulated)', 'rejected', None)]
  elapsed 0.41 s
== run timeout 0.6 lands during the fallback's attempt (request_timeout 0.4, both sleep 2) ==
  raised RunTimedOut | The agent run timed out.
  elapsed 0.60 s
== class relationships ==
type(e) is ModelAuthenticationError: False | type name: ModelAuthenticationError | private class: True | category: ModelAuthenticationError
  ModelRequestTimeout: ModelAPIError=True UnexpectedModelBehavior=False AgentRunError=True TimeoutError=False Exception=True
  RunTimedOut: ModelAPIError=False UnexpectedModelBehavior=False AgentRunError=True TimeoutError=True Exception=True
  ContentFilterError: ModelAPIError=False UnexpectedModelBehavior=True AgentRunError=True TimeoutError=False Exception=True
  ModelEmptyResponseError: ModelAPIError=True UnexpectedModelBehavior=True AgentRunError=True TimeoutError=False Exception=True
  ModelInvalidResponseError: ModelAPIError=True UnexpectedModelBehavior=True AgentRunError=True TimeoutError=False Exception=True
  IncompleteToolCall: ModelAPIError=False UnexpectedModelBehavior=True AgentRunError=True TimeoutError=False Exception=True
  OutputTokenLimitExceeded: ModelAPIError=False UnexpectedModelBehavior=True AgentRunError=True TimeoutError=False Exception=True
  FallbackExceptionGroup: ModelAPIError=False UnexpectedModelBehavior=False AgentRunError=False TimeoutError=False Exception=True
  UsageLimitExceeded: ModelAPIError=False UnexpectedModelBehavior=False AgentRunError=True TimeoutError=False Exception=True
  ModelTimeoutError: ModelAPIError=True UnexpectedModelBehavior=False AgentRunError=True TimeoutError=False Exception=True
ResponseRejected in pydantic_ai.exceptions: False | in pydantic_ai: False
```

→ `write`

```
path: /tmp/pai-probe.zPctM2/q13_chain_details.py
content: import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import pydantic_ai  # noqa: E402

pydantic_ai.BANNER_ENABLED = False
from common import *  # noqa: E402,F403

from pydantic_ai import exceptions as X  # noqa: E402

P = "claude-sonnet-5-5 (simulated)"
calls: list[str] = []


def raises(name):
    def fn(messages, info):
        calls.append(name)
        raise X.ModelAPIError(name, "down")

… 63 more lines
```

```
Created file successfully: /tmp/pai-probe.zPctM2/q13_chain_details.py
```

→ `shell`

```
command: uv run --project ~/projects/proxify-hackathon-2026 --locked python -I q13_chain_details.py 2>&1 | tail -40
workdir: /tmp/pai-probe.zPctM2
timeout: 180000
```

```
== primary and fallback are the SAME FunctionModel instance ==
  FallbackExceptionGroup: ['ModelAPIError'] ['claude-sonnet-5-5 (simulated)']
  calls: ['same-instance']
== two distinct instances with the same model_name ==
  FallbackExceptionGroup: ['ModelAPIError', 'ModelAPIError'] ['claude-sonnet-5-5 (simulated)', 'claude-sonnet-5-5 (simulated)']
  calls: ['a', 'b']
== validator always rejects primary's answer, fallback configured ==
  raised UnexpectedModelBehavior | Exceeded maximum output retries (2)
  calls: ['primary', 'primary', 'primary']
validator saw (ctx.retry, ctx.max_retries): [(0, 2), (1, 2), (2, 2)] -> Exceeded maximum output retries (2)
sticky=True: UnexpectedModelBehavior | calls: ['primary', 'fallback', 'fallback', 'fallback']
```

→ `write`

```
path: /tmp/pai-probe.zPctM2/q14_banner.py
content: import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import pydantic_ai  # noqa: E402

if "--off" in sys.argv:
    pydantic_ai.BANNER_ENABLED = False
from common import *  # noqa: E402,F403

agent = build(FunctionModel(lambda m, info: call_output(info, GOOD), model_name="claude-sonnet-5-5 (simulated)"))
agent.run_sync("hi", deps=CTX)
agent.run_sync("hi", deps=CTX)
print("STDOUT: two runs done")
```

```
Created file successfully: /tmp/pai-probe.zPctM2/q14_banner.py
```

→ `shell`

```
command: P="uv run --project ~/projects/proxify-hackathon-2026 --locked python -I q14_banner.py"
echo "--- stdout only (stderr discarded):"; $P 2>/dev/null
echo "--- stderr only (stdout discarded), first 3 lines + line count:"; $P 2>&1 1>/dev/null | head -3; $P 2>&1 1>/dev/null | wc -l
echo "--- BANNER_ENABLED=False, stderr line count:"; $P --off 2>&1 1>/dev/null | wc -l
echo "--- PYDANTIC_AI_NO_BANNER=1, stderr line count:"; PYDANTIC_AI_NO_BANNER=1 $P 2>&1 1>/dev/null | wc -l
workdir: /tmp/pai-probe.zPctM2
timeout: 180000
```

```
--- stdout only (stderr discarded):
--- stderr only (stdout discarded), first 3 lines + line count:
zsh:3: no such file or directory: uv run --project ~/projects/proxify-hackathon-2026 --locked python -I q14_banner.py
       1
--- BANNER_ENABLED=False, stderr line count:
       1
--- PYDANTIC_AI_NO_BANNER=1, stderr line count:
       1
```

→ `shell`

```
command: run() { uv run --project ~/projects/proxify-hackathon-2026 --locked python -I q14_banner.py "$@"; }
echo "--- stdout only (stderr discarded):"; run 2>/dev/null
echo "--- stderr only (stdout discarded):"; run 2>&1 1>/dev/null | head -4; run 2>&1 1>/dev/null | wc -l
echo "--- BANNER_ENABLED=False, stderr lines:"; run --off 2>&1 1>/dev/null | wc -l
echo "--- PYDANTIC_AI_NO_BANNER=1, stderr lines:"; PYDANTIC_AI_NO_BANNER=1 run 2>&1 1>/dev/null | wc -l
workdir: /tmp/pai-probe.zPctM2
timeout: 180000
```

```
--- stdout only (stderr discarded):
STDOUT: two runs done
--- stderr only (stdout discarded):
                 pydantic-ai v2.79.0 • Python 3.13.4

      / \        agent: agent • model: function:claude-sonnet-5-5 (simulated) • output: Verdict
     /   \         tools: 0 • capabilities: 0
      11
--- BANNER_ENABLED=False, stderr lines:
       1
--- PYDANTIC_AI_NO_BANNER=1, stderr lines:
       1
```

→ `shell`

```
command: uv run --project ~/projects/proxify-hackathon-2026 --locked python -I q14_banner.py --off 2>&1 1>/dev/null | cat -A | head -3
workdir: /tmp/pai-probe.zPctM2
timeout: 120000
```

```
cat: illegal option -- A
usage: cat [-belnstuv] [file ...]
```

→ `shell`

```
command: uv run --project ~/projects/proxify-hackathon-2026 --locked python -I q14_banner.py --off 2>&1 1>/dev/null | od -c | head -5
workdir: /tmp/pai-probe.zPctM2
timeout: 120000
```

```
0000000    S   T   D   O   U   T   :       t   w   o       r   u   n   s
0000020        d   o   n   e  \n                                        
0000026
```

→ `shell`

```
command: sh -c 'R="uv run --project ~/projects/proxify-hackathon-2026 --locked python -I q14_banner.py"
echo "--- stdout only:"; $R 2>/dev/null
echo "--- stderr only:"; $R 2>&1 1>/dev/null | head -3; echo "stderr line count: $($R 2>&1 1>/dev/null | wc -l)"
echo "--- BANNER_ENABLED=False stderr line count: $($R --off 2>&1 1>/dev/null | wc -l)"
echo "--- PYDANTIC_AI_NO_BANNER=1 stderr line count: $(PYDANTIC_AI_NO_BANNER=1 $R 2>&1 1>/dev/null | wc -l)"'
workdir: /tmp/pai-probe.zPctM2
timeout: 180000
```

```
--- stdout only:
STDOUT: two runs done
--- stderr only:
                 pydantic-ai v2.79.0 • Python 3.13.4

      / \        agent: agent • model: function:claude-sonnet-5-5 (simulated) • output: Verdict
stderr line count:       10
--- BANNER_ENABLED=False stderr line count:        0
--- PYDANTIC_AI_NO_BANNER=1 stderr line count:        0
```

→ `shell`

```
command: grep -n "ANTHROPIC_API_KEY" -B2 -A6 providers/anthropic.py | head -40
workdir: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai
```

```
291-
292-        Args:
293:            api_key: The API key to use for authentication, if not provided, the `ANTHROPIC_API_KEY` environment variable
294-                will be used if available.
295-            base_url: The base URL to use for the Anthropic API.
296-            anthropic_client: An existing Anthropic client to use. Accepts
297-                [`AsyncAnthropic`](https://github.com/anthropics/anthropic-sdk-python),
298-                [`AsyncAnthropicBedrock`](https://platform.claude.com/docs/en/build-with-claude/claude-on-amazon-bedrock-legacy),
299-                [`AsyncAnthropicBedrockMantle`](https://platform.claude.com/docs/en/build-with-claude/claude-in-amazon-bedrock),
--
309-            self._client = anthropic_client
310-        else:
311:            api_key = api_key or os.getenv('ANTHROPIC_API_KEY')
312-            if not api_key:
313-                raise missing_api_key_error(
314:                    'Set the `ANTHROPIC_API_KEY` environment variable or pass it via `AnthropicProvider(api_key=...)`'
315-                    ' to use the Anthropic provider.'
316-                )
317-            if http_client is not None:
318-                self._client = AsyncAnthropic(api_key=api_key, base_url=base_url, http_client=http_client)
319-            else:
320-                http_client = create_async_httpx2_client()
```

→ `write`

```
path: /tmp/pai-probe.zPctM2/q15_string_models_no_key.py
content: """Run only under `env -u ANTHROPIC_API_KEY`: the provider then refuses before any client exists, so nothing is sent."""

import os
import pathlib
import sys

if "ANTHROPIC_API_KEY" in os.environ:
    sys.exit("refusing to run with a key in the environment")

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import pydantic_ai  # noqa: E402

pydantic_ai.BANNER_ENABLED = False
from common import *  # noqa: E402,F403

from pydantic_ai import exceptions as X  # noqa: E402

try:
    agent = build("anthropic:claude-sonnet-5-5", "anthropic:claude-haiku-5-5")
    print("construction with string models and no key: ok")
… 18 more lines
```

```
Created file successfully: /tmp/pai-probe.zPctM2/q15_string_models_no_key.py
```

→ `shell`

```
command: env -u ANTHROPIC_API_KEY uv run --project ~/projects/proxify-hackathon-2026 --locked python -I q15_string_models_no_key.py 2>&1 | tail -20
workdir: /tmp/pai-probe.zPctM2
timeout: 120000
```

```
construction with string models and no key: UserError | Set the `ANTHROPIC_API_KEY` environment variable or pass it via `AnthropicProvider(api_key=...)` to use the Anthropic provider. To try Pydantic AI without an API key, use the built-in test model: `Agent('test')`. See https://pydantic.dev/docs/ai/guides/testing/
== primary_down fault with the real fallback given as a string, no key ==
  raised pydantic_ai.exceptions UserError | Set the `ANTHROPIC_API_KEY` environment variable or pass it via `AnthropicProvider(api_key=...)` to use the Anthropic provider. To try Pydantic AI without an API key, use the built-in test model: `Agent('test')`. See https://pydantic.dev/docs/ai/guides/testing/
  isinstance UserError: True | ModelAPIError: False
```

→ `write`

```
path: /tmp/pai-probe.zPctM2/q16_match.py
content: import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import pydantic_ai  # noqa: E402

pydantic_ai.BANNER_ENABLED = False
from common import *  # noqa: E402,F403

from pydantic_ai import exceptions as X  # noqa: E402


def classify(e: Exception) -> str:
    match e:
        case X.FallbackExceptionGroup():
            return "group"
        case X.ModelRequestTimeout(timeout=t):
            return f"timed out after {t:.0f} s"
        case X.RunTimedOut():
            return "run timed out"
… 32 more lines
```

```
Created file successfully: /tmp/pai-probe.zPctM2/q16_match.py
```

→ `shell`

```
command: uv run --project ~/projects/proxify-hackathon-2026 --locked python -I q16_match.py 2>&1 | tail -20
workdir: /tmp/pai-probe.zPctM2
timeout: 120000
```

```
ModelHTTPError               -> 'the API key was rejected'                    .message='status_code: 401, model_name: m, body: None'
ModelAuthenticationError     -> 'the API key was rejected'                    .message='status_code: 403, model_name: m, body: None'
ModelRateLimitError          -> 'rate limited by the provider'                .message='status_code: 429, model_name: m, body: None'
ModelAPIError                -> 'provider error (ModelAPIError)'              .message='down'
ModelRequestTimeout          -> 'timed out after 3 s'                         .message="Request to model 'm' timed out after 3 seconds"
ModelEmptyResponseError      -> 'provider error (ModelEmptyResponseError)'    .message='empty'
IncompleteToolCall           -> 'cut off'                                     .message='cut'
ContentFilterError           -> 'declined'                                    .message='Content filter triggered.'
UnexpectedModelBehavior      -> 'did not match after 3 tries'                 .message='Exceeded maximum output retries (2)'
UsageLimitExceeded           -> 'usage limit'                                 .message='The next request would exceed the request_limit of 4. Consider raising the limit, or see the docs on usage limit
```

→ `shell`

```
command: ls /tmp/pai-probe.zPctM2
```

```
__pycache__
common.py
q01_construction.py
q02_validator.py
q03_function_model.py
q04_fallback_ok.py
q05_fallback_both_fail.py
q06_timeouts.py
q07_run_timeout.py
q08_refusal.py
q09_plain_text.py
q09b_output_mode.py
q10_usage_limits.py
q11_http_errors.py
q12_mixed.py
q13_chain_details.py
q14_banner.py
q15_string_models_no_key.py
q16_match.py
```

All twelve questions have answers from runs. Most of the spec holds for 2.79.0, but 16 statements in §2, §5 and §6 are wrong or incomplete; they are listed at the end.

The probe scripts are in `/tmp/pai-probe.zPctM2`, which I left in place. Run them with `uv run --project ~/projects/proxify-hackathon-2026 --locked python -I qNN_*.py` (versions: pydantic-ai 2.79.0, Python 3.13.4). `common.py` holds the spec's `Citation` and `Verdict`, a frozen slotted `Ctx(level, max_line)`, and `build(model, fallback=None, ms=...)`. `build` makes the spec's exact `Agent(...)` call and adds a validator that raises `ModelRetry` when a citation's `line > ctx.deps.max_line`. Every fake answers like this:
```python
def call_output(info, args):
    return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, args)])
```

**1. Construction** (q01)
- The spec's call works unchanged, including `ModelSettings(request_timeout=3.0, max_tokens=1200, temperature=0.0)` and `capabilities=[ModelFallback(fallback)]`.
- `retries` takes `int | AgentRetries | None`. `AgentRetries` is a `TypedDict(total=False)` with keys `tools` and `output`.
- `{"output": 2}` is correct: output budget 2 (three tries in all, see 2), tools stays at the default 1. `retries=2` sets both to 2.
- Typo'd keys are ignored silently: `{"outputs": 2}` gives output 1. Passing `"2"` or `2.0` raises `AttributeError`.
- `ModelFallback()` raises `UserError`. `ModelFallback(None)` is accepted without error, so keep the `if fallback` guard.

**2. Output validator** (q02, q13)
- Invalid once, then valid: the run succeeds after 2 model calls (`usage.requests == 2`). The model receives the `ModelRetry` text as a `ToolReturnPart`.
- Always invalid: after 3 calls, `UnexpectedModelBehavior` with `.message == str(e) == "Exceeded maximum output retries (2)"`, `.body is None`, and the last `ModelRetry` as `__cause__`.
- Inside the validator, `ctx.retry` is 0, 1, 2 and `ctx.max_retries` is 2.

**3. FunctionModel** (q03)
- Name it with `FunctionModel(fn, model_name="claude-sonnet-5-5 (simulated)")`. Without a name it is `"function:fn:"`.
- `info.output_tools[0].name == "final_result"` and `info.allow_text_output is False`. `info.model_settings` is the agent's settings. `ToolCallPart` args can be a dict or a JSON string.
- `result.response.model_name == "claude-sonnet-5-5 (simulated)"`, `.model_id == "function:claude-sonnet-5-5 (simulated)"`, and `.failed_attempts is None`.

**4. Primary raises `ModelAPIError`, fallback answers** (q04)
- Construct it as `ModelAPIError("claude-sonnet-5-5 (simulated)", "simulated outage")`: positional `(model_name, message)`, keyword-only `body`, `provider_error_code`, `provider_error_type`, `retry_after`, `in_stream`. `str(e) == e.message == "simulated outage"`.
- `result.output` is the fallback's Verdict, `result.response.model_name` is the fallback's name, and `usage.requests == 1`.
- `result.response.failed_attempts` is a `list[ModelRequestAttempt]` (`pydantic_ai.messages`, frozen dataclass) with one item:
  - `model_name='claude-sonnet-5-5 (simulated)'`, `provider_name='function'`
  - `outcome='error'`, `kind='fallback'`
  - `error='ModelAPIError: simulated outage'` — a `"<Class>: <message>"` string, not the exception
  - `timestamp`, `duration`, `usage=None`, `retry_after=None`
- A `RuntimeError` raised by the primary does not fall back; it propagates as is.

**5. Both models raise** (q05)
- The run raises `FallbackExceptionGroup`, which is an `ExceptionGroup` but not an `AgentRunError`. `str(g) == "All models from ModelFallback failed (2 sub-exceptions)"` and `g.message == "All models from ModelFallback failed"`.
- `g.exceptions` holds the two `ModelAPIError`s, each with `.model_name` and `.message`.
- `g.attempts` is a `list[ModelRequestAttempt]`, one per model in order, with `outcome='error'` and `error="ModelAPIError: <message>"`.
- Read each model's name and error as `[(a.model_name, a.error) for a in g.attempts]`.

**6. `request_timeout`** (q06), with `async def slow(m, info): await asyncio.sleep(1.5); return call_output(info, GOOD)`
- The timeout fires for a `FunctionModel`. It raises `ModelRequestTimeout`, which is a `ModelAPIError` but neither a `ModelTimeoutError` nor a `TimeoutError`.
  - `str == .message == "Request to model 'claude-sonnet-5-5 (simulated)' timed out after 0.5 seconds"`
  - `.timeout == 0.5` (stays `3` if given an int), `.setting == 'request_timeout'`, `.model_name`
  - The run took 0.51 s.
- When the fallback sleeps too, the run raises a `FallbackExceptionGroup` of two `ModelRequestTimeout`s. Each model gets its own deadline: 1.01 s in all at 0.5 s, and 6.01 s at `request_timeout=3` with 4 s sleeps (the spec's demo).
- A slow primary with a fast fallback succeeds at 0.51 s.
- A sync `def` that calls `time.sleep(1.5)` is not interrupted: it succeeded after 1.51 s.

**7. `run_sync(..., timeout=X)`** (q07, q12)
- With `timeout=0.5` and a model sleeping 2 s, the run raises `RunTimedOut` at 0.50 s. `str == .message == "The agent run timed out."`
- It is both a `RunCancelled` and a `TimeoutError`, with `CancelledError` as `__cause__`. It has `.usage`, `.run_id`, `.conversation_id` and `.all_messages()`, but no timeout value.
- With the spec's ratio (`request_timeout` 0.4, run timeout 2.5 × 0.4 = 1.0, both models sleeping), the group comes first, at 0.81 s.
- With a run timeout of 0.6, `RunTimedOut` lands during the fallback's attempt, at 0.60 s. Slow answers that the validator keeps rejecting can also end in `RunTimedOut`.

**8. Refusal** (q08, q12)
- No fallback: `ContentFilterError`, an `UnexpectedModelBehavior` but not a `ModelAPIError`, after 1 call. `.message == "Content filter triggered."`, but `str(e)` adds `", body:\n"` and the response as multi-line JSON (parts, usage, run_id).
- Fallback refuses too: a `FallbackExceptionGroup` with one sub-exception, the private `pydantic_ai._fallback.ResponseRejected`. Its text is `"2 model response(s) rejected by fallback_on handler"` and it names no model. `g.attempts` lists both models with `outcome='rejected'`, `error=None` and `usage` set.
- Refusal, then the fallback answers: success, with `failed_attempts[0].outcome == 'rejected'`.
- Other unusable responses:
  - Cut off (`finish_reason="length"`), no fallback: `IncompleteToolCall` (an `OutputTokenLimitExceeded`, so an `UnexpectedModelBehavior`) after 1 call, message "Model token limit (1200) exceeded while generating a tool call, …". With a fallback: the group with `ResponseRejected`.
  - Empty with `"error"`: 3 tries ending in `UnexpectedModelBehavior` without a fallback; the group with one.
  - Empty with `"stop"`: 3 tries on the primary even with a fallback, ending in `UnexpectedModelBehavior("Exceeded maximum output retries (2)")`.

**9. Plain text with no tool call** (q09)
- It retries, sending a `RetryFeedbackPart` (json_invalid) each time. After 3 calls it raises `UnexpectedModelBehavior("Exceeded maximum output retries (2)")` with a `ToolRetryError` as `__cause__`.
- With a fallback configured the result is the same, and all 3 calls go to the primary.
- Text that is valid Verdict JSON is accepted as the output in 1 call, although `output_mode` is still `'tool'`.

**10. `UsageLimits(request_limit=4)`** (q10, q13)
- A fallback attempt, raised or rejected, does not count as a request: each step counts once (`usage.requests == 1` after a fallback). A rejected response's tokens do count.
- When the validator always fails, a limit of 4 or 3 ends in `UnexpectedModelBehavior` after 3 requests. A limit of 2 ends in `UsageLimitExceeded` with `.message == "The next request would exceed the request_limit of 2. Consider raising the limit, or see the docs on usage limits for budget-aware patterns: https://pydantic.dev/docs/ai/core-concepts/agent/#usage-limits"`.
- When the primary always raises and the validator rejects every fallback answer, the results are the same. That takes 6 model calls for 3 requests, because each step tries the primary first; with `ModelFallback(fb, sticky=True)` it takes 4.
- Validator rejections never move the run to the fallback.

**11. `ModelHTTPError` 401 and 429** (q11, q16)
- A fake that raises `ModelHTTPError(401, name, body)` stays a plain `ModelHTTPError`.
- `ModelHTTPError.for_category(ModelAuthenticationError, status_code=401, model_name=...)` returns a private class that subclasses both. Its `type(e).__name__` reads `"ModelAuthenticationError"`.
- The real Anthropic error mapper, `models.anthropic._errors.map_api_errors`, was called directly on locally built SDK errors (no request was sent):
  - 401 and 403 become `ModelAuthenticationError`.
  - 429 becomes `ModelRateLimitError`, with `.retry_after == 12.0` read from `retry-after`.
  - 529 becomes `ModelOverloadedError`.
  - Each is also a `ModelHTTPError` with `.status_code`, `.model_name == "claude-sonnet-5-5"`, and `.message == "status_code: 401, model_name: claude-sonnet-5-5, body: {...}"`.
- `case ModelHTTPError(status_code=401 | 403)` matches both the plain and the categorized forms.
- A 401 on the primary falls back like any other `ModelAPIError`.

**12. Spec statements wrong or incomplete for 2.79.0**
1. **§5/§6 `ResponseRejected`** is not in `pydantic_ai.exceptions` or `pydantic_ai`. It is the private `pydantic_ai._fallback.ResponseRejected`, and each group holds only one, after the real exceptions, with no model name. Detect a rejected (refused, empty or cut-off) response with `a.outcome == "rejected"` on `g.attempts`.
2. **§5 group row**: build each `<model>: <reason>` from `g.attempts`, in order (`.model_name`, `.outcome`, `.error`). `g.exceptions` is not in attempt order. Example (q12): primary refuses and fallback raises gives `exceptions=[ModelAPIError(fallback), ResponseRejected]` but `attempts=[primary rejected, fallback error]`. To get the exception object for an `error` attempt (for its status code), pair the `error` attempts in order with the exceptions that are not `ResponseRejected`, in order. Every attempt names its model, so the "list the reasons alone" case never happens.
3. **§5 "`failed_attempts` is non-empty"**: it is `None` when nothing failed, not `[]`. Test it for truthiness.
4. **§5 `RunTimedOut` "{n:.0f}"**: the exception carries no timeout, so use `settings.llm_timeout_s * 2.5`. `ModelRequestTimeout.timeout` does exist. With `llm_timeout_s=0.2` (the §9 test), `{0.2:.0f}` prints "timed out after 0 s".
5. **§5 match table**: `OutputTokenLimitExceeded` / `IncompleteToolCall` (cut off, no fallback) is an `UnexpectedModelBehavior` raised after one try, so "after 3 tries" is wrong for it. Give it an arm before `UnexpectedModelBehavior`.
   - `ModelEmptyResponseError` and `ModelInvalidResponseError` are both `ModelAPIError` and `UnexpectedModelBehavior`, so the `ModelAPIError` arms must stay first.
   - A plain `ModelAPIError` has no `status_code`; use `getattr(e, "status_code", None)`. q16 has a `match` that does all of this.
6. **§5 401/403 row**: in production these are `ModelAuthenticationError` and 429 is `ModelRateLimitError`, all `ModelHTTPError`s with `status_code`. Fakes need `ModelHTTPError.for_category(...)` to match. With a fallback configured, a bad key gives the group with two `ModelAuthenticationError` attempts, not this row.
7. **§5 "a refusal on the primary moves on to the fallback"**: true for `content_filter`, `length`, and empty `error` responses. An empty `stop` response is retried on the primary, three times, and ends in `UnexpectedModelBehavior`.
8. **§5 logging**: `str(ContentFilterError)` appends the response JSON, which includes the model's text. Log `e.message`; every exception in the table has it (q16), and `FallbackExceptionGroup` has `.message` too.
9. **§5 `UsageLimitExceeded` row** cannot fire with `request_limit=4` and `{"output": 2}`: a run makes at most 3 requests and fallback attempts don't count. It needs a limit of 2 or less.
10. **§6 fakes** must be distinct `FunctionModel` instances. Passing the same instance as primary and fallback makes the fallback count as already attempted, so the group holds one exception. Distinct instances with the same name are both tried.
11. **§6 `timeout` fault** must be `async def` with `await asyncio.sleep`; a sync sleep is never interrupted. The demo itself checks out: 6.01 s, "timed out after 3 seconds" twice.
12. **§6 "same" fallback for `ungrounded` and `invalid`**: it is never reached, because validator and invalid-output retries stay on the primary. With a failing primary, every retry step tries the primary first unless `sticky=True`.
13. **§6 `primary_down` with a real string fallback and no key**: the fallback model is created only when it is tried, and that raises `UserError` ("Set the `ANTHROPIC_API_KEY` …") mid-run. That is not a fallback trigger and not a group, so it lands in the catch-all row. `Agent("anthropic:…")` with no key raises `UserError` when the agent is built.
14. **§6 `invalid` fault**: text that parses as Verdict JSON is accepted as the output, so the fake's text must not be JSON.
15. **CLI banner**: on its first run in a process, pydantic-ai writes a 10-line banner to stderr when stderr is a TTY or a coding agent is detected. It is off under pytest and `CI`, and `uv run receipts` from the source tree shows it. Set `pydantic_ai.BANNER_ENABLED = False`, or `PYDANTIC_AI_NO_BANNER`; both were checked (q14).
16. **§2 `retries`**: `{"output": 2}` is correct, but typo'd keys pass silently.

The names and import paths the spec uses all exist as written:
- `pydantic_ai.exceptions`: `ModelRequestTimeout`, `RunTimedOut`, `FallbackExceptionGroup`, `ModelHTTPError`, `ModelAPIError`, `ContentFilterError`, `UnexpectedModelBehavior` and `UsageLimitExceeded`.
- `pydantic_ai.capabilities.ModelFallback` and `pydantic_ai.usage.UsageLimits`.

**Not checked:** what `result.response.model_name` reports for a real Anthropic fallback. The docstring says it is the name the provider reports, often a dated version, while `model_id` is the configured ID. Checking would need a network call.

I changed nothing in the repository, read no `.env`, and printed no environment values. q15 ran under `env -u ANTHROPIC_API_KEY`, which stops the provider before any client exists.
