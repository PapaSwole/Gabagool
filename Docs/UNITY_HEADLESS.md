# Headless Unity Editor (cloud agents and CI)

Gabagool is pinned to **Unity 6000.7.1f1** (`ProjectSettings/ProjectVersion.txt`, changeset `d6f3d73be958`, URP). Cloud agents on this repo can install that Linux Editor and run it with `-batchmode -nographics`.

The project version is not changed by this setup. GameCI publishes `unityci/editor:ubuntu-6000.7.1f1-linux-il2cpp-4.0.0` for the same version; cloud agents install the official Linux tarball instead so the default Cursor/Grok Build image stays intact.

## One-command usage

```bash
# Install the pinned Editor + Linux IL2CPP module (idempotent)
bash scripts/install-unity-linux.sh

# Confirm the binary and Linux standalone module
scripts/unity-batch.sh --check-install

# Activate from environment secrets, then open the project
scripts/unity-batch.sh --activate-only
scripts/unity-batch.sh Gabagool.EditorTools.CiTasks.OpenProjectAndCheckCompile

# Existing generators / validators
scripts/unity-batch.sh Gabagool.EditorTools.CiTasks.BuildBlock01
scripts/unity-batch.sh Gabagool.EditorTools.CiTasks.ValidateBlock01
scripts/unity-batch.sh Gabagool.EditorTools.CiTasks.BuildFremont
scripts/unity-batch.sh Gabagool.EditorTools.CiTasks.ValidateFremont
scripts/unity-batch.sh Gabagool.EditorTools.CiTasks.BakeFremontNavMesh
scripts/unity-batch.sh Gabagool.EditorTools.CiTasks.ValidateAll

# Tests (skipped by CiTasks if the Test Framework package is absent)
scripts/unity-batch.sh --tests EditMode
scripts/unity-batch.sh --tests PlayMode
```

`BuildFremont`, `ValidateFremont`, and `BakeFremontNavMesh` need the Fremont district files (`Assets/_Project/City/`). They fail with a clear error on `main` until that work is merged. Baking writes NavMesh data into the cell scenes.

Do not run `Gabagool/Build Block01 Play Scene` from CI unless you intend to rewrite `Assets/_Project/Scenes/Block01_Play.unity`.

## Cloud Agent environment

`.cursor/environment.json` installs Unity during environment builds:

- `baseInstall` runs `scripts/install-unity-linux.sh` (Editor 6000.7.1f1 + Linux IL2CPP).
- `install` re-runs the installer if the Editor is missing and checks the binary.

This environment is currently dashboard-managed. After this PR is on `main`, either:

1. Point the environment at `.cursor/environment.json`, or
2. Copy the same `baseInstall` / `install` scripts into the dashboard environment.

License secrets must **not** go in `environment.json`. Add them as Cloud Agent secrets so they appear as environment variables on the VM.

## License secrets

Unity 6.7 licensing rules that matter here:

- [License activation methods (6000.7)](https://docs.unity.com/en-us/engine/6000.7/manual/get-started/install-and-upgrade/licenses-and-activation/license-activation-methods): **Unity Hub is the only method for activating and returning Unity Personal licenses.**
- [Manage your license through the command line (6000.7)](https://docs.unity.com/en-us/engine/6000.7/manual/get-started/install-and-upgrade/licenses-and-activation/managing-your-unity-license): Editor `-serial` / `-username` / `-password` activation **does not apply to Unity Personal**. Personal users log in to Hub to activate and log out to return.
- Manual `.alf` → `.ulf` activation is **not supported for Unity Personal** or Unity Pro assigned seats. It is for Enterprise/Industry assigned seats and legacy serial keys.
- [Headless Editor in containers (6000.7)](https://docs.unity.com/en-us/engine/6000.7/manual/building-and-publishing/docker/introduction): the dedicated Headless Editor in Docker expects a **floating license server**. Named-user licenses, including Personal, and serial activation are not supported in that container path. Floating servers are not available for Personal. This repo therefore installs the **full Linux Editor** on the agent VM and runs `-batchmode -nographics`, which can use a named-user / `.ulf` license.

### Unity Personal needs

| Secret | Value |
| --- | --- |
| `UNITY_LICENSE` | Full contents of `Unity_lic.ulf` after a local Hub Personal activation |
| `UNITY_EMAIL` | Unity ID email |
| `UNITY_PASSWORD` | Unity ID password |

How to produce the `.ulf` (GameCI Personal flow, still the practical CI path):

1. Install Unity Hub and sign in with the account CI will use.
2. Hub → Preferences → Licenses → Add → **Get a free personal license**.
3. Copy the license file:
   - Windows: `C:\ProgramData\Unity\Unity_lic.ulf`
   - macOS: `/Library/Application Support/Unity/Unity_lic.ulf`
   - Linux: `~/.local/share/unity3d/Unity/Unity_lic.ulf`
4. Sign out of Hub afterwards so the local machine does not keep the Personal seat.

`.ulf` files are machine-bound. On a new VM, Unity may ignore a foreign `.ulf` and fall back to `UNITY_EMAIL` / `UNITY_PASSWORD`. Keep all three Personal secrets set.

Unity Personal revenue limits still apply. Do not use Personal for a commercial CI farm if the project is no longer eligible.

### Unity Pro / serial needs

| Secret | Value |
| --- | --- |
| `UNITY_SERIAL` | Serial from the Unity subscriptions page |
| `UNITY_EMAIL` | Unity ID email |
| `UNITY_PASSWORD` | Unity ID password |

Return the local Hub seat before the first CI run so two machines do not consume two seats. Command-line serial activation is the documented headless path for Pro.

### Optional

| Secret | Value |
| --- | --- |
| `UNITY_LICENSE_SERVER` | Floating license server URL (Pro / Enterprise / Industry) |

### Where to add secrets

**Cloud agents**

1. Open the Gabagool Cloud Agent environment in the Cursor / Grok Build dashboard.
2. Add `UNITY_LICENSE`, `UNITY_EMAIL`, `UNITY_PASSWORD`, and `UNITY_SERIAL` (Pro only) as environment secrets.
3. Restart the agent so the VM receives the new variables.
4. Run `scripts/unity-batch.sh --activate-only`.

**GitHub Actions**

Repo → Settings → Secrets and variables → Actions. Add the same names. `.github/workflows/unity-headless.yml` skips Editor jobs when the secrets are missing.

Never commit `.ulf` / `.alf` files, serials, or passwords.

## GitHub Actions

The workflow runs GameCI `unity-test-runner@v4.4.1` for EditMode tests and a Linux `ValidateAll` pass, both pinned to 6000.7.1f1. Jobs are gated on the license secrets.

## What still needs a license

The Editor binary can install and start without secrets. Opening the project, compiling, baking NavMesh, and running generators require a successful activation. Until the owner adds the secrets above, batch runs exit with the Unity license error and this document's secret list.
