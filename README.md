# Enterprise Endpoint Automation Toolkit

**Python + PowerShell · Microsoft Intune · Workspace ONE UEM · Read-only compliance analysis**

A working endpoint-engineering portfolio project: normalize device exports, identify stale check-ins and compliance risks, compare inventories over time, and produce audit-ready local reports. No cloud account or API token is required to try it.

![Enterprise Endpoint Dashboard generated from the sample device inventory](docs/dashboard-preview.png)

*Static dashboard written from [`enterprise-endpoint-toolkit/examples/devices.json`](enterprise-endpoint-toolkit/examples/devices.json) on 2026-12-11. Fictitious lab devices only.*

[Full toolkit guide](enterprise-endpoint-toolkit/README.md) · [Python CLI](enterprise-endpoint-toolkit/src/endpoint_toolkit/cli.py) · [PowerShell audit module](enterprise-endpoint-toolkit/powershell/EndpointToolkit.psm1) · [CI workflow](.github/workflows/endpoint-toolkit-ci.yml)

## What it does

| Capability | Python | PowerShell |
| --- | :---: | :---: |
| Offline inventory assessment from JSON export | ✅ | ✅ |
| Intune / Workspace ONE field normalization | ✅ | ✅ |
| Separate compliance and stale-check-in checks | ✅ | ✅ |
| Safe handling of unknown/incomplete records | ✅ | ✅ |
| JSON and CSV reports | ✅ | ✅ |
| Self-contained HTML dashboard | ✅ | — |
| Baseline comparison: new/missing/regressed devices | ✅ | — |
| Optional read-only Graph and Workspace ONE API inventory | ✅ | — |
| Unit/regression tests | unittest | Pester |

## Try it — no credentials or hosted services

Requires Python 3.11+. From the repository root, the `toolbox/toolbox.py` entry point runs the toolkit with the standard library only.

```bash
# Sample inventory. Writes reports/report.json, reports/inventory.csv, and reports/dashboard.html.
python toolbox/toolbox.py analyze \
  --input enterprise-endpoint-toolkit/examples/devices.json \
  --out reports

# Built-in three-device demo. Check-in dates are relative to today.
python toolbox/toolbox.py demo --out reports

# Checked-in snapshots. Writes reports/drift.json.
python toolbox/toolbox.py compare \
  --baseline enterprise-endpoint-toolkit/examples/baseline.json \
  --current enterprise-endpoint-toolkit/examples/current.json \
  --out reports
```

Install the package to use the `endpoint-toolkit` command and to run the same Python tests as CI:

```bash
python -m pip install ./enterprise-endpoint-toolkit
python -m unittest discover -s enterprise-endpoint-toolkit/tests -p "test_*.py" -v
```

PowerShell 7+:

```powershell
pwsh -File ./toolbox/toolbox.ps1 -OutDirectory ./reports
pwsh -File ./toolbox/toolbox.ps1 -InputPath ./enterprise-endpoint-toolkit/examples/devices.json -StaleDays 14

# Unit tests (Pester 5, same file CI runs):
Invoke-Pester ./enterprise-endpoint-toolkit/tests/EndpointToolkit.Tests.ps1 -CI
```

Open `reports/dashboard.html` locally. It is one static file and loads no external assets. Keep generated reports out of this public repository.

### Understanding risk results

- **High:** explicitly noncompliant.
- **Medium:** check-in older than the configured threshold (default 30 days).
- **Unknown:** missing, malformed, or future check-in data, or unknown compliance status.
- **Low:** compliant with a recent check-in.
- **Missing from a newer export:** investigate. Removal from an inventory file does **not** prove that a device was retired or remediated.

Risk is a review aid, **not a tenant policy engine**. The tools do not update devices, change directory objects, or run remote commands.

## Sample output

The numbers in this section are the local results for the fixture files named above. The screenshot is the HTML report from the sample `analyze` command.

### Sample inventory

