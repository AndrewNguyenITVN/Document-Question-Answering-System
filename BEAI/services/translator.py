import html
import json
import logging
import os
import re
import threading
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from copy import copy
from string import Template
from typing import cast

import requests
import openai
import ollama

from cache import TranslationCache
from config import ConfigManager


from tenacity import retry, retry_if_exception_type
from tenacity import stop_after_attempt
from tenacity import wait_exponential


logger = logging.getLogger(__name__)


def remove_control_characters(s):
    return "".join(ch for ch in s if unicodedata.category(ch)[0] != "C")


class BaseTranslator:
    name = "base"
    envs = {}
    lang_map: dict[str, str] = {}
    CustomPrompt = False

    def __init__(self, lang_in: str, lang_out: str, model: str, ignore_cache: bool):
        lang_in = self.lang_map.get(lang_in.lower(), lang_in)
        lang_out = self.lang_map.get(lang_out.lower(), lang_out)
        self.lang_in = lang_in
        self.lang_out = lang_out
        self.model = model
        self.ignore_cache = ignore_cache

        self.cache = TranslationCache(
            self.name,
            {
                "lang_in": lang_in,
                "lang_out": lang_out,
                "model": model,
            },
        )

    def set_envs(self, envs):
        self.envs = copy(self.envs)
        if ConfigManager.get_translator_by_name(self.name):
            self.envs = ConfigManager.get_translator_by_name(self.name)
        needUpdate = False
        for key in self.envs:
            if key in os.environ:
                self.envs[key] = os.environ[key]
                needUpdate = True
        if needUpdate:
            ConfigManager.set_translator_by_name(self.name, self.envs)
        if envs is not None:
            for key in envs:
                self.envs[key] = envs[key]
            ConfigManager.set_translator_by_name(self.name, self.envs)

    def add_cache_impact_parameters(self, k: str, v):
        self.cache.add_params(k, v)

    def translate(self, text: str, ignore_cache: bool = False) -> str:
        if not (self.ignore_cache or ignore_cache):
            cache = self.cache.get(text)
            if cache is not None:
                return cache

        translation = self.do_translate(text)
        self.cache.set(text, translation)
        return translation

    def do_translate(self, text: str) -> str:
        raise NotImplementedError

    def prompt(
        self, text: str, prompt_template: Template | None = None
    ) -> list[dict[str, str]]:
        try:
            return [
                {
                    "role": "user",
                    "content": cast(Template, prompt_template).safe_substitute(
                        {
                            "lang_in": self.lang_in,
                            "lang_out": self.lang_out,
                            "text": text,
                        }
                    ),
                }
            ]
        except AttributeError:  # `prompt_template` is None
            pass
        except Exception:
            logging.exception("Error parsing prompt, use the default prompt.")

        return [
            {
                "role": "user",
                "content": (
                    "You are a professional, authentic machine translation engine. "
                    "Only Output the translated text, do not include any other text."
                    "\n\n"
                    f"Translate the following markdown source text to {self.lang_out}. "
                    "Keep the formula notation {v*} unchanged. "
                    "Output translation directly without any additional text."
                    "\n\n"
                    f"Source Text: {text}"
                    "\n\n"
                    "Translated Text:"
                ),
            },
        ]

    def __str__(self):
        return f"{self.name} {self.lang_in} {self.lang_out} {self.model}"

    def get_rich_text_left_placeholder(self, id: int):
        return f"<b{id}>"

    def get_rich_text_right_placeholder(self, id: int):
        return f"</b{id}>"

    def get_formular_placeholder(self, id: int):
        return self.get_rich_text_left_placeholder(
            id
        ) + self.get_rich_text_right_placeholder(id)


class GoogleTranslator(BaseTranslator):
    name = "google"
    lang_map = {"zh": "zh-CN"}

    def __init__(self, lang_in, lang_out, model, ignore_cache=False, **kwargs):
        super().__init__(lang_in, lang_out, model, ignore_cache)
        self.session = requests.Session()
        self.endpoint = "https://translate.google.com/m"
        self.headers = {
            "User-Agent": "Mozilla/4.0 (compatible;MSIE 6.0;Windows NT 5.1;SV1;.NET CLR 1.1.4322;.NET CLR 2.0.50727;.NET CLR 3.0.04506.30)"
        }

    def do_translate(self, text):
        text = text[:5000]
        response = self.session.get(
            self.endpoint,
            params={"tl": self.lang_out, "sl": self.lang_in, "q": text},
            headers=self.headers,
        )
        re_result = re.findall(
            r'(?s)class="(?:t0|result-container)">(.*?)<', response.text
        )
        if response.status_code == 400:
            result = "IRREPARABLE TRANSLATION ERROR"
        else:
            response.raise_for_status()
            result = html.unescape(re_result[0])
        return remove_control_characters(result)


