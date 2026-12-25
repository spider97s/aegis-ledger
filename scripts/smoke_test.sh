#!/usr/bin/env bash
set -euo pipefail

# Deve receber uma imagem que já esteja no Docker local.
: "${SMOKE_IMAGE:?Defina SMOKE_IMAGE com a imagem a validar}"
SMOKE_PLATFORM="${SMOKE_PLATFORM:-linux/$(docker version --format '{{.Server.Arch}}')}"
export SMOKE_IMAGE SMOKE_PLATFORM

case "$SMOKE_PLATFORM" in
    linux/amd64|linux/arm64) ;;
    *) echo "Plataforma não suportada: $SMOKE_PLATFORM" >&2; exit 1 ;;
esac

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# Projeto único para não remover containers/volumes de desenvolvimento.
project="aegis-ledger-smoke-${GITHUB_RUN_ID:-local}-${GITHUB_RUN_ATTEMPT:-0}-$$"

compose() {
    docker compose --env-file /dev/null \
        --project-name "$project" \
        --file "$root/docker-compose.smoke.yml" "$@"
}

cleanup() {
    local result=$?
    trap - EXIT
    if (( result != 0 )); then
        echo "Smoke test falhou. Diagnóstico:"
        compose ps -a || true
        compose logs --no-color || true
    fi
    # Remove somente os containers, redes e volumes do projeto descartável.
    if ! compose down --volumes --remove-orphans; then
        echo "Falha ao limpar o ambiente de smoke tests." >&2
        if (( result == 0 )); then result=1; fi
    fi
    exit "$result"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

echo "Validando $SMOKE_IMAGE ($SMOKE_PLATFORM)"
# Falha caso a imagem não esteja localmente disponível para a plataforma.
# O 'pull_policy: never' evita testar uma versão anterior do GHCR.

# Primeiro inicia e aguarda PostgreSQL e Redis.
compose up -d --wait --wait-timeout 90 postgresql redis

# Executa as migrations dentro da imagem que será distribuída.
# O banco é novo e descartável.
compose run --rm --no-deps --pull never app alembic upgrade head

# Inicia a aplicação com o CMD original do Dockerfile.
compose up -d --no-deps --no-build --pull never app

# A requisição é feita dentro do container, sem expor nenhuma porta no host.
# Não depende de curl, jq ou pytest instalados na imagem.
for attempt in $(seq 1 30); do
    if compose exec -T app python - "$SMOKE_PLATFORM" <<'PY'
import json
import platform
import sys
from pathlib import Path
from urllib.request import urlopen
from urllib.error import URLError

expected_machine = {"linux/amd64": "x86_64", "linux/arm64": "aarch64"}[sys.argv[1]]
if platform.machine() != expected_machine:
    raise RuntimeError(f"Arquitetura incorreta: {platform.machine()}")

# Confirma que os avisos legais acompanham a imagem distribuída.
for filename in ("LICENSE", "NOTICE", "THIRD_PARTY_NOTICES.md"):
    path = Path("/app") / filename
    if not path.is_file() or not path.read_text(encoding="utf-8").strip():
        raise RuntimeError(f"Arquivo de licenciamento ausente ou vazio: {filename}")

def get(path):
    try:
        with urlopen(
            f"http://127.0.0.1:8000{path}",
            timeout=5,
        ) as response:
            if response.status != 200:
                raise RuntimeError(
                    f"{path}: HTTP {response.status}"
                )

            return json.load(response)

    except (URLError, TimeoutError) as exc:
        raise SystemExit(
            f"Health check indisponível ({path}): {exc}"
        ) from None

basic = get("/health/")
if basic.get("status") != "healthy":
    raise RuntimeError(f"Health check inválido: {basic}")

detailed = get("/health/detailed")
if detailed.get("status") != "healthy":
    raise RuntimeError(f"Health check detalhado inválido: {detailed}")

for dependency in ("database", "redis"):
    if detailed.get("checks", {}).get(dependency, {}).get("status") != "healthy":
        raise RuntimeError(f"{dependency} indisponível: {detailed}")

print(json.dumps(detailed, indent=2))
PY
    then
        echo "Smoke test aprovado: $SMOKE_PLATFORM"
        exit 0
    fi

    echo "Tentativa $attempt/30: aguardando a API..."
    sleep 3
done

echo "API ou dependências não ficaram saudáveis." >&2
exit 1
