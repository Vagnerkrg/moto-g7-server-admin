from __future__ import annotations

import logging
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from topic_engine import run_daily_research

BASE_DIR = Path(__file__).resolve().parents[2]
STATE_DIR = BASE_DIR / "DADOS"
STATE_FILE = STATE_DIR / "research_schedule.json"
TIMEZONE = ZoneInfo("America/Sao_Paulo")
START_HOUR = 6
START_MINUTE = 0
RETRY_MINUTES = (15, 30, 45)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
LOGGER = logging.getLogger("research-scheduler")


def now() -> datetime:
    return datetime.now(TIMEZONE)


def already_ran_today() -> bool:
    if not STATE_FILE.exists():
        return False
    try:
        value = STATE_FILE.read_text(encoding="utf-8").strip()
        return value == now().date().isoformat()
    except OSError:
        return False


def mark_success() -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(now().date().isoformat(), encoding="utf-8")


def next_run_at(current: datetime) -> datetime:
    scheduled = current.replace(
        hour=START_HOUR,
        minute=START_MINUTE,
        second=0,
        microsecond=0,
    )
    if current < scheduled:
        return scheduled
    return scheduled + timedelta(days=1)


def run_research_with_retries() -> bool:
    base = now().replace(hour=START_HOUR, minute=START_MINUTE, second=0, microsecond=0)
    retry_times = [base + timedelta(minutes=m) for m in (0, *RETRY_MINUTES)]

    for attempt, scheduled_time in enumerate(retry_times, start=1):
        current = now()
        if current < scheduled_time:
            sleep_seconds = (scheduled_time - current).total_seconds()
            LOGGER.info("Próxima tentativa em %.0f segundos (%s).", sleep_seconds, scheduled_time.isoformat())
            time.sleep(max(0, sleep_seconds))

        LOGGER.info("Iniciando pesquisa diária — tentativa %d/%d.", attempt, len(retry_times))
        try:
            result = run_daily_research()
            if not result:
                raise RuntimeError("Motor de pesquisa não retornou temas.")
            mark_success()
            LOGGER.info("Pesquisa concluída. Top 10 disponível para o Moto G.")
            return True
        except Exception as exc:  # noqa: BLE001
            LOGGER.exception("Falha na pesquisa: %s", exc)

    LOGGER.error("Todas as tentativas de pesquisa de hoje falharam.")
    return False


def main() -> None:
    LOGGER.info("Scheduler de pesquisa iniciado | horário fixo: 06:00 | fuso: America/Sao_Paulo")

    while True:
        current = now()
        if current.hour == START_HOUR and current.minute >= START_MINUTE and not already_ran_today():
            run_research_with_retries()
            continue

        target = next_run_at(current)
        sleep_seconds = max(1, int((target - current).total_seconds()))
        LOGGER.info("Aguardando próximo ciclo: %s", target.isoformat())
        time.sleep(min(sleep_seconds, 60))


if __name__ == "__main__":
    main()