class BingTranslator(BaseTranslator):
    name = "bing"
    lang_map = {"zh": "zh-Hans"}

    def __init__(self, lang_in, lang_out, model, ignore_cache=False, **kwargs):
        super().__init__(lang_in, lang_out, model, ignore_cache)
        self.session = requests.Session()
        self.endpoint = "https://www.bing.com/translator"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0",
        }

    def find_sid(self):
        response = self.session.get(self.endpoint)
        response.raise_for_status()
        url = response.url[:-10]
        ig = re.findall(r"\"ig\":\"(.*?)\"", response.text)[0]
        iid = re.findall(r"data-iid=\"(.*?)\"", response.text)[-1]
        key, token = re.findall(
            r"params_AbusePreventionHelper\s=\s\[(.*?),\"(.*?)\",", response.text
        )[0]
        return url, ig, iid, key, token

    def do_translate(self, text):
        text = text[:1000]
        url, ig, iid, key, token = self.find_sid()
        response = self.session.post(
            f"{url}ttranslatev3?IG={ig}&IID={iid}",
            data={
                "fromLang": self.lang_in,
                "to": self.lang_out,
                "text": text,
                "token": token,
                "key": key,
            },
            headers=self.headers,
        )
        response.raise_for_status()
        return response.json()[0]["translations"][0]["text"]

class OpenAITranslator(BaseTranslator):
    name = "openai"
    envs = {
        "OPENAI_BASE_URL": "https://api.openai.com/v1",
        "OPENAI_API_KEY": None,
        "OPENAI_MODEL": "gpt-4o-mini",
    }
    CustomPrompt = True

    def __init__(
        self,
        lang_in,
        lang_out,
        model,
        base_url=None,
        api_key=None,
        envs=None,
        prompt=None,
        ignore_cache=False,
    ):
        self.set_envs(envs)
        if not model:
            model = self.envs["OPENAI_MODEL"]
        super().__init__(lang_in, lang_out, model, ignore_cache)
        self.options = {"temperature": 0}  # 随机采样可能会打断公式标记
        if self.model in {"gpt-6-luna", "gpt-6.1-terra"}:
            # These models only accept temperature when reasoning is disabled.
            self.options["reasoning_effort"] = "none"
        self.client = openai.OpenAI(
            base_url=base_url or self.envs["OPENAI_BASE_URL"],
            api_key=api_key or self.envs["OPENAI_API_KEY"],
        )
        self.prompttext = prompt
        self.add_cache_impact_parameters("temperature", self.options["temperature"])
        self.add_cache_impact_parameters("prompt", self.prompt("", self.prompttext))
        think_filter_regex = r"^<think>.+?\n*(</think>|\n)*(</think>)\n*"
        self.add_cache_impact_parameters("think_filter_regex", think_filter_regex)
        self.think_filter_regex = re.compile(think_filter_regex, flags=re.DOTALL)

    @retry(
        retry=retry_if_exception_type(openai.RateLimitError),
        stop=stop_after_attempt(100),
        wait=wait_exponential(multiplier=1, min=1, max=15),
        before_sleep=lambda retry_state: logger.warning(
            f"RateLimitError, retrying in {retry_state.next_action.sleep} seconds... "
            f"(Attempt {retry_state.attempt_number}/100)"
        ),
    )
    def do_translate(self, text) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            **self.options,
            messages=self.prompt(text, self.prompttext),
        )
        if not response.choices:
            if hasattr(response, "error"):
                raise ValueError("Error response from Service", response.error)
        content = response.choices[0].message.content.strip()
        content = self.think_filter_regex.sub("", content).strip()
        return content

    def get_formular_placeholder(self, id: int):
        return "{{v" + str(id) + "}}"

    def get_rich_text_left_placeholder(self, id: int):
        return self.get_formular_placeholder(id)

    def get_rich_text_right_placeholder(self, id: int):
        return self.get_formular_placeholder(id + 1)


