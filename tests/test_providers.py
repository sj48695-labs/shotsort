import json
from pathlib import Path
import subprocess
import unittest
from types import SimpleNamespace

import providers


class ProviderConfigTest(unittest.TestCase):
    def test_local_is_safe_default(self):
        self.assertEqual(providers.resolve_config(env={}), providers.ProviderConfig("local"))

    def test_aliases_and_environment_precedence(self):
        cfg = providers.resolve_config("codex", env={
            "SHOTSORT_AI_MODEL": "chosen-model", "OPENAI_MODEL": "fallback",
            "OPENAI_API_KEY": "secret",
        })
        self.assertEqual((cfg.provider, cfg.model, cfg.api_key),
                         ("openai", "chosen-model", "secret"))
        self.assertEqual(providers.resolve_config("grok", env={"XAI_MODEL": "g",
                         "XAI_API_KEY": "x"}).provider, "xai")

    def test_remote_requires_explicit_model_and_key(self):
        with self.assertRaisesRegex(ValueError, "모델"):
            providers.validate_config(providers.ProviderConfig("openai", api_key="x"))
        with self.assertRaisesRegex(ValueError, "OPENAI_API_KEY"):
            providers.validate_config(providers.ProviderConfig("openai", model="m"))

    def test_screen_key_overrides_environment_without_changing_it(self):
        env = {"OPENAI_API_KEY": "environment-key"}
        cfg = providers.resolve_config("openai", "chosen-model", env, api_key="screen-key")
        providers.validate_config(cfg)
        self.assertEqual(cfg.api_key, "screen-key")
        self.assertEqual(env, {"OPENAI_API_KEY": "environment-key"})
        self.assertEqual(providers.resolve_config("openai", "m", env).api_key,
                         "environment-key")


