# © 2026 The MITRE Corporation. All Rights Reserved.

"""Provider-specific connections and request settings for single-shot evaluation."""

from enum import Enum
import os

from openai import AzureOpenAI, OpenAI

from cpsa_assistant.cli.evaluation.azure.single_shot import required_setting


class Provider(str, Enum):
    openai = "openai"
    claude = "claude"
    azure = "azure"
    compatible = "compatible"


def connect(provider: Provider):
    if provider == Provider.azure:
        return AzureOpenAI(
            azure_endpoint=required_setting("AZURE_OPENAI_ENDPOINT"),
            api_key=required_setting("AZURE_OPENAI_KEY"),
            api_version=required_setting("AZURE_OPENAI_API_VERSION"),
        )
    if provider == Provider.openai:
        return OpenAI(
            api_key=required_setting("OPENAI_API_KEY"),
            base_url="https://api.openai.com/v1",
        )
    if provider == Provider.claude:
        workspace = os.getenv("ANTHROPIC_WORKSPACE_ID", "").strip()
        return OpenAI(
            api_key=required_setting("ANTHROPIC_API_KEY"),
            base_url="https://api.anthropic.com/v1/",
            default_headers={"anthropic-workspace-id": workspace} if workspace else {},
        )
    return OpenAI(
        api_key=os.getenv("LOCAL_OPENAI_KEY", "EMPTY").strip() or "EMPTY",
        base_url=required_setting("LOCAL_OPENAI_ENDPOINT"),
    )


def request_options(provider: Provider, max_output_tokens: int) -> dict:
    # Hosted services must not receive vLLM's min_tokens or forced temperature.
    token_parameter = (
        "max_completion_tokens"
        if provider in (Provider.openai, Provider.azure) else "max_tokens"
    )
    return {token_parameter: max_output_tokens}