On 2026-12-11, `analyze` of `examples/devices.json` with the default 30-day threshold produced:

| Device | Compliance | Freshness | Risk |
| --- | --- | --- | --- |
| LAB-MAC-02 | noncompliant | stale (2023-01-01) | high |
| LAB-WIN-01 | compliant | stale (2026-11-10) | medium |
| LAB-IOS-03 | unknown | unknown (no check-in) | unknown |

Summary written to `report.json`: **3** total, **1** high, **1** medium, **1** unknown, **0** low, **1** noncompliant, **2** stale, **1** unknown compliance, **1** unknown freshness. `inventory.csv` has those three rows in the same order.

LAB-WIN-01 stays medium on later runs of this command: its check-in, 2026-11-10, is already past 30 days. The PowerShell tests pin the clock to 2026-11-21, when that check-in is still recent, and expect this file to score **low** for LAB-WIN-01 (total 3, high 1, unknown 1, low 1).

### Baseline comparison

On 2026-12-11, `compare` of `examples/baseline.json` and `examples/current.json` printed:

```text
Compared 3 previous and 3 current devices
Regressed: 1; new: 1; missing: 1
```

`drift.json` counts from that run: added 1, missing 1, regressed 1, unchanged 1, improved 0, changed 0.

| Device | Result |
| --- | --- |
| LAB-WIN-100 | compliant to noncompliant (regressed) |
| LAB-MAC-200 | same compliance in both files (unchanged) |
| LAB-IPAD-300 | only in the baseline (missing) |
| LAB-WIN-400 | only in the current file, compliance unknown (added) |

Scoring the same two files on 2027-01-15 returns those same counts. By that date the 2026-11-20 check-ins are stale, so LAB-MAC-200 is medium on both sides and LAB-WIN-100 moves from medium to high. LAB-WIN-400 stays unknown. Unknown stays a separate outcome from a healthy device.

### Test suite

CI runs `unittest` on Python 3.11, 3.12, and 3.13, then Pester 5.7.1. The files it executes contain 23 Python tests and 8 Pester tests, using these fixtures and mocked HTTP responses. The tests cover:

- unknown compliance or check-in data is counted on its own and is not treated as compliant
- explicit noncompliance is high, including when the check-in is missing
- a lower risk is **changed**, not improved, when the newer compliance or check-in is unknown
- duplicate device ids are rejected during comparison
- dashboard HTML escapes device fields, and CSV cells that start with formula characters are quoted
- Graph and Workspace ONE reads fail closed when a page is truncated or the next link leaves the expected host

No test calls a live tenant or records a timing benchmark.

## For enterprise environments

`enterprise-endpoint-toolkit/src/endpoint_toolkit/api.py` contains read-only connectors for Microsoft Graph managedDevices and Workspace ONE UEM device search. The operator supplies an existing, short-lived, scoped access token. The CLI does not perform interactive authentication. Workspace ONE result pagination is tenant-specific, and the connector rejects a response when incomplete results can be detected.

Review [architecture, security boundaries, and limitations](enterprise-endpoint-toolkit/docs/ARCHITECTURE.md) before using live data.

**Privacy:** Never commit access tokens, names or IDs from production device inventories, or generated reports. Reports are written only to the local `--out` directory.

## Project handoff tools

[Offline Project Profiles](project-profiles/README.md) validates and compares repository, branch, domain, and hosting metadata before a handoff. Start with the fictional example. The tool does not call a service, use an account, or change a deployment.

## Additional learning samples

The `arcade/` directory and the other `toolbox/` language files are standalone educational examples in Go, Ruby, Java, C#, JavaScript, and TypeScript. They are separate from the endpoint reports. The Python and PowerShell `toolbox` entry points run the endpoint auditing tools.

## License

[MIT License](LICENSE) © 2026 Nicholai Madias.

---

Built to demonstrate practical endpoint compliance reporting, repeatable tests, and explicit security boundaries.
