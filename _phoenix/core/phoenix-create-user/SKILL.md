---
name: phoenix-create-user
description: Create or update personal user configuration (config.user.yaml). Use when a new team member joins a project that already has Phoenix installed.
agent_owner: core
phase: core
---

# Phoenix Create User

Creates a personal `_phoenix/_config/config.user.yaml` file (gitignored) with the user's name, language, skill level, and role.

## Workflow

1. Ask the user for their name
2. Ask for preferred communication language
3. Ask for skill level (beginner/intermediate/expert)
4. Ask for role
5. Write `_phoenix/_config/config.user.yaml`

## Output

```yaml
# _phoenix/_config/config.user.yaml (gitignored)
user_name: "Maria"
communication_language: "Portuguese"
user_skill_level: "intermediate"
user_role: "frontend-developer"
```

Agents automatically pick up this file and adapt their communication style accordingly.
