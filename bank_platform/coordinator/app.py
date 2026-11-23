"""Internal two-phase commit coordinator. Only Gateway publishes a host port."""
from __future__ import annotations

import os
import logging
import fcntl
import asyncio
from contextlib import asynccontextmanager, suppress
from pathlib import Path

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from bank_platform.common.shard_map import load_shard_map
from bank_platform.common.validation import BankingError
from bank_platform.coordinator.engine import CoordinatorEngine, DecisionJournal
from bank_platform.shard.twopc import normalize_txid
from bank_platform.migration.routing_guard import assert_configuration
from bank_platform.migration.shard_cohort import assert_cohort_configuration

MAP = Path(__file__).resolve().parents[2] / 'config' / 'shard_map.json'


def create_app(*, journal: DecisionJournal | None = None,
               transport: httpx.AsyncBaseTransport | None = None) -> FastAPI:
    assert_configuration()
    assert_cohort_configuration()
    db = journal or DecisionJournal(os.getenv('COORDINATOR_DB_PATH', '/app/state/coordinator.sqlite3'))

    @asynccontextmanager
    async def lifespan(app):
        Path(db.path).parent.mkdir(parents=True, exist_ok=True)
        lock = open(db.path + '.lock', 'a')
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            lock.close()
            raise RuntimeError('Another coordinator owns this journal')
        monitor=None
        try:
            db.initialize()
            async with httpx.AsyncClient(transport=transport,timeout=httpx.Timeout(6.0)) as client:
                engine=CoordinatorEngine(db,load_shard_map(os.getenv('SHARD_MAP_FILE',str(MAP))),client)
                app.state.engine=engine
                async def recover_and_watch():
                    while not app.state.recovery_ready:
                        try:
                            await engine.recover_once(startup=True)
                            app.state.recovery_ready=True
                        except asyncio.CancelledError:
                            raise
                        except Exception:
                            logging.getLogger('uvicorn.error').exception('coordinator.initial_recovery_retry')
                            await asyncio.sleep(float(os.getenv('COORDINATOR_STARTUP_RETRY_INTERVAL','2')))

                    await engine.watchdog(float(os.getenv('COORDINATOR_RECOVERY_INTERVAL','3')))
                monitor=asyncio.create_task(recover_and_watch())
                # The process can answer /health while startup recovery waits on DBs.
                # New transfers remain fenced until the initial sweep completes.
                try:
                    yield
                finally:
                    monitor.cancel()
                    with suppress(asyncio.CancelledError):
                        await monitor
        finally:
            app.state.engine=None
            app.state.recovery_ready=False
            lock.close()

    app = FastAPI(title='Durable 2PC Coordinator', version='0.6.0', lifespan=lifespan)
    app.state.engine = None
    app.state.recovery_ready = False

    @app.get('/health')
    def health():
        return {'status': 'alive', 'service': 'coordinator',
                'transactions_ready': app.state.engine is not None and app.state.recovery_ready,
                'routing_epoch': (app.state.engine.mapping.version
                                  if app.state.engine is not None else None)}

    @app.get('/ready')
    def ready():
        try:
            if app.state.engine is None or not app.state.recovery_ready:
                raise RuntimeError('Starting')
            with db._connect() as con:
                con.execute('SELECT 1 FROM transactions LIMIT 1')
            return {'status': 'ready', 'journal_ready': True}
        except Exception:
            return JSONResponse(status_code=503, content={'status': 'unavailable'})

    @app.post('/internal/transactions')
    async def transaction(request: Request):
        if app.state.engine is None or not app.state.recovery_ready:
            return JSONResponse(status_code=503, content={'error': 'COORDINATOR_STARTING'})
        try:
            body = await request.json()
            if type(body) is not dict:
                raise BankingError('INVALID_REQUEST', 'Expected object', 400)
            code, result = await app.state.engine.transfer(body)
        except BankingError as exc:
            return JSONResponse(status_code=exc.http_status, content={'error': exc.code, 'message': exc.message})
        except (ValueError, TypeError):
            return JSONResponse(status_code=400, content={'error': 'INVALID_REQUEST'})
        return JSONResponse(status_code=code, content=result)

    @app.get('/internal/transactions/{transaction_id}')
    async def get_transaction(transaction_id: str):
        if app.state.engine is None:
            return JSONResponse(status_code=503, content={'error': 'COORDINATOR_STARTING'})
        try:
            normalized = normalize_txid(transaction_id)
        except BankingError as exc:
            return JSONResponse(status_code=exc.http_status, content={'error': exc.code})
        row = db.get(normalized)
        if row is None:
            return JSONResponse(status_code=404, content={'transaction_id': normalized, 'status': 'UNKNOWN', 'decision': 'UNKNOWN'})
        return app.state.engine.public_state(row)

    from bank_platform.common.observability import instrument
    instrument(app)
    return app


app = create_app()
