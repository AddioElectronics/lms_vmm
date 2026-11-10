import os
import sys
import argparse
import re
import json
from time import sleep
from typing import Callable, TypedDict
import yaml
from pathlib import Path
from . import prompts

parser = argparse.ArgumentParser(
    description="Create virtual model to act as a preset",
    add_help=True
)

# TODO: Add arguments

if sys.platform == 'win32':
    models_dir = Path("~/.lmstudio/models").expanduser().resolve()
    model_index_cache_file = Path("~/.lmstudio/.internal/model-index-cache.json").expanduser().resolve()
else:
    print(f"Error: Only windows is currently supported. To add your OS, add 'models_dir' and 'model_index_cache_file' paths.")
    exit(1)

class VMInputData(TypedDict):
    vm_name: str
    vm_publisher: str
    vm_path: Path
    context_length: int

class Quantization(TypedDict):
    bits: int
    name: str

class ModelData(TypedDict):
    arch: str
    ctx_len: int
    domain: str
    repo: str
    user: str
    params: str
    model_id: str
    auto_ids: list[str]
    domain: str
    layers: int
    experts: int
    default_experts: int
    tool_use: bool
    vision: bool
    reasoning: bool
    supports_mtp: bool
    quant: Quantization

class ModelInputData(TypedDict):
    publisher: str
    model_name: str
    model_file: Path
    data: ModelData

def load_index_file():
    with open(
        str(model_index_cache_file),
        mode='r',
        encoding="utf8"
    ) as f:
        return json.load(f)

def assemble_model_file(vm: VMInputData, models: list[ModelInputData]) -> dict:
    model_id = f"{vm["vm_publisher"]}/{vm["vm_name"]}"

    min_context = min([model["data"]["ctx_len"] for model in models])
    context_length = vm["context_length"] or min_context
    if context_length > min_context:
        context_length = min_context
        print(f"Adjusted context length to smallest model: {context_length}")

    archs = set()
    params = set()
    base_models = []

    for model in models:
        data = model["data"]
        archs.add(data["arch"])
        params.add(data["params"])
        id = data["model_id"] or max(data["auto_ids"], key=len)
        base_models.append(
            {
                "key": id,
                "sources": [
                    {
                        "type": "huggingface",
                        "user": data["user"],
                        "repo": data["repo"]
                    }
                ]
            }
        )

    yaml_data = {
        "model": model_id,
        "base": base_models,
        "metadataOverrides": {
            "domain": "llm",
            "architectures": list(archs),
            "compatibilityTypes": ["gguf"],
            "paramsStrings": list(params),
            "contextLengths": [context_length]
        },
        "config": {
            "load": {
                "fields": [
                    {"key": "llm.load.contextLength", "value": context_length},
                ]
            }
        }
        
        # TODO: Add tooluse, reasoning, vision, etc.. https://lmstudio.ai/docs/app/modelyaml (Input argument/wizard to ensure all models match, or use least capable)
    }

    return yaml_data

def extract_index_metadata(input_data: ModelInputData, model_index: dict[str, object]) -> ModelData:
    model: dict[str, dict | object] = next(iter([model for model in model_index if Path(model["containingDirAbsolutePath"]) == input_data["model_file"].parent]))

    if not model:
        raise RuntimeError(f"Failed to find model index")

    metadata: dict[str, object] = model.get("metadata").get("gguf")

    if not metadata:
        raise RuntimeError("Failed to get model metadata, possibly not a GGUF file.")

    domain = model.get("domain")
    if domain in ("drafter"):
        raise RuntimeError(f"Discarding drafter model: {input_data.get("model_name")}")

    return {
        "domain": model.get("domain"),
        "model_id": model.get("defaultIdentifier"),
        "arch": metadata.get("arch"),
        "ctx_len": metadata.get("contextLength"),
        "layers": metadata.get("numLayers"),
        "default_experts": metadata.get("defaultNumExperts"),
        "experts": metadata.get("numExperts"),
        "params": metadata.get("parameters"),
        "tool_use": bool(model.get("trainedForToolUse")),
        "vision": bool((model.get("visionAdapter") or {}).get("sizeBytes")),
        "supports_mtp": bool(metadata.get("supportsMtp")),
        "repo": model.get("model"),
        "user": model.get("user"),
        "quant": model.get("quant"),
        "reasoning": bool((model.get("virtual") or {}).get("metadataOverridesReasoning")),
        "auto_ids": model.get("autoIdentifiers")
    }

def save_to_yaml(data, output_path: Path):
    # Dumps clean structural formatting matching your exact requirements

    output_path.mkdir(parents=True, exist_ok=True)

    with open(str(output_path / "model.yaml"), 'w', encoding='utf-8') as f:
        yaml.dump(data, f, sort_keys=False, default_flow_style=False)


    print(f"Success! Saved model.yaml to: {output_path}")

