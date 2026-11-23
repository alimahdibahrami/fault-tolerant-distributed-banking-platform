"""Bounded-label metrics. Duration measures time to response headers."""
import json
import time
from collections import Counter
from fastapi.responses import PlainTextResponse

BOUNDS=(.005,.01,.025,.05,.1,.25,.5,1,2.5,5,10,30,float('inf'))

def instrument(app):
    counts=Counter();duration_sum=Counter();buckets=Counter()
    state={'inflight':0,'ready':0}
    @app.middleware('http')
    async def measure(request,call_next):
        started=time.monotonic();status=500;state['inflight']+=1
        try:
            response=await call_next(request);status=response.status_code
            response.headers['X-Service-Time-Ms']=str(round((time.monotonic()-started)*1000))
            return response
        finally:
            elapsed=time.monotonic()-started
            route=getattr(request.scope.get('route'),'path','unmatched')
            key=(route,status);counts[key]+=1;duration_sum[key]+=elapsed
            for bound in BOUNDS:
                if elapsed<=bound:buckets[(route,status,bound)]+=1
            if route=='/ready':state['ready']=int(status==200)
            state['inflight']-=1
    @app.get('/metrics',response_class=PlainTextResponse)
    async def metrics():
        # Runs on the event loop: no concurrent iteration from a worker thread.
        lines=['# TYPE bank_http_requests_total counter',
               '# TYPE bank_http_request_duration_seconds histogram']
        for (route,status),count in sorted(counts.items()):
            labels=f'route={json.dumps(route)},status="{status}"'
            lines.append(f'bank_http_requests_total{{{labels}}} {count}')
            lines.append(f'bank_http_request_duration_seconds_sum{{{labels}}} {duration_sum[(route,status)]}')
            lines.append(f'bank_http_request_duration_seconds_count{{{labels}}} {count}')
            for bound in BOUNDS:
                le='+Inf' if bound==float('inf') else str(bound)
                lines.append(f'bank_http_request_duration_seconds_bucket{{{labels},le="{le}"}} {buckets[(route,status,bound)]}')
        lines+=['# TYPE bank_banking_ready gauge',f'bank_banking_ready {state["ready"]}',
                '# TYPE bank_http_inflight_requests gauge',f'bank_http_inflight_requests {state["inflight"]}']
        engine=getattr(app.state,'engine',None)
        if engine:
            with engine.journal._connect() as con:
                lines.append('# TYPE bank_coordinator_transactions gauge')
                for status,count in con.execute('SELECT state,count(*) FROM transactions GROUP BY state'):
                    lines.append(f'bank_coordinator_transactions{{state="{status}"}} {count}')
        return '\n'.join(lines)+'\n'