class ExecutionPolicyTest(unittest.TestCase):
    def test_explicit_pc_accounts_report_cli_execution_without_api_consent(self):
        for provider, method in (("codex_cli", providers.ExecutionMethod.CODEX_CLI),
                                 ("claude_cli", providers.ExecutionMethod.CLAUDE_CLI)):
            with self.subTest(provider=provider):
                config = providers.ProviderConfig(provider, "approved-model")
                plan = providers.resolve_execution("direct", config)
                self.assertEqual(plan.method, method)
                self.assertIs(plan.config, config)
                self.assertTrue(plan.status.external_transfer)
                image_plan = providers.resolve_execution("direct", config, with_image=True)
                self.assertEqual(image_plan.method, providers.ExecutionMethod.LOCAL)
                self.assertFalse(image_plan.status.external_transfer)

    def test_auto_prefers_verified_codex_cli_over_consented_api(self):
        capability = providers.ProviderCapability.codex_cli(
            available=True, logged_in=True, supports_images=True,
            supports_structured_output=True)
        plan = providers.resolve_execution(
            providers.AnalysisMode.AUTO,
            providers.ProviderConfig("openai", "gpt-test", "secret"),
            api_consent=True, cli_capability=capability)
        self.assertEqual(plan.method, providers.ExecutionMethod.CODEX_CLI)
        self.assertEqual(plan.status.provider, "codex")

    def test_auto_does_not_pass_anthropic_default_model_to_codex(self):
        capability = providers.ProviderCapability.codex_cli(available=True, logged_in=True)
        plan = providers.resolve_execution(
            "auto", providers.ProviderConfig("anthropic", None, "key"),
            api_consent=True, cli_capability=capability,
        )
        self.assertEqual(plan.method, providers.ExecutionMethod.CODEX_CLI)
        self.assertIsNone(plan.status.model)
        self.assertTrue(plan.status.external_transfer)

    def test_auto_does_not_pass_api_model_to_codex(self):
        capability = providers.ProviderCapability.codex_cli(available=True, logged_in=True)
        plan = providers.resolve_execution(
            "auto", providers.ProviderConfig("anthropic", "claude-api-model", "key"),
            api_consent=True, cli_capability=capability,
        )
        self.assertEqual(plan.method, providers.ExecutionMethod.CODEX_CLI)
        self.assertIsNone(plan.status.model)

    def test_auto_uses_only_consented_api_then_local(self):
        config = providers.ProviderConfig("openai", "gpt-test", "secret")
        unavailable = providers.ProviderCapability.codex_cli(
            available=False, reason="not installed")
        def no_claude(command, **kwargs):
            raise FileNotFoundError(command[0])
        unconsented = providers.resolve_execution(
            "auto", config, api_consent=False, cli_capability=unavailable,
            runner=no_claude)
        self.assertEqual(unconsented.method, providers.ExecutionMethod.LOCAL)
        self.assertIn("동의", unconsented.status.fallback_reason)

        consented = providers.resolve_execution(
            "auto", config, api_consent=True, cli_capability=unavailable,
            runner=no_claude)
        self.assertEqual(consented.method, providers.ExecutionMethod.API)
        self.assertEqual(consented.status.provider, "openai")

    def test_legacy_codex_capability_still_checks_claude(self):
        codex_missing = providers.ProviderCapability.codex_cli(available=False)
        def runner(command, **kwargs):
            if command == ["claude", "--help"]:
                return SimpleNamespace(returncode=0, stdout="-p --json-schema --output-format", stderr="")
            return SimpleNamespace(returncode=0, stdout='{"loggedIn": true}', stderr="")
        plan = providers.resolve_execution(
            "auto", providers.ProviderConfig("local"), cli_capability=codex_missing,
            runner=runner,
        )
        self.assertEqual(plan.method, providers.ExecutionMethod.CLAUDE_CLI)

    def test_auto_uses_verified_claude_after_codex_for_text_only_analysis(self):
        codex_missing = providers.ProviderCapability.codex_cli(available=False)
        claude_ready = providers.ProviderCapability.claude_cli(available=True, logged_in=True)
        plan = providers.resolve_execution(
            "auto", providers.ProviderConfig("anthropic", "api-model", "key"),
            cli_capabilities={"codex": codex_missing, "claude": claude_ready},
        )
        self.assertEqual(plan.method, providers.ExecutionMethod.CLAUDE_CLI)
        self.assertEqual(plan.status.provider, "claude")
        self.assertIsNone(plan.status.model)

    def test_cli_mode_passes_explicit_model_to_claude(self):
        plan = providers.resolve_execution(
            "cli", providers.ProviderConfig("anthropic", "claude-model"),
            cli_capabilities={
                "codex": providers.ProviderCapability.codex_cli(available=False),
                "claude": providers.ProviderCapability.claude_cli(available=True, logged_in=True),
            },
        )
        self.assertEqual(plan.method, providers.ExecutionMethod.CLAUDE_CLI)
        self.assertEqual(plan.config.model, "claude-model")
        self.assertEqual(plan.status.model, "claude-model")

    def test_auto_skips_claude_when_image_transfer_is_requested(self):
        codex_missing = providers.ProviderCapability.codex_cli(available=False)
        claude_ready = providers.ProviderCapability.claude_cli(available=True, logged_in=True)
        plan = providers.resolve_execution(
            "auto", providers.ProviderConfig("anthropic", "api-model", "key"),
            with_image=True,
            cli_capabilities={"codex": codex_missing, "claude": claude_ready},
        )
        self.assertEqual(plan.method, providers.ExecutionMethod.LOCAL)
        self.assertIn("이미지", plan.status.fallback_reason)

    def test_api_mode_never_selects_a_different_paid_provider(self):
        plan = providers.resolve_execution(
            "api", providers.ProviderConfig("anthropic", "claude-test", "key"),
            api_consent=False)
        self.assertEqual(plan.method, providers.ExecutionMethod.LOCAL)
        self.assertNotIn("openai", plan.status.provider)


