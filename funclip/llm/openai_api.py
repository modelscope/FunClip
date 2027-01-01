import os
import logging
from openai import OpenAI

from .errors import UserFacingError

MOONSHOT_API_BASE = "https://api.moonshot.cn/v1"
ATLASCLOUD_API_BASE = "https://api.atlascloud.ai/v1"
ATLASCLOUD_MODEL_PREFIX = "atlascloud/"

# MiniMax exposes an OpenAI-compatible chat completions endpoint. The global
# endpoint is used by default; set MINIMAX_API_BASE to the mainland China host
# (https://api.minimaxi.com/v1) to route requests through the cn_zh region.
MINIMAX_API_BASE = "https://api.minimax.io/v1"
MINIMAX_API_BASE_CN = "https://api.minimaxi.com/v1"
MINIMAX_MODEL_PREFIX = "minimax/"

# OrcaRouter is an OpenAI-compatible smart-routing gateway: one chat
# completions endpoint that routes each request to the best model for the
# task. Model IDs carry an `orcarouter/` prefix (e.g. `orcarouter/auto`) and
# must be sent to the gateway verbatim — a bare `auto` is not routable.
ORCAROUTER_API_BASE = "https://api.orcarouter.ai/v1"
ORCAROUTER_MODEL_PREFIX = "orcarouter/"

# Cheaper Inference is an OpenAI-compatible LLM gateway. Its model IDs are
# bare (e.g. `gpt-5.4-mini`), so the `cheaperinference/` prefix is stripped.
CHEAPER_INFERENCE_API_BASE = "https://api.cheaperinference.com/v1"
CHEAPER_INFERENCE_MODEL_PREFIX = "cheaperinference/"

# OpenRouter is an OpenAI-compatible model router. Model IDs carry a
# provider/model slug (e.g. `openai/gpt-4o-mini`), so the `openrouter/`
# prefix is stripped before calling the gateway.
OPENROUTER_API_BASE = "https://openrouter.ai/api/v1"
OPENROUTER_MODEL_PREFIX = "openrouter/"
OPENROUTER_DEFAULT_HEADERS = {
    "HTTP-Referer": "https://github.com/modelscope/FunClip",
    "X-OpenRouter-Title": "FunClip",
}


# These gateways accept bare IDs and provider/model IDs. Remove only the
# first path component and resolve credentials for that destination alone.
API_ROUTE_API_BASE = "https://global.api-route.com/v1"
OPPER_API_BASE = "https://api.opper.ai/v3/compat"
RUNCRATE_API_BASE = "https://api.runcrate.ai/v1"
NODECODE_API_BASE = "https://api.nodecode.ai/v1"
ATLARA_API_BASE = "https://api.atlara.ai/v1"
MARTLLM_API_BASE = "https://api.martllm.com/v1"
QUICKSILVERPRO_API_BASE = "https://api.quicksilverpro.io/v1"
TRUSTEDROUTER_API_BASE = "https://api.trustedrouter.com/v1"
AINESTRA_API_BASE = "https://api.ainestracloud.com/v1"
GMI_API_BASE = "https://api.gmi-serving.com/v1"
HARYAI_API_BASE = "https://api.haryai.com/v1"
INFER_API_BASE = "https://infer.flow7.org/v1"
VOIGHT_API_BASE = "https://gateway.voight.xyz/v1"
ATMOROUTER_API_BASE = "https://atmorouter.dev/v1"
GUTSVERSE_API_BASE = "https://api.gutsverse.com/v1"
LLMHUB_API_BASE = "https://api.llmhub.com.cn/v1"
AIAPI_NETWORK_API_BASE = "https://api.aiapi.network/v1"
BF16_API_BASE = "https://api.bf16.ai/v1"
ARKA_API_BASE = "https://api.builditomi.com/v1"
INFRON_API_BASE = "https://llm.onerouter.pro/v1"
_GATEWAYS = {
    "api-route": ("API_ROUTE", API_ROUTE_API_BASE),
    "opper": ("OPPER", OPPER_API_BASE),
    "runcrate": ("RUNCRATE", RUNCRATE_API_BASE),
    "nodecode": ("NODECODE", NODECODE_API_BASE),
    "atlara": ("ATLARA", ATLARA_API_BASE),
    "martllm": ("MARTLLM", MARTLLM_API_BASE),
    "quicksilverpro": ("QUICKSILVERPRO", QUICKSILVERPRO_API_BASE),
    "trustedrouter": ("TRUSTEDROUTER", TRUSTEDROUTER_API_BASE),
    "ainestra": ("AINESTRA", AINESTRA_API_BASE),
    "gmi": ("GMI", GMI_API_BASE),
    "haryai": ("HARYAI", HARYAI_API_BASE),
    "infer": ("INFER", INFER_API_BASE),
    "voight": ("VOIGHT", VOIGHT_API_BASE),
    "atmorouter": ("ATMOROUTER", ATMOROUTER_API_BASE),
    "gutsverse": ("GUTSVERSE", GUTSVERSE_API_BASE),
    "llmhub": ("LLMHUB", LLMHUB_API_BASE),
    "aiapi-network": ("AIAPI_NETWORK", AIAPI_NETWORK_API_BASE),
    "bf16": ("BF16", BF16_API_BASE),
    "arka": ("ARKA", ARKA_API_BASE),
    "infron": ("INFRON", INFRON_API_BASE),
}