class AzureOpenAITranslator(BaseTranslator):
    name = "azure-openai"
    envs = {
        "AZURE_OPENAI_BASE_URL": None,
        "AZURE_OPENAI_API_KEY": None,
        "AZURE_OPENAI_MODEL": "gpt-4o-mini",
        "AZURE_OPENAI_API_VERSION": "2024-06-01",
    }
    CustomPrompt = True

    def __init__(
        self,
        lang_in,
        lang_out,
        model,
        base_url=None,
        api_key=None,
        envs=None,
        prompt=None,
        ignore_cache=False,
    ):
        self.set_envs(envs)
        if not model:
            model = self.envs["AZURE_OPENAI_MODEL"]
        if not base_url:
            base_url = self.envs["AZURE_OPENAI_BASE_URL"]
        if not api_key:
            api_key = self.envs["AZURE_OPENAI_API_KEY"]
        super().__init__(lang_in, lang_out, model, ignore_cache)
        self.base_url = base_url
        self.api_key = api_key
        self.prompt = prompt

    @retry(
        retry=retry_if_exception_type(openai.RateLimitError),
        stop=stop_after_attempt(100),
        wait=wait_exponential(multiplier=1, min=1, max=15),
        before_sleep=lambda retry_state: logger.warning(
            f"RateLimitError, retrying in {retry_state.next_action.sleep} seconds... "
            f"(Attempt {retry_state.attempt_number}/100)"
        ),
    )
    def do_translate(self, text) -> str:
        client = openai.AzureOpenAI(
            azure_endpoint=self.base_url,
            api_key=self.api_key,
            api_version=self.envs["AZURE_OPENAI_API_VERSION"],
        )
        response = client.chat.completions.create(
            model=self.model,
            messages=self.prompt(text, self.prompt),
        )
        return response.choices[0].message.content


class GeminiTranslator(OpenAITranslator):
    name = "gemini"
    envs = {
        "GEMINI_API_KEY": None,
        "GEMINI_MODEL": "gemini-1.5-flash",
    }
    CustomPrompt = True

    def __init__(
        self, lang_in, lang_out, model, envs=None, prompt=None, ignore_cache=False
    ):
        self.set_envs(envs)
        if not model:
            model = self.envs["GEMINI_MODEL"]
        super().__init__(
            lang_in,
            lang_out,
            model,
            "https://generativelanguage.googleapis.com/v1beta",
            self.envs["GEMINI_API_KEY"],
            None,
            prompt,
            ignore_cache,
        )
        self.add_cache_impact_parameters("prompt", self.prompt)