class CodexCliProviderTest(unittest.TestCase):
    def test_capability_probe_requires_installed_logged_in_image_and_schema(self):
        calls = []
        def runner(command, **kwargs):
            calls.append((command, kwargs))
            if command[1:] == ["exec", "--help"]:
                return SimpleNamespace(returncode=0, stdout="--image FILE --output-schema FILE --output-last-message FILE", stderr="")
            return SimpleNamespace(returncode=0, stdout="Logged in", stderr="")

        capability = providers.probe_codex_cli(runner=runner)
        self.assertTrue(capability.ready_for(with_image=False))
        self.assertEqual(calls[0][0], ["codex", "exec", "--help"])
        self.assertEqual(calls[1][0], ["codex", "login", "status"])

    def test_capability_probe_rejects_cli_without_image_or_schema_flags(self):
        def runner(command, **kwargs):
            return SimpleNamespace(returncode=0, stdout="--output-schema FILE", stderr="")

        capability = providers.probe_codex_cli(runner=runner)
        self.assertFalse(capability.ready)
        self.assertIn("이미지 입력", capability.reason)

    def test_cli_runs_read_only_ephemeral_with_image_schema_and_parses_json(self):
        seen = {}
        def runner(command, **kwargs):
            seen.update(command=command, kwargs=kwargs)
            image = Path(command[command.index("--image") + 1])
            self.assertEqual(image.read_bytes(), b"hello")
            Path(command[command.index("--output-last-message") + 1]).write_text('{"project": "act"}')
            return SimpleNamespace(returncode=0, stdout="progress output", stderr="")

        adapter = providers.CodexCliProvider(providers.ProviderConfig("codex", "gpt-test"),
                                             runner=runner, timeout=12)
        result = adapter.generate_json(system="system", prompt="classify", schema={"type": "object"},
                                       image_b64="aGVsbG8=")
        self.assertEqual(result, {"project": "act"})
        self.assertFalse(Path(seen["command"][seen["command"].index("--image") + 1]).exists())
        self.assertEqual(seen["kwargs"]["input"], "system\n\nclassify")
        self.assertIn("--sandbox", seen["command"])
        self.assertIn("read-only", seen["command"])
        self.assertIn("--ephemeral", seen["command"])
        self.assertIn("--image", seen["command"])
        self.assertIn("--output-schema", seen["command"])
        self.assertTrue(seen["command"][seen["command"].index("--image") + 1].endswith(".jpg"))
        self.assertEqual(
            seen["command"][seen["command"].index("--model") + 1], "gpt-test"
        )
        self.assertEqual(seen["kwargs"]["timeout"], 12)

    def test_cli_timeout_and_bad_json_are_classified_and_masked(self):
        def timeout_runner(command, **kwargs):
            raise subprocess.TimeoutExpired(command, kwargs["timeout"], stderr="Bearer abcdef")
        adapter = providers.CodexCliProvider(providers.ProviderConfig("codex"), runner=timeout_runner)
        with self.assertRaisesRegex(providers.ExecutionTimeout, "실행 시간이 초과"):
            adapter.generate_json(system="s", prompt="p", schema={"type": "object"})

        def malformed_runner(command, **kwargs):
            return SimpleNamespace(returncode=0, stdout="not-json", stderr="sk-secret-token")
        adapter = providers.CodexCliProvider(providers.ProviderConfig("codex"), runner=malformed_runner)
        with self.assertRaises(providers.StructuredOutputError) as raised:
            adapter.generate_json(system="s", prompt="p", schema={"type": "object"})
        self.assertNotIn("sk-secret-token", str(raised.exception))

    def test_mask_secret_hides_keys_authorization_and_cli_stderr(self):
        message = ("OPENAI_API_KEY=sk-secret-token ANTHROPIC_AUTH_TOKEN=secret-token "
                   "Bearer abcdefghijkl -- sk-another-secret")
        masked = providers.mask_secret(message)
        self.assertNotIn("secret-token", masked)
        self.assertNotIn("abcdefghijkl", masked)
        self.assertIn("OPENAI_API_KEY=***", masked)
        self.assertIn("ANTHROPIC_AUTH_TOKEN=***", masked)


