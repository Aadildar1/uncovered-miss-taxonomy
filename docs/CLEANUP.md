# Where everything lives, and how to remove it

Nothing was installed on Windows. Everything downloaded for this project sits
in two Docker objects, plus this repository folder.

| What | Where | Rough size |
|---|---|---|
| ChampSim source, its compiled dependencies, the built simulator, all traces and miss dumps | Docker volume `p04-sim` | grows with traces |
| Linux build environment (Ubuntu, compiler, tools) | Docker image `p04-champsim:1` | about 0.6 GB |
| Code, configs, logs, results, notes | this folder (`p04-miss-taxonomy`) | small |

## Remove everything after the evaluation

Run these in PowerShell. They delete the simulator, the traces and the build
environment. They cannot be undone, so push the repository to GitHub first.

```powershell
docker volume rm p04-sim
```

```powershell
docker image rm p04-champsim:1
```

```powershell
docker builder prune -f
```

The repository folder is not touched by these commands. Keep it, or delete it
by hand once it is safely on GitHub.

## Remove only the traces (keep the simulator)

```powershell
docker run --rm -v p04-sim:/sim p04-champsim:1 rm -rf /sim/traces /sim/dumps
```