class OllamaTranslator(BaseTranslator):
    name = "ollama"
    envs = {
        "OLLAMA_HOST": "http://localhost:11434",
        "OLLAMA_MODEL": "translategemma:4b",
    }
    CustomPrompt = True

    @property
    def _skip_cache_once(self) -> bool:
        return getattr(self._translation_state, "skip_cache_once", False)

    @_skip_cache_once.setter
    def _skip_cache_once(self, value: bool) -> None:
        self._translation_state.skip_cache_once = value

    def __init__(
        self,
        lang_in: str,
        lang_out: str,
        model: str | None = None,
        ignore_cache: bool = False,
        prompt: Template | None = None,
        envs: dict | None = None,
        num_ctx: int | None = None,
        num_predict: int | None = None,
        keep_alive: str | int | None = None,
        temperature: float | None = None,
        **kwargs,
    ):
        merged_envs = {
            "OLLAMA_HOST": os.environ.get("OLLAMA_BASE_URL") or os.environ.get("OLLAMA_HOST") or self.envs["OLLAMA_HOST"],
            "OLLAMA_MODEL": os.environ.get("OLLAMA_MODEL") or self.envs["OLLAMA_MODEL"],
        }
        if envs:
            merged_envs.update(envs)
        self.set_envs(merged_envs)
        model = model or self.envs["OLLAMA_MODEL"]
        super().__init__(lang_in, lang_out, model, ignore_cache)

        self.host = self.envs.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
        self.prompttext = prompt
        self.max_num_predict = num_predict or int(os.environ.get("OLLAMA_NUM_PREDICT", "4096"))
        self.options = {
            "temperature": (
                temperature
                if temperature is not None
                else float(os.environ.get("OLLAMA_TRANSLATION_TEMPERATURE", "0"))
            ),
            "top_p": 0.9,
            "top_k": 40,
            "repeat_penalty": 1.05,
            "num_ctx": num_ctx or int(os.environ.get("OLLAMA_NUM_CTX", "12288")),
        }
        self.keep_alive = keep_alive or os.environ.get("OLLAMA_TRANSLATION_KEEP_ALIVE", "10m")
        self.parallel_requests = max(
            1,
            min(int(os.environ.get("OLLAMA_TRANSLATION_THREADS", "1")), 4),
        )
        self.timeout = int(os.environ.get("OLLAMA_TIMEOUT_SECONDS", "600"))
        self.translation_timeout = int(os.environ.get("OLLAMA_TRANSLATION_TIMEOUT_SECONDS", str(min(self.timeout, 120))))
        self.native_thinking = os.environ.get("OLLAMA_NATIVE_THINKING", "false").lower() in {"1", "true", "yes", "on"}
        self._availability_cache: bool | None = None
        self._translation_state = threading.local()
        self._skip_cache_once = False
        self.add_cache_impact_parameters("options", self.options)
        self.add_cache_impact_parameters("prompt", prompt.template if prompt else None)

        think_filter_regex = r"^<think>.*?</think>\s*"
        self.think_filter_regex = re.compile(think_filter_regex, flags=re.DOTALL)

    def translate(self, text: str, ignore_cache: bool = False) -> str:
        if not (self.ignore_cache or ignore_cache):
            cache = self.cache.get(text)
            if cache is not None:
                return cache
        self._skip_cache_once = False
        translation = self.do_translate(text)
        if not self._skip_cache_once:
            self.cache.set(text, translation)
        return translation

    def translate_many(self, texts: list[str]) -> list[str]:
        """Translate PDF layout blocks independently while preserving order."""
        results: list[str | None] = [None] * len(texts)
        pending: list[tuple[int, str]] = []

        for index, text in enumerate(texts):
            if not text or not text.strip() or not self._should_translate(text):
                results[index] = text
                continue
            if not self.ignore_cache:
                cached = self.cache.get(text)
                if cached is not None:
                    results[index] = cached
                    continue
            pending.append((index, text))

        def translate_item(item: tuple[int, str]):
            index, text = item
            return index, text, self.translate(text, ignore_cache=True)

        if len(pending) > 1 and self.parallel_requests > 1:
            with ThreadPoolExecutor(
                max_workers=min(self.parallel_requests, len(pending)),
                thread_name_prefix="ollama-pdf-block",
            ) as executor:
                translated_items = list(executor.map(translate_item, pending))
        else:
            translated_items = [translate_item(item) for item in pending]

        for index, source, translated in translated_items:
            results[index] = translated
            self.cache.set(source, translated)

        return [text if result is None else result for text, result in zip(texts, results)]

    def check_availability(self) -> bool:
        if self._availability_cache is not None:
            return self._availability_cache
        try:
            response = requests.get(f"{self.host}/api/tags", timeout=10)
            response.raise_for_status()
            data = response.json()
            models = data.get("models", [])
            names = {item.get("name") or item.get("model") for item in models}
            short_names = {name.split(":", 1)[0] for name in names if name}
            self._availability_cache = self.model in names or self.model.split(":", 1)[0] in short_names
            return self._availability_cache
        except Exception as exc:
            logger.error("Ollama availability check failed: %s", exc)
            self._availability_cache = False
            return False

    def prompt(self, text: str, prompt_template: Template | None = None) -> list[dict[str, str]]:
        if prompt_template:
            try:
                return [
                    {
                        "role": "user",
                        "content": prompt_template.safe_substitute(
                            lang_in=self.lang_in,
                            lang_out=self.lang_out,
                            text=text,
                        ),
                    }
                ]
            except Exception:
                logger.warning("Failed to use custom Ollama prompt template, using default")

        if self.model.lower().startswith("translategemma"):
            source_name = self._language_name(self.lang_in)
            target_name = self._language_name(self.lang_out)
            content = (
                f"You are a professional {source_name} ({self.lang_in}) to {target_name} ({self.lang_out}) translator. "
                f"Your goal is to accurately convey the meaning and nuances of the original {source_name} text "
                f"while adhering to {target_name} grammar, vocabulary, and cultural sensitivities.\n"
                "Preserve placeholders such as {v1} exactly, including their order. "
                f"Produce only the {target_name} translation, without any additional explanations or commentary. "
                f"Please translate the following {source_name} text into {target_name}:\n\n\n{text}"
            )
            return [{"role": "user", "content": content}]

        content = (
            f"Translate the text from {self.lang_in} to {self.lang_out}.\n"
            "Return only the translated text. Do not add explanations, labels, markdown, or notes.\n"
            "Preserve placeholders exactly, including tokens like {v1}, {v2}, and mathematical notation.\n\n"
            f"Text:\n{text}"
        )
        return [
            {"role": "system", "content": "You are a precise document translation engine."},
            {"role": "user", "content": content},
        ]

    @staticmethod
    def _language_name(code: str) -> str:
        return {
            "en": "English",
            "vi": "Vietnamese",
            "ja": "Japanese",
            "ko": "Korean",
            "zh": "Chinese",
            "fr": "French",
            "de": "German",
        }.get(code.lower(), code)

    def _extract_chat_content(self, data) -> str:
        if not data:
            return ""
        if isinstance(data, dict):
            message = data.get("message") or {}
            if isinstance(message, dict):
                return str(message.get("content") or "")
            return str(data.get("response") or data.get("content") or "")
        message = getattr(data, "message", None)
        if isinstance(message, dict):
            return str(message.get("content") or "")
        if message is not None:
            return str(getattr(message, "content", "") or "")
        return str(getattr(data, "response", "") or getattr(data, "content", "") or "")

    def _clean_response(self, content: str) -> str:
        content = (content or "").strip()
        content = self.think_filter_regex.sub("", content).strip()
        prefixes = ["Translation:", "Translated text:", "Result:", "Output:"]
        for prefix in prefixes:
            if content.lower().startswith(prefix.lower()):
                content = content[len(prefix):].strip()
        return content

    def _should_translate(self, text: str) -> bool:
        stripped = (text or "").strip()
        if len(stripped) <= 2:
            return False
        human_text = re.sub(r"\{\s*v[\d\s]+\}", "", stripped, flags=re.IGNORECASE)
        return any(ch.isalpha() for ch in human_text)

    def _options_for_text(self, text: str) -> dict:
        options = dict(self.options)
        options["num_predict"] = min(self.max_num_predict, max(128, len(text) * 2))
        options["num_ctx"] = min(options["num_ctx"], max(2048, len(text) * 4 + 512))
        return options

    def do_translate(self, text: str) -> str:
        if not text or not text.strip():
            return text
        if not self._should_translate(text):
            self._skip_cache_once = True
            return text
        if not self.check_availability():
            raise RuntimeError(
                f"Ollama model '{self.model}' is not available. Pull it first with: ollama pull {self.model}"
            )

        messages = self.prompt(text, self.prompttext)
        options = self._options_for_text(text)
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": options,
            "keep_alive": self.keep_alive,
        }
        if self.native_thinking:
            payload["think"] = True
        elif not self.model.lower().startswith("translategemma"):
            payload["think"] = False

        try:
            started = time.perf_counter()
            response = requests.post(f"{self.host}/api/chat", json=payload, timeout=self.translation_timeout)
            response.raise_for_status()
            content = self._clean_response(self._extract_chat_content(response.json()))

            if not content:
                fallback_prompt = "\n\n".join(message["content"] for message in messages)
                generate_payload = {
                    "model": self.model,
                    "prompt": fallback_prompt,
                    "stream": False,
                    "options": options,
                    "keep_alive": self.keep_alive,
                }
                if self.native_thinking:
                    generate_payload["think"] = True
                else:
                    generate_payload["think"] = False
                fallback = requests.post(f"{self.host}/api/generate", json=generate_payload, timeout=self.translation_timeout)
                fallback.raise_for_status()
                content = self._clean_response(str(fallback.json().get("response") or ""))

            if not content:
                logger.error("Ollama returned empty translation. model=%s text_chars=%s", self.model, len(text))
                self._skip_cache_once = True
                return text
            logger.info(
                "Ollama translated block model=%s text_chars=%s elapsed_ms=%s prompt_tokens=%s output_tokens=%s",
                self.model,
                len(text),
                int((time.perf_counter() - started) * 1000),
                response.json().get("prompt_eval_count"),
                response.json().get("eval_count"),
            )
            return content
        except requests.Timeout:
            logger.error(
                "Ollama translation timeout after %ss. model=%s text_chars=%s",
                self.translation_timeout,
                self.model,
                len(text),
            )
            self._skip_cache_once = True
            return text
        except Exception as exc:
            logger.error("Ollama translation error: %s", exc)
            self._skip_cache_once = True
            return text

    def get_formular_placeholder(self, id: int):
        return self.get_rich_text_left_placeholder(id) + self.get_rich_text_right_placeholder(id)
