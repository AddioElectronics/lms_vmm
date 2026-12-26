# LM Studio Virtual Model Maker
> V0.1.0

A simple CLI script to help create virtual models for LM Studio with support for combining multiple base GGUF model files into a single virtual model configuration. 

This is particularly useful when you want to create presets load settings for different workflows, allowing you to spend less time adjusting settings when swapping tasks.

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

After generating the model file, they will be selectable in your standard model list.
If you combine more than one GGUF into a single virtual model, you can switch between them by choosing a different variant when loading the model.

<img width="751" height="387" alt="model_select" src="https://github.com/user-attachments/assets/53ad4c18-3170-4618-b30e-daada88a022d" />

This is especially handy with third-party tools such as the Continue VS Code extension: rather than registering every model separately and switching models inside Continue each time, you only need to change the selected variant in LM Studio.

## Roadmap

> Notice: Tool is not currently a high priority, and may not receive updates for the foreseeable future.

1. Non-wizard CLI usage
2. Modifying/extending current virtual models

## License

This project is licensed under the Unlicense - see the [UNLICENSE](UNLICENSE) file for details.
