# Offline Project Profiles

Record where a website or public project lives, preview a handoff, and compare the target before changing a deployment. Use one small JSON file per environment. The tool checks metadata format and highlights fields that changed; it does not confirm ownership, provider settings, DNS, or deployment status.

From the Toolbox root, with Python 3.11 or newer:

```console
python project-profiles/project_profile.py validate project-profiles/examples/site.json
python project-profiles/project_profile.py preview project-profiles/examples/site.json
python project-profiles/project_profile.py compare before.json after.json
python -m unittest discover -s project-profiles/tests -v
```

Start with the [fictional example](examples/site.json). Project types are `portfolio`, `nonprofit`, `business`, `learning`, and `other`. The required fields are `name`, `type`, `repository`, and `branch`; the optional fields are `domain`, `registrar`, `dns`, and `hosting`. Omit unknown optional values. Repository URLs are normalized to HTTPS GitHub URLs. The comparison emits only changed fields in JSON; `null` means a field is absent on that side.

**Privacy boundary:** No network, accounts, credentials, browser data, host commands, or background storage. Only use publishable metadata. This is a field allowlist, not a secret scanner; do not enter private repository names, internal hostnames, credential material, or personal data. Review preview or comparison output before sharing it.
