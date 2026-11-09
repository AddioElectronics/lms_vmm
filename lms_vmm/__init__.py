import os
import argparse
import re
from typing import TypedDict
import yaml
from pathlib import Path
import gguf
from gguf import GGUFReader
from . import prompts
from prompt_toolkit import prompt



parser = argparse.ArgumentParser(
    description="Create virtual model to act as a preset",
    add_help=True
)

parser.add_argument(
    "--name",
    required=True,
    help="Name of the virtual model"
)

# parser.add_argument(
#     "--virt-pub",
#     required=True,
#     help="Name of the virtual publisher. For adding the virtual model to a specific directory."
# )

# parser.add_argument(
#     "--publisher",
#     required=True,
#     help="Name of the publisher."
# )

parser.add_argument(
    "--model",
    required=True,
    help="The publisher/LLM identifier. e.g., google/gemma-4-e2b"
)

parser.add_argument(
    "--context-length",
    type=int,
    required=False,
    help="The default context length of the model"
)

parser.add_argument(
    "--directory",
    type=int,
    required=False,
    help="The default context length of the model"
)

models_dir = Path("~/.lmstudio/models").expanduser().resolve()

class InputData(TypedDict):
    publisher: str
    model_name: str
    model_file: Path
    vm_name: str
    vm_publisher: str
    vm_path: Path
    context_length: int
    quantization: str
    variant_count: int
    # k_quant: str
    # v_quant: str

class ModelData(TypedDict):
    arch: str
    ctx_len: int
    repo: str
    params: str
    domain: str
    model_id: str

def assemble_model_file(input: InputData, model: ModelData) -> dict:
    model_id = f"{input["vm_publisher"]}/{input["vm_name"]}"

    context_length = input["context_length"] or model["ctx_len"]
    if context_length > model["ctx_len"]:
        context_length = model["ctx_len"]

    yaml_data = {
        "model": model_id,
        "base": [
            {
                "key": f"{input["publisher"]}/{input["model_name"]}@{input["quantization"]}", # Customizable default fallback template
                "sources": [
                    {
                        "type": "huggingface",
                        "user": "local-user",
                        "repo": model["repo"]
                    }
                ]
            }
        ],
        "metadataOverrides": {
            "domain": "llm",
            "architectures": [model["arch"]],
            "compatibilityTypes": ["gguf"],
            "paramsStrings": [model["params"]],
            "contextLengths": [context_length]
        },
        "config": {
            "load": {
                "fields": [
                    {"key": "llm.load.contextLength", "value": context_length},
                    # {"key": "llm.load.flashAttention", "value": True},
                    # {"key": "llm.load.kvCacheDataType", "value": "q5_1"}
                ]
            }
        }
    }

    return yaml_data

def extract_gguf_metadata(path) -> ModelData:
    if not path.exists():
        raise ValueError(f"Error: File not found at {path}")

    print(f"Reading metadata from: {path.name}...")
    reader = GGUFReader(path)

    # 1. Grab Base Architecture
    # GGUF saves this under 'general.architecture'
    arch_field = reader.fields.get('general.architecture')
    architecture = str(arch_field.parts[-1].tobytes().decode('utf-8')) if arch_field else "unknown"

    # 2. Grab Context Length
    # The key scales dynamically based on architecture name (e.g. 'llama.context_length')
    ctx_key = f"{architecture}.context_length"
    ctx_field = reader.fields.get(ctx_key) or reader.fields.get("general.context_length")
    context_length = int(ctx_field.parts[-1][0]) if ctx_field else 4096

    # 3. Infer Parameter Size String
    # Look for 'general.parameter_count' (if available), otherwise fallback to parsing file name
    param_field = reader.fields.get('general.parameter_count')
    if param_field:
        total_params = param_field.parts[-1][0]
        # Convert total params to a clean 'B' format (e.g., 32540000000 -> "32B")
        params_string = f"{round(total_params / 1e9)}B"
    else:
        # Fallback: Infer parameter sizing by looking for numbers in the filename
        import re
        match = re.search(r'(\d+[bB])', path.name)
        params_string = match.group(1).upper() if match else "Unknown"

    # 4. Infer Repo details from parent paths (common pattern in LM Studio)
    # Inside LM Studio, paths are typically: models/publisher/repo_name/file.gguf
    parts = path.parts
    repo_name = parts[-2] if len(parts) > 2 else "Unknown-Local-Repo"
    user_name = parts[-3] if len(parts) > 3 else "local-user"

    # Check for the standardized GGUF model name key
    name_field = reader.fields.get('general.name')

    if name_field:
        # Convert raw GGUF byte array string into standard UTF-8 text
        model_name = name_field.parts[-1].tobytes().decode('utf-8')
    else:
        # Fallback: Clean up the file name if 'general.name' is missing
        # e.g., 'qwen3-coder-30b-64k.gguf' -> 'qwen3-coder-30b-64k'
        model_name = path.stem

    return {
        "arch": architecture,
        "ctx_len": context_length,
        "params": params_string,
        "domain": "llm",
        "repo": repo_name,
        "model_id": model_name,

    }

