import yaml
from pathlib import Path
from .config import config
from .utils import logger

_PROMPTS_DIR = Path(__file__).parent
_prompts: dict = {}


def load_prompts() -> dict:
    global _prompts
    if _prompts:
        return _prompts

    prompt_path = _PROMPTS_DIR / config.prompts_file
    if not prompt_path.exists():
        logger.warning(f"Prompts file not found: {prompt_path}, using defaults")
        return {}

    try:
        with open(prompt_path, "r") as f:
            raw = yaml.safe_load(f)

        cleaned = {}
        for key, value in raw.items():
            if isinstance(value, str):
                cleaned[key] = value.strip() + "\n"
            else:
                cleaned[key] = value

        _prompts = cleaned
        logger.info(f"Loaded {len(cleaned)} prompts from {prompt_path}")
        return cleaned
    except Exception as e:
        logger.error(f"Failed to load prompts: {e}")
        return {}


def get_prompt(name: str) -> str:
    prompts = load_prompts()
    prompt = prompts.get(name, "")
    if not prompt:
        logger.warning(f"Prompt '{name}' not found in prompts.yaml")
    return prompt
