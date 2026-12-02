"""Bounded single-process request protection and privacy-safe access logs."""
import json
import logging
import os
import time
from collections import OrderedDict, deque
from uuid import uuid4

from starlette.responses import JSONResponse


class RateLimiter:
    def __init__(self, capacity=4096, window=60):
        self.capacity = capacity
        self.window = window
        self.buckets = OrderedDict()

    def allow(self, key, limit, now):
        bucket = self.buckets.get(key)
        if bucket is None:
            if len(self.buckets) >= self.capacity:
                self.buckets.popitem(last=False)
            bucket = self.buckets[key] = deque()
        self.buckets.move_to_end(key)
        while bucket and bucket[0] <= now - self.window:
            bucket.popleft()
        if len(bucket) >= limit:
            return False
        bucket.append(now)
        return True


class ProtectionMiddleware:
    def __init__(self, app):
        self.app = app
        self.limiter = RateLimiter()
        self.logger = logging.getLogger('uvicorn.error')

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)
        path = scope['path']
        request_id = uuid4().hex
        start = time.monotonic()
        status = 500
        async def wrapped(message):
            nonlocal status
            if message['type'] == 'http.response.start':
                status = message['status']
                message['headers'] = list(message.get('headers', [])) + [
                    (b'x-request-id', request_id.encode()),
                    (b'x-content-type-options', b'nosniff'),
                    (b'x-frame-options', b'DENY'),
                    (b'referrer-policy', b'no-referrer'),
                    (b'cache-control', b'no-store'),
                ]
            await send(message)
        try:
            limit = 0
            group = 'general'
            if path in ('/api/login', '/api/register'):
                limit, group = 20, 'auth'
            elif path == '/api/chat/stream':
                limit, group = 30, 'chat'
            elif path.startswith('/api/') and path not in ('/api/health', '/api/ready', '/api/live'):
                limit = 240
            peer = (scope.get('client') or ('unknown', 0))[0]
            if limit and not self.limiter.allow((peer, group), limit, start):
                response = JSONResponse({'detail': 'Too many requests'}, status_code=429, headers={'Retry-After': '60'})
                await response(scope, receive, wrapped)
            else:
                await self.app(scope, receive, wrapped)
        finally:
            route = scope.get('route')
            self.logger.info(json.dumps({'event': 'http_request', 'request_id': request_id, 'method': scope['method'], 'route': getattr(route, 'path', 'unmatched'), 'status': status, 'duration_ms': round((time.monotonic()-start)*1000)}))


def validate_production():
    if os.getenv('DOCUMIND_ENV') != 'production':
        return
    secret = os.getenv('JWT_SECRET', '')
    if len(secret) < 32 or secret in {'replace-with-random-secret', 'localdev'}:
        raise RuntimeError('Production requires a strong JWT_SECRET')
    if os.getenv('DB_PASSWORD', '') in {'', 'localdev'}:
        raise RuntimeError('Production requires a non-default DB_PASSWORD')
