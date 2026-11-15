#!/usr/bin/env bash
# Cria (ou actualiza) o armazenamento dos ficheiros do manual no Azure.
#
#   az login
#   tools/azure/aprovisionar.sh <subscricao> <grupo-de-recursos> <conta> <regiao>
#
# Exemplo:
#   tools/azure/aprovisionar.sh "Minha Subscrição" rg-tum-manual tummanual westeurope
#
# Pode correr-se várias vezes: só cria o que faltar.
#
# O que fica criado:
#   - uma conta de armazenamento (Standard_LRS, StorageV2, TLS 1.2);
#   - o contentor "material", com LEITURA PÚBLICA de cada ficheiro
#     (quem tiver o endereço de um ficheiro consegue abri-lo; não é possível
#     listar o conteúdo sem credenciais);
#   - regras de CORS para o site conseguir mostrar PDF, áudio e vídeo;
#   - permissão de escrita para o utilizador com sessão iniciada.
#
# Origens do site permitidas (separadas por espaço), substituíveis por ORIGENS:
set -euo pipefail

ORIGENS="${ORIGENS:-https://manual-ensaiador.tum.pt https://arcum1991.github.io http://localhost:8000 http://127.0.0.1:8000}"
CONTENTOR="material"

if [ "$#" -ne 4 ]; then
  sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'
  exit 2
fi
SUBSCRICAO="$1"; GRUPO="$2"; CONTA="$3"; REGIAO="$4"

command -v az >/dev/null || { echo "A CLI 'az' não está instalada: https://aka.ms/azure-cli" >&2; exit 1; }
az account show >/dev/null 2>&1 || { echo "Sem sessão no Azure. Corra 'az login' primeiro." >&2; exit 1; }

echo "→ Subscrição: $SUBSCRICAO"
az account set --subscription "$SUBSCRICAO"

echo "→ Grupo de recursos: $GRUPO ($REGIAO)"
az group create --name "$GRUPO" --location "$REGIAO" --output none

echo "→ Conta de armazenamento: $CONTA"
if ! az storage account show --name "$CONTA" --resource-group "$GRUPO" >/dev/null 2>&1; then
  az storage account create \
    --name "$CONTA" --resource-group "$GRUPO" --location "$REGIAO" \
    --sku Standard_LRS --kind StorageV2 \
    --min-tls-version TLS1_2 --https-only true \
    --allow-blob-public-access true \
    --output none
else
  az storage account update --name "$CONTA" --resource-group "$GRUPO" \
    --allow-blob-public-access true --min-tls-version TLS1_2 --https-only true --output none
fi

echo "→ Permissão de escrita para o utilizador actual"
UTILIZADOR="$(az ad signed-in-user show --query id -o tsv)"
AMBITO="$(az storage account show --name "$CONTA" --resource-group "$GRUPO" --query id -o tsv)"
if ! az role assignment create --assignee-object-id "$UTILIZADOR" --assignee-principal-type User \
     --role "Storage Blob Data Contributor" --scope "$AMBITO" --output none; then
  echo "AVISO: não foi possível atribuir a permissão de escrita (é preciso ser Owner ou" >&2
  echo "       User Access Administrator). Sem ela, 'python -m biblioteca ingerir' falha." >&2
fi

CHAVE="$(az storage account keys list --account-name "$CONTA" --resource-group "$GRUPO" --query '[0].value' -o tsv)"

echo "→ Contentor: $CONTENTOR (leitura pública por ficheiro)"
az storage container create --name "$CONTENTOR" --account-name "$CONTA" --account-key "$CHAVE" \
  --public-access blob --output none
# 'create' não altera um contentor que já exista; garantir o acesso público.
az storage container set-permission --name "$CONTENTOR" --account-name "$CONTA" --account-key "$CHAVE" \
  --public-access blob --output none

echo "→ Versão do serviço (para pedidos por intervalo: avançar no áudio e no vídeo)"
az storage account blob-service-properties update --account-name "$CONTA" --resource-group "$GRUPO" \
  --default-service-version 2021-08-06 --output none

echo "→ CORS"
az storage cors clear --services b --account-name "$CONTA" --account-key "$CHAVE"
# shellcheck disable=SC2086
az storage cors add --services b --account-name "$CONTA" --account-key "$CHAVE" \
  --methods GET HEAD OPTIONS \
  --origins $ORIGENS \
  --allowed-headers '*' \
  --exposed-headers Accept-Ranges Content-Range Content-Length Content-Type \
  --max-age 86400
unset CHAVE

BASE="$(az storage account show --name "$CONTA" --resource-group "$GRUPO" --query primaryEndpoints.blob -o tsv)$CONTENTOR"
cat <<FIM

Pronto. Ponha isto em catalogo/config.yaml:

  base_url: $BASE
  armazenamento:
    tipo: azure
    conta: $CONTA
    contentor: $CONTENTOR

Depois: python -m biblioteca enviar .biblioteca-local   (se já ingeriu para a pasta local)
        python -m biblioteca verificar
FIM
