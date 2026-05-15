---
name: phoenix-init
description: Configuration loader and initializer. Loads or creates Phoenix configuration files. Called by all agents at startup.
agent_owner: core
phase: core
---

# Phoenix Init

Configuration entry point for Phoenix. All agents call this skill at activation to get their runtime configuration.

## Modes

### Fast Path (config exists)
If `_phoenix/core/config.yaml` exists:
1. Load the config file
2. Return all config values as structured data
3. No user interaction needed

### Init Path (config missing)
If config doesn't exist:
1. Walk through questions from `module.yaml`
2. Collect answers from the user
3. Write `_phoenix/_config/core/config.yaml`
4. Write module-specific config files
5. Create required directories

## Config Structure

```yaml
# _phoenix/_config/core/config.yaml
user_name: "Grace"
communication_language: "English"
user_skill_level: "expert"
user_role: "full-stack-developer"
document_output_language: "English"
output_folder: "_phoenix-output"
```

## Usage by Agents

Every agent activation begins with:
```
1. Run phoenix-init → get config
2. Use config values for adaptive behavior
```

The config drives:
- Communication language
- Detail level (based on skill_level)
- Role-specific context
- Output paths
