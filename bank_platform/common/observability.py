"""Small bounded-label Prometheus exporter, no account IDs in metrics."""
import time
from collections import Counter
from fastapi.responses import PlainTextResponse

def instrument(app):
    counts = Counter()
    @app.middleware('http')
    async def measure(request, call_next):
        started = time.monotonic()
        response = await call_next(request)
        route = request.scope.get('route')
        name = getattr(route, 'path', 'unmatched')
        counts[(name, response.status_code)] += 1
        response.headers['X-Service-Time-Ms'] = str(round((time.monotonic()-started)*1000))
        return response
    @app.get('/metrics', response_class=PlainTextResponse)
    def metrics():
        lines = ['# TYPE bank_http_requests_total counter']
        for (route, status), value in sorted(counts.items()):
            lines.append(f'bank_http_requests_total{{route="{route}",status="{status}"}} {value}')
        engine = getattr(app.state, 'engine', None)
        if engine:
            with engine.journal._connect() as con:
                lines.append('# TYPE bank_coordinator_transactions gauge')
                for state, count in con.execute('SELECT state,count(*) FROM transactions GROUP BY state'):
                    lines.append(f'bank_coordinator_transactions{{state="{state}"}} {count}')
        return '\n'.join(lines)+'\n'
