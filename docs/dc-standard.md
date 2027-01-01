# Dreamers Collective — GitOps, CI/CD & Secrets Standard

Kilde: `dreamers-collective/.github` (letvægts kontrolplan).

## 1. Branch & PR-flow
- Push **aldrig** direkte til `main` — alle aktive repos er låst med GitHub Ruleset (`pull_request` påkrævet, `non_fast_forward`, `deletion`).
- Én branch pr. opgave (`<type>/<slug>`), squash-merge (`allow_squash_merge`, `delete_branch_on_merge`, `allow_auto_merge`).
- Dependabot vulnerability alerts skal være slået til på alle aktive repos.

## 2. CI/CD & lokale runners
- Org-level runners på `VM 306` (`dev-ci-01`):
  - `runs-on: [self-hosted, dc-local]` — plain runner uden Docker-socket (`ci-dc-plain`, `4g tmpfs`).
  - `runs-on: [self-hosted, dc-local-docker]` — med rootless Docker-socket (`ci-dc-docker`).
- Reusable workflows i dette repo:
  - `dreamers-collective/.github/.github/workflows/ci-node.yml@main`
  - `dreamers-collective/.github/.github/workflows/ci-python.yml@main`
  - `dreamers-collective/.github/.github/workflows/deploy-sliplane.yml@main`

## 3. Secrets & isolation
- **Produktion (Azure Key Vault):** `dc-data-kv` er kanonisk vault for DC-produktion (fx `dc-macro-mcp` secrets kopieret til Sliplane, jf. `dc-macro-mcp/AGENTS.md`).
- **Udvikling (Doppler):** `dc-team-agent` (fuldstændigt adskilt fra `agent-stefan` og `tc-data-kv-tc`).
  - Udvikling (`Mac` + Coder `dc` `/home/dev/dc`): `dc-team-agent/dev`.
  - Ikke-hemmelige/delte configs: fx `dc-team-agent/prd_dc_macro_mcp`.
- Udskriv **aldrig** secret-værdier i kode, PR'er, chat eller logs. Brug kun `doppler secrets --only-names` og `doppler run -- <cmd>`.

## 4. Kontrol & drift
```sh
python3 scripts/dc_rulesets.py --check
python3 scripts/dc_rulesets.py --apply
python3 -m unittest discover -s tests -v
```