class ClaudeCliProviderTest(unittest.TestCase):
    def test_capability_probe_requires_print_schema_json_and_login(self):
        calls = []
        def runner(command, **kwargs):
            calls.append(command)
            if command == ["claude", "--help"]:
                return SimpleNamespace(returncode=0, stdout="-p --json-schema --output-format", stderr="")
            return SimpleNamespace(returncode=0, stdout='{"loggedIn": true}', stderr="")

        capability = providers.probe_claude_cli(runner=runner)
        self.assertTrue(capability.ready_for(with_image=False))
        self.assertFalse(capability.supports_images)
        self.assertEqual(calls, [["claude", "--help"], ["claude", "auth", "status"]])

    def test_cli_uses_noninteractive_schema_and_unwraps_json_result(self):
        seen = {}
        def runner(command, **kwargs):
            seen.update(command=command, kwargs=kwargs)
            return SimpleNamespace(returncode=0, stdout='{"result":"{\\"project\\": \\"act\\"}"}', stderr="")

        adapter = providers.ClaudeCliProvider(providers.ProviderConfig("claude"), runner=runner)
        result = adapter.generate_json(system="system", prompt="classify", schema={"type": "object"})
        self.assertEqual(result, {"project": "act"})
        self.assertIn("-p", seen["command"])
        self.assertIn("--json-schema", seen["command"])
        self.assertIn("--output-format", seen["command"])
        self.assertIn("--no-session-persistence", seen["command"])
        self.assertIn("--tools", seen["command"])

    def test_cli_refuses_images_and_masks_errors(self):
        adapter = providers.ClaudeCliProvider(providers.ProviderConfig("claude"))
        with self.assertRaises(providers.CapabilityError):
            adapter.generate_json(system="s", prompt="p", schema={"type": "object"}, image_b64="aGVsbG8=")



    def test_structured_envelopes_and_required_keys(self):
        for envelope in ({"structured_output": {"project": "demo"}},
                         {"result": '{"project": "demo"}'}):
            adapter = providers.ClaudeCliProvider(providers.ProviderConfig("claude"),
                runner=lambda *a, **k: SimpleNamespace(returncode=0, stdout=json.dumps(envelope), stderr=""))
            self.assertEqual(adapter.generate_json(system="s", prompt="p",
                schema={"required": ["project"]}), {"project": "demo"})
        for envelope in ({"structured_output": {}}, {"is_error": True}, [], {"result": "bad"}):
            adapter = providers.ClaudeCliProvider(providers.ProviderConfig("claude"),
                runner=lambda *a, **k: SimpleNamespace(returncode=0, stdout=json.dumps(envelope), stderr=""))
            with self.assertRaises(providers.StructuredOutputError):
                adapter.generate_json(system="s", prompt="p", schema={"required": ["project"]})

    def test_probes_fail_closed_on_missing_timeout_and_auth_failure(self):
        for probe in (providers.probe_codex_cli, providers.probe_claude_cli):
            for stage in (0, 1):
                for failure in (FileNotFoundError(), subprocess.TimeoutExpired("cli", 5),
                                SimpleNamespace(returncode=1, stdout="", stderr="sk-secret-token")):
                    calls = []
                    def runner(command, **kwargs):
                        calls.append(command)
                        if len(calls) - 1 == stage:
                            if isinstance(failure, Exception):
                                raise failure
                            return failure
                        return SimpleNamespace(returncode=0,
                            stdout="--image --output-schema --output-last-message -p --json-schema --output-format", stderr="")
                    with self.subTest(probe=probe.__name__, stage=stage, failure=failure):
                        capability = probe(runner=runner)
                        self.assertFalse(capability.ready_for(with_image=False))
                        self.assertNotIn("sk-secret-token", capability.reason)