def save_to_yaml(data, output_path: Path):
    # Dumps clean structural formatting matching your exact requirements

    output_path.mkdir(parents=True, exist_ok=True)

    with open(str(output_path / "model.yaml"), 'w', encoding='utf-8') as f:
        yaml.dump(data, f, sort_keys=False, default_flow_style=False)


    print(f"Success! Saved model.yaml to: {output_path}")


def wizard() -> InputData:

    # Select publisher
    publishers = list([path.name for path in models_dir.iterdir() if path.is_dir()])
    publisher_name = prompts.prompt_enum("Publishers", publishers)

    # Select model
    publisher_dir = models_dir / publisher_name
    model_dirs = list([path.name for path in publisher_dir.iterdir() if path.is_dir() and path.stem.lower().endswith("gguf")])
    model_name = prompts.prompt_enum("Models", model_dirs)

    model_name_no_gguf = model_name[:len(model_name) - len("-gguf")]

    model_dir = publisher_dir / model_name
    models = list([path.name for path in model_dir.iterdir() if path.is_file() and path.suffix.lower() == ".gguf" and path.stem.lower().startswith(model_name_no_gguf.lower())])
    variant_count = len(models)

    if variant_count > 1:
        model_name = prompts.prompt_enum("Model Quantization", models)
    elif variant_count == 0:
        raise RuntimeError(f"No models found in {model_dir}")
    else:
        model_name = next(iter(models))


    model_path = model_dir / model_name
    quantization = model_path.stem.split('-')[-1]


    vm_name = prompt("Enter a virtual model name: ", default=model_name_no_gguf)
    # vm_name = input("Enter a virtual model name: ")
    vm_publisher = input("Enter a publisher name: ")
    vm_path = models_dir / vm_publisher / vm_name
    # def prompt_int(label: str, min_val: int=None, max_val: int=None, default: int=None) -> int | None:
    vm_context = prompts.prompt_int("context length", min_val=4096, default=0) or 0

    return {
        "vm_name": vm_name,
        "vm_publisher": vm_publisher,
        "vm_path": vm_path,
        "model_file": model_path,
        "context_length": vm_context,
        "publisher": publisher_name,
        "model_name": model_name_no_gguf,
        "variant_count": variant_count,
        "quantization": quantization,
        # "model_name":
    }

def main():
    # args = parser.parse_args()

    # dir = Path(args.directory if args.directory else ".").resolve()

    # if dir.name != "models" and dir.parts[-2] != ".lmstudio":
    #     raise NameError(f"Directory must be \"/.lmstudio/models/\"")

    # base_dir = Path(args.model)
    input_data = wizard()

    model_data = extract_gguf_metadata(input_data["model_file"])

    yaml_data = assemble_model_file(input_data, model_data)

    save_to_yaml(yaml_data, input_data["vm_path"])

    # vm_data = {
    #     "model": f"{args.virt_pub}/{args.name}",
    #     "base": [
    #         {
    #             "key": args.model,
    #             "sources": [
    #                 {
    #                     "type": "huggingface",
    #                     "user": "local-user",
    #                     "repo": ""
    #                 }
    #             ]
    #         }
    #     ]
    # }


main()