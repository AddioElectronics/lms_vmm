# LM Studio Virtual Model Maker
> V0.1.0

A CLI to create virtual models for LM Studio with support for combining multiple base GGUF model files into a single virtual model configuration. 

This is particularly useful when you want to create load presets for different workflows, allowing you to spend less time adjusting settings when swapping tasks.

> **Note:** This tool does not fully support all `model.yaml` properties and is not intended for generating finalized configurations to upload to Hugging Face. It is meant to quickly generate local virtual models to act as a preset container to remember your load configurations in LM Studio—though you can absolutely use the output as a basic starter file to build upon.


## Features

- Generates `model.yaml` virtual model files for LM Studio
- Combine multiple base models as selectable variants in LM Studio
- Supports both tree-based and list-based model selection wizards

## Supported Platforms

Currently only supports Windows. 

> Linux/macOS support can easily be added by implementing the appropriate path configurations.
> May also require fixes to a few functions in [prompts.py](lms_vmm/prompts.py)

## Requirements

- Python 3.7+
- LM Studio
- Existing GGUF model files in the standard LM Studio directory structure

## Usage

Run the tool from command line:
```bash
python -m lms_vmm
```

The tool will guide you through:
1. Selecting models to include in your virtual model
2. Configuring virtual model settings (name, publisher, context length)
3. Generating a `model.yaml` file for LM Studio

## License

This project is licensed under the Unlicense - see the [UNLICENSE](UNLICENSE) file for details.