def _resolve_model_config(model):
    base_url = None
    api_key_env = None
    default_headers = None

    prefix, sep, model_id = model.partition("/")
    if sep and prefix in _GATEWAYS:
        model_id = model_id.strip()
        if not model_id:
            raise UserFacingError(f"Model name is empty after stripping {prefix}/ prefix")
        env, default_url = _GATEWAYS[prefix]
        base_url = os.environ.get(f"{env}_API_BASE", "").strip() or default_url
        return model_id, base_url, f"{env}_API_KEY", None

    if model.startswith(ATLASCLOUD_MODEL_PREFIX):
        model = model[len(ATLASCLOUD_MODEL_PREFIX):]
        if not model:
            raise UserFacingError(
                "Model name is empty after stripping atlascloud/ prefix"
            )
        base_url = os.environ.get("ATLASCLOUD_API_BASE", ATLASCLOUD_API_BASE).strip()
        if not base_url:
            base_url = ATLASCLOUD_API_BASE
        api_key_env = "ATLASCLOUD_API_KEY"
    elif model.startswith(MINIMAX_MODEL_PREFIX):
        model = model[len(MINIMAX_MODEL_PREFIX):]
        if not model:
            raise UserFacingError(
                "Model name is empty after stripping minimax/ prefix"
            )
        base_url = os.environ.get("MINIMAX_API_BASE", MINIMAX_API_BASE).strip()
        if not base_url:
            base_url = MINIMAX_API_BASE
        api_key_env = "MINIMAX_API_KEY"
    elif model.startswith(ORCAROUTER_MODEL_PREFIX):
        if len(model) <= len(ORCAROUTER_MODEL_PREFIX):
            raise UserFacingError(
                "Model name is empty after stripping orcarouter/ prefix"
            )
        base_url = os.environ.get("ORCAROUTER_API_BASE", ORCAROUTER_API_BASE).strip()
        if not base_url:
            base_url = ORCAROUTER_API_BASE
        api_key_env = "ORCAROUTER_API_KEY"
    elif model.startswith(CHEAPER_INFERENCE_MODEL_PREFIX):
        model = model[len(CHEAPER_INFERENCE_MODEL_PREFIX):]
        if not model:
            raise UserFacingError(
                "Model name is empty after stripping cheaperinference/ prefix"
            )
        base_url = os.environ.get("CHEAPER_INFERENCE_API_BASE", CHEAPER_INFERENCE_API_BASE).strip()
        if not base_url:
            base_url = CHEAPER_INFERENCE_API_BASE
        api_key_env = "CHEAPER_INFERENCE_API_KEY"
    elif model.startswith(OPENROUTER_MODEL_PREFIX):
        model = model[len(OPENROUTER_MODEL_PREFIX):].strip()
        if not model:
            raise UserFacingError(
                "Model name is empty after stripping openrouter/ prefix"
            )
        base_url = os.environ.get("OPENROUTER_API_BASE", OPENROUTER_API_BASE).strip()
        if not base_url:
            base_url = OPENROUTER_API_BASE
        api_key_env = "OPENROUTER_API_KEY"
        default_headers = dict(OPENROUTER_DEFAULT_HEADERS)
    elif model.startswith("deepseek"):
        base_url = "https://api.deepseek.com"
        api_key_env = "DEEPSEEK_API_KEY"
    elif model.startswith("moonshot"):
        base_url = MOONSHOT_API_BASE

    return model, base_url, api_key_env, default_headers


if __name__ == '__main__':
    from llm.demo_prompt import demo_prompt
    client = OpenAI(
        # This is the default and can be omitted
        api_key=os.environ.get("OPENAI_API_KEY"),
    )

    chat_completion = client.chat.completions.create(
        messages=[
            {
                "role": "user",
                "content": demo_prompt,
            }
        ],
        model="gpt-5.6-terra",
    )
    print(chat_completion.choices[0].message.content)
    
    
def openai_call(apikey, 
                model="gpt-5.6-terra",
                user_content="如何做西红柿炖牛腩？", 
                system_content=None):
    model, base_url, api_key_env, default_headers = _resolve_model_config(model)
    # The SDK can otherwise inherit OPENAI_API_KEY for a different provider.
    if base_url == MOONSHOT_API_BASE and not (apikey or "").strip():
        raise UserFacingError("Enter a Moonshot API key for this model.")
    # For a blank key the SDK says to set OPENAI_API_KEY, yet it only reads that for None.
    if base_url is None and apikey is not None and not apikey.strip():
        raise UserFacingError("Enter an OpenAI API key for this model.")
    if api_key_env:
        apikey = (apikey or "").strip() or os.environ.get(api_key_env, "").strip()
        if not apikey:
            raise UserFacingError(
                f"Missing API key: pass apikey or set {api_key_env}"
            )

    client_kwargs = {
        # This is the default and can be omitted
        "api_key": apikey,
        "base_url": base_url,
    }
    if default_headers:
        client_kwargs["default_headers"] = default_headers
    client = OpenAI(**client_kwargs)
    if base_url is not None:
        # The SDK reads OPENAI_ORG_ID, OPENAI_PROJECT_ID and OPENAI_CUSTOM_HEADERS
        # itself, and passing None does not stop it. An Authorization line in the
        # custom headers would replace this provider's key.
        client.organization = None
        client.project = None
        client._custom_headers = default_headers or {}
    if system_content is not None and len(system_content.strip()):
        messages = [
            {'role': 'system', 'content': system_content},
            {'role': 'user', 'content': user_content}
      ]
    else:
        messages = [
            {'role': 'user', 'content': user_content}
      ]
    
    chat_completion = client.chat.completions.create(
        messages=messages,
        model=model,
    )
    logging.info("Openai model inference done.")
    return chat_completion.choices[0].message.content
