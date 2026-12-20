"""Model adapter for the self-hosted inference server.

The server is vLLM, which exposes an OpenAI-compatible chat-completions API, so
this speaks that protocol through the ``openai`` client library -- pointed at
our own server, so no request reaches OpenAI. Nothing above this module knows
which server is behind it: the harness only needs "send messages and tool
schemas, get back text and tool calls".

This module handles exactly one exchange and never runs a tool. The
tool-calling loop lives in :mod:`agent.harness.agent`.

Authors: Leonhard Liu
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import json
import re
import sys
import ipaddress
import time
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlparse

import httpx
from openai import (
    APIConnectionError, BadRequestError, InternalServerError, OpenAI, OpenAIError,
    RateLimitError,
)
from openai.types.chat import ChatCompletion

__all__ = [
    "ModelNotServed", "ModelUnreachable", "ContextWindowExhausted", "ToolCall",
    "Reply", "ChatModel", "model_provenance", "provenance_line",
    "REPETITION_FINISH_REASON",
]

#: vLLM does not check credentials, but the OpenAI client insists on a key.
_PLACEHOLDER_API_KEY = "EMPTY"

#: Served name of a self-hosted model whose weights are pinned, as the vLLM
#: manifests in agent/k8s/ build it: "<Hugging Face repository>@<commit prefix>".
_PINNED_ALIAS = re.compile(r"^(?P<repository>[\w.-]+/[\w.-]+)@(?P<revision>[0-9a-f]{7,40})$")
#: Host name endings of endpoints inside a cluster or a private network.
_PRIVATE_HOST_SUFFIXES = (".local", ".svc", ".internal", ".lan")

#: Held back from the context window, because the served chat template adds
#: tokens no client-side estimate can see.
_CONTEXT_MARGIN_TOKENS = 512
#: Below this much room, a turn cannot produce a usable answer, so the phase
#: stops with a reported reason instead of letting the server refuse the request.
_MINIMUM_GENERATION_TOKENS = 1024
#: Attempts made when a metered endpoint refuses a turn for rate limiting.
#: Hosted providers meter per minute, so a phase that would otherwise die
#: mid-investigation waits the meter out instead.
_RETRY_ATTEMPTS = 6
#: First wait after a refused turn; doubled per attempt up to the cap below.
_RETRY_BACKOFF_SECONDS = 5.0
_RETRY_BACKOFF_CAP_SECONDS = 60.0

#: Field names servers publish their context length under, in the order tried.
_CONTEXT_WINDOW_FIELDS = ("max_model_len", "max_context_length")

#: The context length a server names when it refuses a turn for overrunning its
#: window. vLLM and the hosted OpenAI-compatible APIs phrase the 400 the same
#: way: "This model's maximum context length is 131072 tokens." The BHT LLM API
#: phrases it differently when the reply ceiling alone exceeds the window:
#: "max_tokens=65536cannot be greater than max_model_len=max_total_tokens=32768."
_CONTEXT_LIMIT_PATTERN = re.compile(
    r"maximum context length is (\d+) tokens|max_model_len=(?:[a-z_]+=)*(\d+)",
    re.IGNORECASE,
)
#: The prompt size the same 400 reports, across both phrasings seen:
#: "your prompt contains at least 31073 input tokens" (hosted) and
#: "you requested 4096 tokens (3000 in the messages, ...)" (vLLM).
_PROMPT_TOKENS_PATTERN = re.compile(
    r"(\d+)\s+(?:input tokens|in the messages)", re.IGNORECASE
)

#: Characters per token for the messages appended since the last exchange,
#: used only when the server cannot count them exactly. Deliberately low:
#: overestimating the appended text shrinks the generation budget slightly,
#: while underestimating it overflows the window. Three was too high for a
#: tool result dense with numbers and punctuation, which tokenizes nearer two.
_CHARACTERS_PER_TOKEN = 2
#: Path vLLM serves its tokenizer under, beside (not inside) ``/v1``.
_TOKENIZE_PATH = "/tokenize"

#: The finish reason a turn gets when the harness cut it off because its text
#: began repeating itself; not one a server sends.
REPETITION_FINISH_REASON = "repetition"
#: A streamed turn is cut off once the last this many characters of its
#: reasoning (or of its visible text) already occur this many times in it. A
#: reasoning model at low temperature that loses its way repeats the same few
#: paragraphs verbatim until the token ceiling: GLM-4.7-Flash spent 65,536
#: tokens, nine minutes, on 280 copies of four paragraphs. Caught at four
#: copies, that turn would have ended after a few thousand tokens. A passage
#: this long recurring four times word for word is not deliberation; a model
#: drafting the same specification twice does not reach it.
_REPETITION_WINDOW_CHARS = 400
_REPETITION_OCCURRENCES = 4
#: How often, in characters received, the repetition check runs while a turn
#: streams; it counts the window across the whole text, so not on every chunk.
_REPETITION_CHECK_CHARS = 1000


class ContextWindowExhausted(RuntimeError):
    """Raised when the conversation leaves no room to generate an answer.

    The server would refuse such a request outright, which is a setup problem
    (a per-turn ceiling too large for this window, or a phase that read too
    much), not a crash: callers report it the way they report the endpoint
    being unreachable.
    """


class ModelUnreachable(RuntimeError):
    """Raised when the configured endpoint could not be reached at all.

    Also raised when a metered endpoint kept refusing the turn for rate
    limiting until the retries below were spent, which leaves the phase just as
    unable to continue.

    Deliberately not the client library's own exception: this module is the only
    one that knows which server is behind the endpoint, and callers report a
    misconfigured endpoint the way they report any other setup mistake.
    """


def _endpoint_host(base_url: str) -> str | None:
    """The host of a public endpoint, or None for a local or private one.

    The host of a hosted API (e.g. ``openrouter.ai``) names the provider; the
    host of a port forward or a cluster service names only infrastructure,
    which reports must not carry.
    """
    host = (urlparse(base_url).hostname or "") if isinstance(base_url, str) else ""
    if not host or host == "localhost" or "." not in host:
        return None
    if host.endswith(_PRIVATE_HOST_SUFFIXES):
        return None
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return host
    return None if address.is_private or address.is_loopback else host


def model_provenance(served_model: str, base_url: str) -> dict[str, Any]:
    """Which weights answered: model, their source and whether they are pinned.

    The vLLM manifests in ``agent/k8s/`` serve a model under its Hugging Face
    repository and the commit they downloaded, which identifies the weights
    exactly. Any other name is the provider's: it may serve other weights under
    it later, so results made with it cannot be repeated with certainty.

    :param served_model: The model identifier the endpoint serves.
    :param base_url: The endpoint's base URL.
    :return: ``model``, ``pinned``, ``weights_source``, ``weights_revision`` and
        ``endpoint`` (the host of a public endpoint, else None).
    :rtype: dict[str, Any]
    """
    served_model = str(served_model)
    match = _PINNED_ALIAS.match(served_model)
    if match is None:
        return {"model": served_model, "pinned": False, "weights_source": None,
                "weights_revision": None, "endpoint": _endpoint_host(base_url)}
    repository = match.group("repository")
    return {"model": repository, "pinned": True,
            "weights_source": f"https://huggingface.co/{repository}",
            "weights_revision": match.group("revision"),
            "endpoint": _endpoint_host(base_url)}


def provenance_line(provenance: dict[str, Any]) -> str:
    """One sentence naming the model of a phase, for the end of its report.

    :param provenance: As returned by :func:`model_provenance`.
    :return: e.g. "Model: Qwen/Qwen3.8-27B-FP8, weights revision 1a2b3c4d5e6f
        from https://huggingface.co/Qwen/Qwen3.8-27B-FP8."
    :rtype: str
    """
    if provenance["pinned"]:
        return (f"Model: {provenance['model']}, weights revision "
                f"{provenance['weights_revision']} from {provenance['weights_source']}.")
    via = f" via {provenance['endpoint']}" if provenance["endpoint"] else ""
    return (f"Model: {provenance['model']}{via}. The weights are not pinned: the "
            "provider may serve other weights under this name.")


class ModelNotServed(RuntimeError):
    """Raised when a multi-model endpoint does not serve the configured model."""


@dataclass
class ToolCall:
    """One tool invocation the model asked for.

    :ivar id: Identifier the tool result must be returned under.
    :ivar name: Tool name.
    :ivar arguments: Decoded arguments, empty when the model emitted invalid JSON.
    :ivar decode_error: Why the arguments could not be decoded, or ``None``.
    :ivar restored: Paths of arguments the tool's schema types as an array or
        object that arrived in another shape and were decoded; see
        :func:`restore_structured`.
    :ivar undecoded: ``path: reason`` of such arguments sent as text that
        would not decode.
    """
    id: str
    name: str
    arguments: dict[str, Any] = field(default_factory=dict)
    decode_error: str | None = None
    restored: list[str] = field(default_factory=list)
    undecoded: list[str] = field(default_factory=list)


@dataclass
class Reply:
    """One assistant turn.

    :ivar text: The visible message, empty when the model only called tools.
    :ivar reasoning: Thinking the server separated out, logged but not replayed.
    :ivar tool_calls: Tool invocations requested this turn, at most one even
        if the model returned several; see :meth:`ChatModel.reply`.
    :ivar message: The assistant message as the server returned it, trimmed to
        the same at-most-one tool call, appended to the conversation so the
        next request replays this turn.
    :ivar usage: Token counts reported by the server.
    :ivar finish_reason: Why the server stopped generating -- ``stop`` for a
        completed turn, ``length`` when the turn was cut off at the token
        ceiling, ``tool_calls`` when it ended on a tool call, and
        ``repetition`` (:data:`REPETITION_FINISH_REASON`) when the harness cut
        a streamed turn off because its text began repeating itself; such a
        turn keeps its reasoning up to that point, but no text and no tool
        call. Empty when the server did not report one.
    :ivar generation_budget: Tokens this turn was allowed to generate, after
        the served context window narrowed the configured ceiling.
    :ivar response_model: The model identifier this completion itself
        reported, as opposed to the one requested. A hosted API is commonly
        asked for a floating alias -- ``gpt-4o``, ``mistral-large-latest`` --
        and answers naming the dated snapshot that alias currently resolves
        to, which is the only place that resolution is recorded anywhere.
        Empty when the server did not report one.
    """
    text: str
    reasoning: str
    tool_calls: list[ToolCall]
    message: dict[str, Any]
    usage: dict[str, int]
    finish_reason: str = ""
    generation_budget: int = 0
    response_model: str = ""


class ChatModel:
    """A chat model reached over an OpenAI-compatible endpoint.

    :ivar model: Model identifier the server serves it under.
    :ivar temperature: Sampling temperature, or ``None`` to send none, so the
        server's own default applies: the model server manifests set the one
        the model card recommends (``DEFAULT_TEMPERATURE``). Zero is sent as
        zero, for greedy decoding.
    :ivar max_tokens: Ceiling on tokens generated per turn.
    :ivar enable_thinking: Whether every request asks the chat template for
        thinking mode via ``chat_template_kwargs``.
    :ivar extra_body: Fields an endpoint defines beyond the OpenAI API, such as
        OpenRouter's provider routing, added to every request body.
    """

    #: Whether replies are streamed, so a turn that repeats itself can be cut
    #: off while it is generated instead of after the token ceiling. Set by
    #: the constructor; an instance built without it does not stream.
    _stream = False

    def __init__(
        self,
        model: str,
        base_url: str,
        api_key: str = _PLACEHOLDER_API_KEY,
        temperature: float | None = None,
        max_tokens: int = 16384,
        timeout: float = 600.0,
        enable_thinking: bool = False,
        extra_body: dict[str, Any] | None = None,
        stream: bool = True,
    ) -> None:
        self.model = model
        self._stream = stream
        self.base_url = base_url
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.enable_thinking = enable_thinking
        self.extra_body = dict(extra_body or {})
        self._client = OpenAI(base_url=base_url, api_key=api_key, timeout=timeout)
        self._http = httpx.Client(timeout=timeout)
        #: Where the server counts a conversation's tokens; ``None`` once it
        #: turned out not to offer that, so it is asked only once.
        self._tokenize_url: str | None = _tokenize_url(base_url)
        self._context_window: int | None = None
        self._context_window_asked = False
        self._counted_messages = 0
        self._counted_prompt_tokens = 0
        #: Seam so a test can exercise the backoff without waiting for it.
        self._sleep = time.sleep

    def resolve_served_model(self) -> str:
        """Resolve a configured alias against the endpoint's model list.

        A dedicated endpoint often serves one model under an implementation-
        chosen identifier. That identifier is unambiguous and safe to adopt.
        A multi-model endpoint requires an exact configured match instead.

        :return: Model identifier that subsequent requests will use.
        :rtype: str
        :raises ModelNotServed: When no exact match exists and the endpoint does
            not advertise exactly one alternative.
        """
        try:
            identifiers = [
                entry.id for entry in self._client.models.list().data
                if isinstance(getattr(entry, "id", None), str) and entry.id
            ]
        except OpenAIError:
            # Some compatible servers do not implement model discovery. Let the
            # first completion retain the configured name and report any error.
            return self.model
        if self.model in identifiers:
            return self.model
        if len(identifiers) != 1:
            available = ", ".join(identifiers) or "none"
            raise ModelNotServed(
                f"configured model {self.model!r} is not served; available models: "
                f"{available}"
            )
        self.model = identifiers[0]
        self._context_window = None
        self._context_window_asked = False
        return self.model

    def context_window(self) -> int | None:
        """Return the served context length, or ``None`` when it is unpublished.

        :return: Tokens the server accepts per request.
        :rtype: int | None
        """
        return self._window()

    def _window(self) -> int | None:
        """Return the served context length, asking the server once.

        :return: Tokens the server accepts per request, or ``None`` when it does
            not publish the figure.
        :rtype: int | None
        """
        if not self._context_window_asked:
            self._context_window_asked = True
            try:
                for entry in self._client.models.list().data:
                    if entry.id == self.model:
                        self._context_window = _published_window(entry)
                        break
            except OpenAIError:
                # A server that will not list its models still answers requests;
                # without a window the per-turn ceiling stands unchanged.
                self._context_window = None
        return self._context_window

    def _anchored(self, messages: list[dict[str, Any]]) -> tuple[int, int]:
        """Split the conversation at the last exact count the server reported.

        :param messages: Full conversation about to be sent.
        :return: Tokens the server counted for the anchored prefix, and how many
            messages that prefix holds; both zero when there is no anchor.
        :rtype: tuple[int, int]
        """
        if self._counted_messages and len(messages) >= self._counted_messages:
            return self._counted_prompt_tokens, self._counted_messages
        return 0, 0

    def _prompt_tokens(self, messages: list[dict[str, Any]]) -> int:
        """Estimate the tokens this conversation will occupy.

        Anchored on the exact count the server reported for the previous
        request, so only the turns appended since then are estimated.

        :param messages: Full conversation about to be sent.
        :return: Estimated prompt tokens.
        :rtype: int
        """
        counted, prefix = self._anchored(messages)
        return counted + _characters(messages[prefix:]) // _CHARACTERS_PER_TOKEN

    def _extra_body(self, thinking: bool | None = None) -> dict[str, Any]:
        """Return the request fields this endpoint takes beyond the OpenAI API.

        :param thinking: ``False`` asks the chat template to skip reasoning on
            this one request; ``None`` keeps the configured behaviour.
        """
        # The OpenAI client forwards fields outside its own API only through
        # extra_body; a copy, so the thinking switch never leaks into the
        # configured set.
        extra_body = dict(self.extra_body)
        if self.enable_thinking:
            # vLLM's documented switch for a hybrid reasoning model's chat
            # template (glm45, qwen3, ...); a template that does not read the
            # kwarg ignores it. Pinned explicitly rather than left to the
            # server's own default so it cannot be silently toggled off by
            # something upstream of this request.
            extra_body["chat_template_kwargs"] = {"enable_thinking": True}
        if thinking is False:
            # A turn that must act after the model reasoned itself into the
            # token ceiling: the same switch, turned off for this request only.
            kwargs = dict(extra_body.get("chat_template_kwargs") or {})
            kwargs["enable_thinking"] = False
            extra_body["chat_template_kwargs"] = kwargs
        return extra_body

    def _tokenized(
        self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None,
    ) -> int | None:
        """Return the tokens the server counts for a conversation, if it can.

        :param messages: The conversation to count.
        :param tools: The tool schemas sent with it.
        :return: The server's count, or ``None`` when it does not count.
        :rtype: int | None
        """
        if self._tokenize_url is None:
            return None
        body: dict[str, Any] = {
            "model": self.model, "messages": messages, "add_generation_prompt": True,
        }
        if tools:
            body["tools"] = tools
        template_kwargs = self._extra_body().get("chat_template_kwargs")
        if template_kwargs:
            body["chat_template_kwargs"] = template_kwargs
        try:
            response = self._http.post(self._tokenize_url, json=body)
            response.raise_for_status()
            count = response.json().get("count")
        except (httpx.HTTPError, ValueError, AttributeError) as error:
            count, reason = None, str(error)
        else:
            reason = "it answered without a count"
        if isinstance(count, int) and not isinstance(count, bool):
            return count
        # Hosted endpoints do not offer this; asking every turn would only
        # repeat the refusal, so the estimate takes over for good.
        self._tokenize_url = None
        print(
            f"{self.base_url} does not count prompt tokens ({reason}); "
            "estimating them instead",
            file=sys.stderr, flush=True,
        )
        return None

    def _counted_tokens(
        self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None,
    ) -> int | None:
        """Count the conversation exactly, building on the server's last count.

        The messages appended since that count are measured as the difference
        between tokenizing the conversation with and without them. Whatever
        the tokenizer endpoint renders differently from a real request -- tool
        schemas an older server leaves out, template quirks -- appears on both
        sides of that difference and cancels.

        :param messages: Full conversation about to be sent.
        :param tools: Tool schemas sent with it.
        :return: Prompt tokens, or ``None`` when the server cannot count them.
        :rtype: int | None
        """
        counted, prefix = self._anchored(messages)
        whole = self._tokenized(messages, tools)
        if whole is None or not prefix:
            return whole
        before = self._tokenized(messages[:prefix], tools)
        if before is None:
            return None
        return counted + max(0, whole - before)

    def _generation_budget(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        at_least: int = 0,
    ) -> int:
        """Cap this turn's output so the request fits the server's window.

        The prompt is estimated, and counted exactly only when even the most
        pessimistic estimate -- one token per character of everything appended
        since the server's last count -- could leave too little room for the
        configured ceiling. Early turns then cost no extra request, and a turn
        near the window is sized on the real figure instead of a guess.

        :param messages: Full conversation about to be sent.
        :param tools: Tool schemas sent with it.
        :param at_least: A lower bound on the prompt the server named.
        :return: Tokens this turn may generate.
        :rtype: int
        :raises ContextWindowExhausted: When too little room is left to answer.
        """
        window = self._window()
        if window is None:
            return self.max_tokens
        prompt = self._prompt_tokens(messages)
        counted, prefix = self._anchored(messages)
        worst_case = counted + _characters(messages[prefix:])
        if max(worst_case, at_least) + _CONTEXT_MARGIN_TOKENS + self.max_tokens > window:
            exact = self._counted_tokens(messages, tools)
            if exact is not None:
                prompt = exact
        prompt = max(prompt, at_least)
        room = window - prompt - _CONTEXT_MARGIN_TOKENS
        if room < _MINIMUM_GENERATION_TOKENS:
            raise ContextWindowExhausted(
                f"the conversation leaves {max(room, 0)} of {window} tokens for an "
                f"answer, below the {_MINIMUM_GENERATION_TOKENS} needed"
            )
        return min(self.max_tokens, room)

    def _create_with_backoff(self, request: dict[str, Any]) -> Any:
        """Send one request, waiting out a refusal the endpoint will recover from.

        Three refusals are temporary and worth waiting for rather than losing
        an investigation to: a metered API's per-minute quota, which clears on
        its own; a hosted endpoint that is momentarily out of capacity; and a
        self-hosted server that refuses the connection outright because it is
        still starting up or has been restarted mid-run.

        :param request: Keyword arguments for the chat-completions call.
        :return: The server's completion.
        :raises ModelUnreachable: When every attempt was refused.
        """
        wait = _RETRY_BACKOFF_SECONDS
        for attempt in range(1, _RETRY_ATTEMPTS + 1):
            try:
                return self._complete(request)
            except (RateLimitError, InternalServerError, APIConnectionError) as error:
                if isinstance(error, RateLimitError):
                    refusal = "rate limiting"
                elif isinstance(error, InternalServerError):
                    refusal = "a server-side failure"
                else:
                    refusal = "a connection failure"
                if attempt == _RETRY_ATTEMPTS:
                    raise ModelUnreachable(
                        f"{self.base_url} refused {_RETRY_ATTEMPTS} attempts for "
                        f"{refusal}: {error}"
                    ) from error
                delay = _retry_after(error) or wait
                print(
                    f"the endpoint refused this turn for {refusal}; "
                    f"retrying attempt {attempt + 1} of {_RETRY_ATTEMPTS} in {delay:g}s",
                    file=sys.stderr, flush=True,
                )
                self._sleep(delay)
                wait = min(wait * 2, _RETRY_BACKOFF_CAP_SECONDS)

    def _complete(self, request: dict[str, Any]) -> Any:
        """Send one request and return the completion, streamed when enabled.

        A streamed reply is watched while it arrives and cut off as soon as
        its reasoning or its visible text starts repeating itself; see
        :func:`_assembled`. The completion returned has the same shape either
        way.

        :param request: Keyword arguments for the chat-completions call.
        :return: The server's completion.
        """
        if not self._stream:
            return self._client.chat.completions.create(**request)
        stream = self._client.chat.completions.create(
            **request, stream=True, stream_options={"include_usage": True})
        try:
            return _assembled(stream)
        except httpx.HTTPError as error:
            # A connection lost mid-reply surfaces from httpx unwrapped; report
            # it the way a refused connection is, so the backoff retries it.
            raise APIConnectionError(
                message=f"the reply stream broke off: {error}",
                request=httpx.Request("POST", self.base_url),
            ) from error

    def _retry_within_named_window(
        self,
        request: dict[str, Any],
        messages: list[dict[str, Any]],
        error: BadRequestError,
    ) -> Any:
        """Resend a turn the server refused for overrunning its context window.

        A hosted endpoint often does not advertise its context length in the
        model list, so the per-turn ceiling is sent unchanged and the server
        answers with a 400 that names the window. Adopt that figure, take the
        prompt size the same message reports, recompute the generation budget against
        the now-known window, and send the turn once more. A size stated as
        "at least N" is only a floor -- vLLM derives it as the window minus the
        requested output, plus one, without counting -- so it never replaces
        the anchor; anchoring on it once let the retry shrink by only the
        margin and be refused again. A 400 that is not about context length, or a retry that the
        server still refuses, is not something this can recover from.

        :param request: The refused request, mutated in place with the new ceiling.
        :param messages: Full conversation the request carries.
        :param error: The 400 the server raised.
        :return: The server's completion for the resent turn.
        :raises BadRequestError: When the 400 was not a context-length refusal.
        :raises ContextWindowExhausted: When the named window leaves no room to
            answer, or the server refuses the narrowed turn as well.
        """
        window = _named_context_window(error)
        if window is None:
            raise error
        self._context_window = window
        self._context_window_asked = True
        reported_prompt, exact = _reported_prompt_tokens(error)
        if reported_prompt is not None and exact:
            self._counted_messages = len(messages)
            self._counted_prompt_tokens = reported_prompt
        request["max_tokens"] = self._generation_budget(
            messages, request.get("tools"),
            at_least=0 if exact else reported_prompt or 0,
        )
        try:
            return self._create_with_backoff(request)
        except BadRequestError as retry_error:
            raise ContextWindowExhausted(
                f"{self.base_url} refused the turn for context length even after "
                f"narrowing generation to {request['max_tokens']} of {window} "
                f"tokens: {retry_error}"
            ) from retry_error

    def reply(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        thinking: bool | None = None,
    ) -> Reply:
        """Send one request and return the assistant's turn.

        :param messages: Full conversation so far, in OpenAI message shape.
        :param tools: Tool schemas the model may call; ``None`` withdraws them,
            which forces a text-only turn.
        :param thinking: ``False`` asks a hybrid reasoning model's chat template
            to answer without reasoning on this request; ``None`` leaves the
            configured behaviour. A template that does not read the switch
            ignores it.
        :return: The parsed assistant turn, carrying at most one tool call
            even when the model returned several; not every chat template
            can represent more than one when that turn is later replayed.
        :rtype: Reply
        :raises ModelUnreachable: When the endpoint did not answer at all.
        :raises ContextWindowExhausted: When the conversation leaves no room to
            answer, so the server refuses the request -- whether that is caught
            before the request or from the server's own 400.
        """
        budget = self._generation_budget(messages, tools)
        request: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "max_tokens": budget,
        }
        # Left out, not sent as a default of ours, so the server's own applies:
        # vLLM takes it from --override-generation-config, else from the
        # checkpoint's generation_config.json.
        if self.temperature is not None:
            request["temperature"] = self.temperature
        extra_body = self._extra_body(thinking)
        if extra_body:
            request["extra_body"] = extra_body
        if tools:
            request["tools"] = tools
            # A hint, not a guarantee: some servers filter a completion down to
            # one tool call when this is explicitly false, others ignore it
            # entirely and leave the decision to the model. Either way it is
            # harmless to send, and the truncation below guarantees the actual
            # invariant regardless of whether this was honoured.
            request["parallel_tool_calls"] = False
        try:
            response = self._create_with_backoff(request)
        except BadRequestError as error:
            response = self._retry_within_named_window(request, messages, error)
        # A retry within a newly learned window resent with a narrower ceiling;
        # report the budget the answered request actually carried.
        budget = request["max_tokens"]
        choice = response.choices[0]
        message = choice.message
        replayed = message.model_dump(exclude_none=True)
        # Kept to at most one call, unconditionally, for every server: a turn
        # with no tool call still gets an explicit "tool_calls": [] from some
        # servers rather than the field being left out (exclude_none above
        # only drops None, not an empty list), and a turn with several is not
        # something every chat template can represent when that message is
        # replayed as history later -- vLLM's llama3_json accepts nothing but
        # exactly one, in either direction. Dropping the extra calls here
        # costs a model that really can batch several in one turn a few more
        # turns in the rare case it tries to, in exchange for this staying
        # correct regardless of which server answered.
        raw_tool_calls = list(message.tool_calls or [])
        kept_tool_calls = raw_tool_calls[:1]
        if len(raw_tool_calls) > 1:
            print(
                f"the model returned {len(raw_tool_calls)} tool calls in one "
                "turn; keeping only the first and dropping the rest",
                file=sys.stderr, flush=True,
            )
        parsed_tool_calls = [
            _with_structure_restored(_parse_tool_call(call), tools)
            for call in kept_tool_calls
        ]
        if parsed_tool_calls and parsed_tool_calls[0].restored:
            print(
                "the model sent structured arguments as text; decoded "
                + ", ".join(parsed_tool_calls[0].restored),
                file=sys.stderr, flush=True,
            )
        if kept_tool_calls:
            replayed["tool_calls"] = (replayed.get("tool_calls") or [])[:1]
            # A strict server refuses the whole next request when a replayed
            # call's arguments are not valid JSON, so the history carries what
            # was actually acted on: the first of several glued objects, or an
            # empty object for a call that could not be decoded at all. That
            # call's tool result still carries the decode error, which is what
            # the model needs to correct itself.
            raw_arguments = kept_tool_calls[0].function.arguments or "{}"
            replay_arguments = _replayable_arguments(raw_arguments, parsed_tool_calls[0])
            if replay_arguments != raw_arguments and replayed["tool_calls"]:
                if (parsed_tool_calls[0].decode_error is None
                        and not parsed_tool_calls[0].restored):
                    print(
                        "the model's tool call carried several argument objects; "
                        "keeping only the first",
                        file=sys.stderr, flush=True,
                    )
                replayed["tool_calls"][0]["function"]["arguments"] = replay_arguments
        else:
            replayed.pop("tool_calls", None)
        # Only a string finish reason is meaningful; anything else (a server that
        # omits the field, a test double) is reported as unknown.
        finish_reason = getattr(choice, "finish_reason", None)
        if not isinstance(finish_reason, str):
            finish_reason = ""
        response_model = getattr(response, "model", None)
        if not isinstance(response_model, str):
            response_model = ""
        # A reasoning model returns its thinking in a separate field. Qwen's own
        # guidance is not to feed previous thinking back in, and some servers
        # reject the field on input, so it is logged but not replayed.
        # vLLM 0.27 renamed ``reasoning_content`` to ``reasoning``. Remove both
        # spellings so hidden thinking is never replayed into the next request.
        reasoning = replayed.pop("reasoning", None)
        legacy_reasoning = replayed.pop("reasoning_content", None)
        reasoning = reasoning or legacy_reasoning
        usage = response.usage.model_dump() if response.usage else {}
        if isinstance(usage.get("prompt_tokens"), int):
            # Anchor the next turn's estimate on what the server actually counted.
            self._counted_messages = len(messages)
            self._counted_prompt_tokens = usage["prompt_tokens"]
        return Reply(
            text=message.content or "",
            reasoning=reasoning or "",
            tool_calls=parsed_tool_calls,
            message=replayed,
            usage=usage,
            finish_reason=finish_reason,
            generation_budget=budget,
            response_model=response_model,
        )


def _retry_after(error: OpenAIError) -> float | None:
    """Return the wait the refusing server asked for, when it named one.

    :param error: The refusal raised by the client library.
    :return: Seconds to wait, or ``None`` when no usable header was sent.
    :rtype: float | None
    """
    response = getattr(error, "response", None)
    header = getattr(response, "headers", {}).get("retry-after") if response else None
    try:
        return float(header) if header is not None else None
    except (TypeError, ValueError):
        return None


def _published_window(entry: Any) -> int | None:
    """Return the context length a listed model publishes, if it publishes one.

    The field is not part of the OpenAI protocol, so each server names it
    differently: vLLM reports ``max_model_len``, Mistral ``max_context_length``.
    A server that reports neither leaves the window unknown.

    :param entry: One model as the server listed it.
    :return: Tokens the server accepts per request, or ``None``.
    :rtype: int | None
    """
    for name in _CONTEXT_WINDOW_FIELDS:
        length = getattr(entry, name, None)
        if isinstance(length, int) and not isinstance(length, bool):
            return length
    return None


def _named_context_window(error: BadRequestError) -> int | None:
    """Return the context length a 400 names, when it is a context-length refusal.

    :param error: The 400 the server raised.
    :return: Tokens the server accepts per request, or ``None`` when the message
        is about something else.
    :rtype: int | None
    """
    match = _CONTEXT_LIMIT_PATTERN.search(_error_message(error))
    return int(match.group(1) or match.group(2)) if match else None


def _reported_prompt_tokens(error: BadRequestError) -> tuple[int | None, bool]:
    """Return the prompt size a context-length 400 reports, if it states one.

    :param error: The 400 the server raised.
    :return: Input tokens the server named, or ``None`` when it named no
        figure; and whether that figure is a count rather than an "at least"
        lower bound.
    :rtype: tuple[int | None, bool]
    """
    message = _error_message(error)
    match = _PROMPT_TOKENS_PATTERN.search(message)
    if not match:
        return None, False
    floor = message[:match.start()].rstrip().lower().endswith("at least")
    return int(match.group(1)), not floor


def _characters(messages: list[dict[str, Any]]) -> int:
    """Return the serialized length of some messages, in characters."""
    return sum(len(json.dumps(message, default=str)) for message in messages)


def _tokenize_url(base_url: str) -> str:
    """Return where a vLLM server behind ``base_url`` counts tokens.

    :param base_url: The OpenAI-compatible endpoint, usually ending in ``/v1``.
    :return: The tokenizer URL at the server's root.
    :rtype: str
    """
    root = base_url.rstrip("/")
    if root.endswith("/v1"):
        root = root[:-len("/v1")]
    return root + _TOKENIZE_PATH


def _error_message(error: OpenAIError) -> str:
    """Return the human-readable text of a client-library error.

    :param error: The error the client library raised.
    :return: The server's message, or the string form of the error.
    :rtype: str
    """
    return str(getattr(error, "message", "") or error)


def _replayable_arguments(raw: str, call: ToolCall) -> str:
    """Return argument text a strict server accepts when the call is replayed.

    :param raw: The argument string the model produced.
    :param call: That call as decoded by :func:`_parse_tool_call`.
    :return: ``raw`` when it is valid JSON, the kept first object when several
        were glued together or text was decoded into structure, or an empty
        object when nothing could be decoded.
    :rtype: str
    """
    if call.decode_error is not None:
        return "{}"
    if call.restored:
        # The history shows what was acted on, so the next turn sees its own
        # arguments in the shape the tool expects rather than as text again.
        return json.dumps(call.arguments, ensure_ascii=False)
    try:
        json.loads(raw)
    except json.JSONDecodeError:
        return json.dumps(call.arguments)
    return raw


def _repeating(text: str) -> bool:
    """Tell whether a text has begun repeating itself word for word.

    :param text: Reasoning or visible text received so far.
    :return: Whether its last :data:`_REPETITION_WINDOW_CHARS` characters
        already occur :data:`_REPETITION_OCCURRENCES` times in it.
    :rtype: bool
    """
    if len(text) < _REPETITION_WINDOW_CHARS * _REPETITION_OCCURRENCES:
        return False
    return text.count(text[-_REPETITION_WINDOW_CHARS:]) >= _REPETITION_OCCURRENCES


def _assembled(stream: Any) -> ChatCompletion:
    """Collect a streamed reply into the completion a plain request returns.

    Reasoning (``reasoning``, or ``reasoning_content`` before vLLM 0.27),
    visible text and tool-call fragments are accumulated chunk by chunk. When
    the reasoning or the text starts repeating itself (:func:`_repeating`),
    the stream is closed, which makes vLLM abort the generation, and the
    completion carries the reasoning so far, no text, no tool call and the
    finish reason :data:`REPETITION_FINISH_REASON`. The caller then treats it
    as a turn that produced only reasoning.

    :param stream: The chunk stream the client library returned.
    :return: The assembled completion.
    :rtype: ChatCompletion
    """
    texts = {"reasoning": [], "content": []}
    sizes = {"reasoning": 0, "content": 0}
    checked = {"reasoning": 0, "content": 0}
    calls: dict[int, dict[str, Any]] = {}
    finish_reason: Any = None
    usage: Any = None
    identifier, created, model = "", 0, ""
    repeated = False
    for chunk in stream:
        identifier = getattr(chunk, "id", None) or identifier
        created = getattr(chunk, "created", None) or created
        model = getattr(chunk, "model", None) or model
        if getattr(chunk, "usage", None) is not None:
            usage = chunk.usage
        if not chunk.choices:
            continue
        choice = chunk.choices[0]
        finish_reason = choice.finish_reason or finish_reason
        delta = choice.delta
        pieces = {
            "reasoning": (getattr(delta, "reasoning", None)
                          or getattr(delta, "reasoning_content", None)),
            "content": delta.content,
        }
        for key, piece in pieces.items():
            if not isinstance(piece, str) or not piece:
                continue
            texts[key].append(piece)
            sizes[key] += len(piece)
            if sizes[key] - checked[key] >= _REPETITION_CHECK_CHARS:
                checked[key] = sizes[key]
                if _repeating("".join(texts[key])):
                    repeated = True
        for fragment in delta.tool_calls or []:
            call = calls.setdefault(fragment.index, {
                "id": "", "type": "function", "function": {"name": "", "arguments": ""},
            })
            if fragment.id:
                call["id"] = fragment.id
            if fragment.function is not None:
                if fragment.function.name:
                    call["function"]["name"] += fragment.function.name
                if fragment.function.arguments:
                    call["function"]["arguments"] += fragment.function.arguments
        if repeated:
            stream.close()
            break
    message: dict[str, Any] = {"role": "assistant"}
    reasoning = "".join(texts["reasoning"])
    if reasoning:
        message["reasoning"] = reasoning
    if not repeated:
        message["content"] = "".join(texts["content"]) or None
        if calls:
            message["tool_calls"] = [calls[index] for index in sorted(calls)]
    completion = ChatCompletion.model_validate({
        "id": identifier or "streamed",
        "object": "chat.completion",
        "created": created or 0,
        "model": model or "",
        # Validated with a placeholder: the library admits only the finish
        # reasons OpenAI defines, and the real one may be absent or ours.
        "choices": [{"index": 0, "message": message, "finish_reason": "stop"}],
        "usage": usage.model_dump() if usage is not None else None,
    })
    completion.choices[0].finish_reason = (
        REPETITION_FINISH_REASON if repeated else finish_reason)
    return completion


def _parse_tool_call(call: Any) -> ToolCall:
    """Decode one tool call, keeping a JSON failure as data rather than raising.

    A model that emits malformed arguments should be told so and get another
    turn, exactly as it would for any other rejected call.

    :param call: A tool call object from the client library.
    :return: The decoded call.
    :rtype: ToolCall
    """
    text = call.function.arguments or "{}"
    try:
        arguments = json.loads(text)
    except json.JSONDecodeError as error:
        # A server that ignores parallel_tool_calls may glue several calls'
        # argument objects into one string (Gemma 4 behind OpenRouter did, on
        # every first design turn). Keep the first object, as reply() keeps
        # only the first of several separate calls; anything that does not
        # even start with valid JSON stays a decode error.
        try:
            arguments, _ = json.JSONDecoder().raw_decode(text.lstrip())
        except json.JSONDecodeError:
            return ToolCall(id=call.id, name=call.function.name, decode_error=str(error))
    if not isinstance(arguments, dict):
        return ToolCall(
            id=call.id,
            name=call.function.name,
            decode_error="tool arguments must be a JSON object",
        )
    return ToolCall(id=call.id, name=call.function.name, arguments=arguments)


#: An opening tool-call parameter tag, with or without a namespace prefix
#: (``<parameter name="x">``, ``<atem:parameter name="items">``). Some chat
#: templates write nested arguments this way, and a server parser that only
#: decodes the outer level leaves them inside a string argument.
_PARAMETER_OPEN = re.compile(r'<\s*(?:[\w.-]+:)?parameter\b[^>]*?name\s*=\s*"([^"]*)"[^>]*>')
_PARAMETER_CLOSE = re.compile(r'<\s*/\s*(?:[\w.-]+:)?parameter\s*>')
#: JSON-schema types that hold structure; a string is never decoded into another.
_STRUCTURED = {"array": list, "object": dict}


def _schema_types(schema: Any) -> set[str]:
    """Return the JSON-schema types a schema allows, ``type`` given as a word or a list."""
    declared = schema.get("type") if isinstance(schema, dict) else None
    if isinstance(declared, str):
        return {declared}
    return {item for item in declared if isinstance(item, str)} if isinstance(declared, list) else set()


def _json_value(text: str, wanted: tuple[type, ...]) -> Any:
    """Decode text holding one JSON value of a wanted type, or return ``None``.

    Trailing text after the value (a stray comma or bracket) is ignored, array
    items sent without their brackets (``{...}, {...}``) are wrapped, and an
    array whose closing bracket was cut off is closed.
    """
    candidates = [text]
    if list in wanted and text.startswith("{"):
        candidates.append("[" + text.rstrip().rstrip(",") + "]")
    if list in wanted and text.startswith("[") and not text.rstrip().endswith("]"):
        candidates.append(text.rstrip().rstrip(",") + "]")
    for candidate in candidates:
        try:
            value, _ = json.JSONDecoder().raw_decode(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(value, wanted):
            return value
    return None


def _parameter_pairs(text: str) -> dict[str, str] | None:
    """Read ``<parameter name="k">v</parameter>`` pairs into a mapping, or return ``None``.

    A closing tag may be missing; a value then runs to the next opening tag or
    the end of the text.
    """
    openings = list(_PARAMETER_OPEN.finditer(text))
    if not openings or text[:openings[0].start()].strip():
        return None
    pairs = {}
    for index, opening in enumerate(openings):
        end = openings[index + 1].start() if index + 1 < len(openings) else len(text)
        pairs[opening.group(1)] = _PARAMETER_CLOSE.sub("", text[opening.end():end]).strip()
    return pairs


def _from_text(text: str, types: set[str]) -> Any:
    """Decode text sent where the schema wants an array or object, or return ``None``.

    :param text: The string argument.
    :param types: The schema's types, at least one of them ``array`` or ``object``.
    :return: The decoded list or dict, or ``None`` when the text holds neither.
    """
    wanted = tuple(_STRUCTURED[name] for name in sorted(types) if name in _STRUCTURED)
    text = text.strip()
    if (value := _json_value(text, wanted)) is not None:
        return value
    pairs = _parameter_pairs(text)
    if pairs is None:
        return None
    # One wrapper around the whole value: <atem:parameter name="items">[...]
    if len(pairs) == 1 and (value := _json_value(next(iter(pairs.values())), wanted)) is not None:
        return value
    # Each tag one key of the object: <parameter name="status">supported ...
    return pairs if dict in wanted else None


def _undecodable_reason(text: str) -> str:
    """Say where text sent for an array or object stops being JSON."""
    try:
        json.loads(text.strip())
    except json.JSONDecodeError as error:
        return f"text that is not valid JSON ({error.msg} at character {error.pos})"
    return "text holding JSON of another type"


def _restored(value: Any, schema: Any, path: str, found: dict[str, list[str]]) -> Any:
    """Return ``value`` with every text the schema types as structure decoded.

    Walks ``properties`` and ``items`` of the schema and nothing else, so it
    follows whatever the tool declares and knows no field by name. Decoded
    paths go to ``found["restored"]``, text that would not decode to
    ``found["undecoded"]`` with the reason.
    """
    types = _schema_types(schema)
    if isinstance(value, str) and value.strip() and types & set(_STRUCTURED) \
            and "string" not in types:
        decoded = _from_text(value, types)
        if decoded is None:
            found["undecoded"].append(f"{path}: {_undecodable_reason(value)}")
        else:
            found["restored"].append(path)
            value = decoded
    # An array sent inside an object of one key, the way some chat templates
    # name an array's items: {"items": [...]}.
    if "array" in types and "object" not in types and isinstance(value, dict) \
            and len(value) == 1 and isinstance(next(iter(value.values())), list):
        found["restored"].append(path)
        value = next(iter(value.values()))
    if isinstance(value, dict) and isinstance(schema, dict):
        properties = schema.get("properties")
        if isinstance(properties, dict):
            value = {key: (_restored(item, properties[key], f"{path}.{key}" if path else key,
                                     found) if key in properties else item)
                     for key, item in value.items()}
    if isinstance(value, list) and isinstance(schema, dict) and isinstance(schema.get("items"), dict):
        value = [_restored(item, schema["items"], f"{path}[{index}]", found)
                 for index, item in enumerate(value)]
    return value


def restore_structured(
    arguments: dict[str, Any], parameters: Any,
) -> tuple[dict[str, Any], list[str], list[str]]:
    """Decode arguments the tool's schema types as an array or object but that came otherwise.

    Some models and server parsers deliver a nested argument as a string: JSON
    text, JSON wrapped in a leftover parameter tag, array items without their
    brackets, an array missing its closing bracket, or an object as a run of
    parameter tags; or an array inside an object of one key. Refusing it as
    "must be a list" tells the model nothing it can act on, since it believes
    it sent one. Only the types the tool schema declares are consulted; a
    string the schema allows as a string is left alone, and text that decodes
    to neither is left for the tool's own checks to refuse.

    :param arguments: The decoded top-level arguments.
    :param parameters: The tool's ``parameters`` JSON schema.
    :return: The arguments, decoded where needed; the paths that were; and,
        for text that would not decode, its path and why.
    """
    found: dict[str, list[str]] = {"restored": [], "undecoded": []}
    value = _restored(arguments, parameters, "", found)
    return (value if isinstance(value, dict) else arguments), found["restored"], found["undecoded"]


def _with_structure_restored(call: ToolCall, tools: list[dict[str, Any]] | None) -> ToolCall:
    """Apply :func:`restore_structured` with the schema of the tool the call names."""
    if call.decode_error is not None:
        return call
    schema = next((tool.get("function", {}).get("parameters") for tool in tools or []
                   if tool.get("function", {}).get("name") == call.name), None)
    if not isinstance(schema, dict):
        return call
    arguments, restored, undecoded = restore_structured(call.arguments, schema)
    return ToolCall(id=call.id, name=call.name, arguments=arguments, restored=restored,
                    undecoded=undecoded)
