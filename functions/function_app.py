import logging
import os
from datetime import datetime, timezone

import azure.functions as func
from azure.cosmos import CosmosClient

app = func.FunctionApp()


def _gerar_relatorio() -> str:
    agora = datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M UTC")
    linhas = []

    linhas.append("=" * 60)
    linhas.append("PETCARE CLOUD — RELATORIO DIARIO DE ADOCOES")
    linhas.append(f"Data: {agora}")
    linhas.append("=" * 60)

    url = os.environ.get("COSMOSDB_URL")
    key = os.environ.get("COSMOSDB_KEY")
    database = os.environ.get("COSMOSDB_DATABASE", "petcare-db")
    container = os.environ.get("COSMOSDB_CONTAINER_ANIMALS", "animals")

    if not url or not key:
        linhas.append("ERRO: COSMOSDB_URL ou COSMOSDB_KEY nao configurados.")
        return "\n".join(linhas)

    client = CosmosClient(url, credential=key)
    db = client.get_database_client(database)
    animais = list(db.get_container_client(container).read_all_items())

    total = len(animais)
    disponiveis   = sum(1 for a in animais if a.get("adoption_status") == "available")
    em_tratamento = sum(1 for a in animais if a.get("adoption_status") == "in_treatment")
    adotados      = sum(1 for a in animais if a.get("adoption_status") == "adopted")
    reservados    = sum(1 for a in animais if a.get("adoption_status") == "reserved")

    linhas.append(f"Total de animais registados : {total}")
    linhas.append(f"Disponiveis para adocao     : {disponiveis}")
    linhas.append(f"Em tratamento               : {em_tratamento}")
    linhas.append(f"Adotados                    : {adotados}")
    linhas.append(f"Reservados                  : {reservados}")

    if disponiveis > 0:
        linhas.append("--- Animais disponiveis para adocao ---")
        for animal in animais:
            if animal.get("adoption_status") == "available":
                nome    = animal.get("name", "Sem nome")
                especie = animal.get("species", "-")
                raca    = animal.get("breed", "-")
                linhas.append(f"  - {nome} ({especie} / {raca})")

    linhas.append("=" * 60)
    linhas.append("Fim do relatorio.")
    return "\n".join(linhas)


@app.timer_trigger(
    schedule="0 0 8 * * *",
    arg_name="timer",
    run_on_startup=False,
    use_monitor=True,
)
def relatorio_diario_adocoes(timer: func.TimerRequest) -> None:
    relatorio = _gerar_relatorio()
    for linha in relatorio.split("\n"):
        logging.info(linha)


@app.route(route="relatorio", methods=["GET"], auth_level=func.AuthLevel.FUNCTION)
def relatorio_http(req: func.HttpRequest) -> func.HttpResponse:
    relatorio = _gerar_relatorio()
    for linha in relatorio.split("\n"):
        logging.info(linha)
    return func.HttpResponse(relatorio, mimetype="text/plain; charset=utf-8", status_code=200)