def model_wizard_tree() -> list[ModelInputData]:

    def add_model() -> ModelInputData:
        # Select publisher
        publishers = list([path.name for path in models_dir.iterdir() if path.is_dir()])
        publisher_name = prompts.prompt_enum("Publishers", publishers)
        sleep(0.1)

        # Select model
        publisher_dir = models_dir / publisher_name
        model_dirs = list([
            path.name for path in publisher_dir.iterdir()
            if path.is_dir() and path.name.lower().endswith("gguf")])

        if len(model_dirs) > 1:
            model_dir_name = prompts.prompt_enum("Models", model_dirs)
        else:
            model_dir_name = model_dirs[0]
            print(f"Using only model directory available: {model_dir_name}")

        sleep(0.1)

        # model_name_no_gguf = model_dir_name[:len(model_dir_name) - len("-gguf")]

        model_dir = publisher_dir / model_dir_name
        # models = list([path.name for path in model_dir.iterdir() if path.is_file() and path.suffix.lower() == ".gguf" and path.stem.lower().startswith(model_name_no_gguf.lower())])
        models = list([path.name for path in model_dir.iterdir() if path.is_file() and path.suffix.lower() == ".gguf" and not path.stem.lower().startswith("mmproj")])
        variant_count = len(models)

        if variant_count == 0:
            print(f"No models found in {model_dir}")
            raise KeyboardInterrupt()
            raise RuntimeError(f"No models found in {model_dir}")
        elif variant_count > 1:
            model_name = prompts.prompt_enum("Model Quantization", models)
        else:
            model_name = models[0]
            print(f"Only 1 model quant available: {model_name}\n")

            add_model = prompts.prompt_bool(f"Add model {model_name}?: ", default="true")
            if not add_model:
                raise KeyboardInterrupt()

        sleep(0.1)

        model_path = model_dir / model_name
        quantization = model_path.stem.split('-')[-1]

        return {
            "model_file": model_path,
            "publisher": publisher_name,
            "model_name": model_path.stem,
            "quantization": quantization,
        }

    models = []

    while True:
        try:
            model = add_model()

            if model["model_name"] in [m["model_name"] for m in models]:
                print(f"\nError: Model already added")
            else:
                models.append(model)
                print(f"\nAdded model: {model['model_name']}")

            sleep(0.1)

            if not prompts.prompt_bool("\nAdd another model?: ", "false"):
                break


            print("\nCurrent Models:")
            for m in models:
                print(f" - {m["model_name"]}")
            print()

        except KeyboardInterrupt:
            choices = ["add model"]

            if models:
                choices.append("continue")

            choices.append("cancel")

            choice = prompts.prompt_enum("choice", choices, default="cancel", print_options=True)
            if choice == "cancel":
                print("Create Virtual Model cancelled by user")
                raise
            if choice == "continue":
                break
        except Exception as e:
            print(f"Failed to add model: {e}")


    return models

def model_wizard_list() -> list[ModelInputData]:
    # Recursively find all .gguf files, filtering out mmproj files
    models = [
        path for path in models_dir.rglob("*.gguf")
        if not path.stem.lower().startswith("mmproj")
    ]

    publisher_models = [
        "/".join(path.parts[-3:]) for path in models
    ]

    def draw_preview(item: str) -> str:
        return os.path.split(item)[1]

    selected_models = set(prompts.prompt_selection("models", "Select models: ", publisher_models, wildcard=True, preview_wildcard=True, draw_preview=draw_preview, resolve_wildcard=True))
    exclude_models = set(prompts.prompt_selection("models", "Exclude models: ", selected_models, wildcard=True, preview_wildcard=True, draw_preview=draw_preview, resolve_wildcard=True))
    final_models = selected_models - exclude_models
    models_data: list[ModelInputData] = []

    for model in final_models:
        rel_path = Path(model)
        publisher = rel_path.parts[0]
        model_path = models_dir / model
        quantization = model_path.stem.split('-')[-1]

        models_data.append({
            "model_file": model_path,
            "publisher": publisher,
            "quantization": quantization,
            "model_name": model_path.stem,
        })

    return models_data


def vm_wizard() -> VMInputData:
    vm_name = input("\nEnter a virtual model name: ")
    vm_publisher = input("Enter a publisher name: ")
    vm_path = models_dir / vm_publisher / vm_name
    vm_context = prompts.prompt_int("context length", min_val=4096, default=0) or 0

    return {
        "vm_name": vm_name,
        "vm_publisher": vm_publisher,
        "vm_path": vm_path,
        "context_length": vm_context,
    }

def main():
    # args = parser.parse_args()

    print(f"Loading model index file...")
    model_index_file = load_index_file()
    model_index = model_index_file["models"]

    wizard = prompts.prompt_enum("model wizard type", ["tree", "list"], "tree")

    if wizard == "tree":
        models_input = model_wizard_tree()
    else:
        models_input = model_wizard_list()

    vm_data = vm_wizard()

    print("\nCreating virtual model file with models:")
    for model in models_input:
        print(f"- {model['model_name']}")

    print("\nExtracting metadata...")
    final_models: list[ModelInputData] = []
    domain: str = None
    for model in models_input:
        try:
            data = extract_index_metadata(model, model_index)
            model["data"] = data

            if not domain:
                domain = data["domain"]
            elif data["domain"] != domain:
                raise RuntimeError(f"Model {model["model_name"]} domain mismatch {domain} -> {data["domain"]}")

            final_models.append(model)
        except Exception as e:
            print(f"Error with model {model['model_name']}: {e}")

    yaml_data = assemble_model_file(vm_data, final_models)
    save_to_yaml(yaml_data, vm_data["vm_path"])

main()