class ProviderCallTest(unittest.TestCase):
    def test_cli_diagnostics_never_expose_unrecognized_credentials_or_input(self):
        diagnostic = "공급자별_인증값 또는 사용자의 입력 내용"
        for name, adapter_type, probe in (
            ("codex", providers.CodexCliProvider, providers.probe_codex_cli),
            ("claude", providers.ClaudeCliProvider, providers.probe_claude_cli),
        ):
            for failure in (SimpleNamespace(returncode=1, stdout=diagnostic, stderr=diagnostic),
                            SimpleNamespace(returncode=0, stdout="잘못된 JSON", stderr=diagnostic),
                            subprocess.TimeoutExpired("cli", 5, stderr=diagnostic),
                            OSError(diagnostic)):
                with self.subTest(name=name, failure=type(failure).__name__):
                    def runner(*args, **kwargs):
                        if isinstance(failure, Exception):
                            raise failure
                        return failure
                    capability = probe(runner=runner)
                    self.assertNotIn(diagnostic, capability.reason or "")
                    adapter = adapter_type(providers.ProviderConfig(name), runner=runner)
                    with self.assertRaises(providers.ProviderError) as raised:
                        adapter.generate_json(system="분류", prompt="입력", schema={"type": "object"})
                    self.assertNotIn(diagnostic, str(raised.exception))

    def test_api_model_list_returns_sorted_ids(self):
        client = SimpleNamespace(models=SimpleNamespace(
            list=lambda: SimpleNamespace(data=[SimpleNamespace(id="z"), SimpleNamespace(id="a")])
        ))
        models = providers.list_api_models(
            providers.ProviderConfig("openai", api_key="key"), client
        )
        self.assertEqual(models, ["a", "z"])

    def test_anthropic_structured_call_with_image(self):
        seen = {}
        class Messages:
            def create(self, **kwargs):
                seen.update(kwargs)
                return SimpleNamespace(content=[SimpleNamespace(
                    type="text", text=json.dumps({"project": "act"}))])
        adapter = providers.AnthropicProvider(
            providers.ProviderConfig("anthropic", "model-a", "key"),
            SimpleNamespace(messages=Messages()))
        result = adapter.generate_json(system="sys", prompt="hello", schema={"type": "object"},
                                       image_b64="abc")
        self.assertEqual(result, {"project": "act"})
        self.assertEqual(seen["model"], "model-a")
        self.assertEqual(seen["messages"][0]["content"][0]["type"], "image")

    def test_openai_responses_call(self):
        seen = {}
        class Responses:
            def create(self, **kwargs):
                seen.update(kwargs)
                return SimpleNamespace(output_text=json.dumps({"group": "act"}))
        adapter = providers.OpenAIProvider(
            providers.ProviderConfig("openai", "model-o", "key"),
            SimpleNamespace(responses=Responses()))
        result = adapter.generate_json(system="sys", prompt="hello", schema={"type": "object"})
        self.assertEqual(result, {"group": "act"})
        self.assertEqual(seen["model"], "model-o")
        self.assertEqual(seen["text"]["format"]["type"], "json_schema")

    def test_xai_compatible_chat_call(self):
        seen = {}
        class Completions:
            def create(self, **kwargs):
                seen.update(kwargs)
                message = SimpleNamespace(content=json.dumps({"group": "act"}))
                return SimpleNamespace(choices=[SimpleNamespace(message=message)])
        client = SimpleNamespace(chat=SimpleNamespace(completions=Completions()))
        adapter = providers.XAIProvider(
            providers.ProviderConfig("xai", "model-x", "key", "https://api.x.ai/v1"),
            client)
        self.assertEqual(adapter.generate_json(system="sys", prompt="hello",
                         schema={"type": "object"}), {"group": "act"})
        self.assertEqual(seen["response_format"]["type"], "json_schema")


if __name__ == "__main__":
    unittest.main()
