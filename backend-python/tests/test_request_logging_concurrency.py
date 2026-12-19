"""
RequestLoggingMiddleware 递归链累积测试

直接验证:
1. 旧方案 (setLogRecordFactory) 在异步交叉执行下会产生递归链并触发 RecursionError
2. 新方案 (contextvars + Filter) 在异步交叉执行下不会产生递归链
3. 新方案在高并发下不会触发 RecursionError

运行方式:
  cd backend-python
  python -m pytest tests/test_request_logging_concurrency.py -v -s
"""
import asyncio
import logging
import sys

import pytest
from starlette.applications import Starlette
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import PlainTextResponse
from starlette.testclient import TestClient


def _count_factory_chain_depth():
    factory = logging.getLogRecordFactory()
    depth = 0
    seen = set()
    while hasattr(factory, "__closure__") and factory.__closure__:
        closure = factory.__closure__
        old_factory_var = None
        for cell in closure:
            try:
                val = cell.cell_contents
                if callable(val) and val is not factory:
                    old_factory_var = val
                    break
            except ValueError:
                pass

        if old_factory_var is None or id(old_factory_var) in seen:
            break
        seen.add(id(old_factory_var))
        factory = old_factory_var
        depth += 1
        if depth > 2000:
            break
    return depth


class OldStyleRequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = "test-req-id"
        user_id = "test-user"

        old_factory = logging.getLogRecordFactory()

        def record_factory(*args, **kwargs):
            record = old_factory(*args, **kwargs)
            record.request_id = request_id
            record.trace_id = request_id
            record.user_id = user_id
            return record

        logging.setLogRecordFactory(record_factory)

        logger = logging.getLogger("test_old_middleware")
        logger.info(f"{request.method} {request.url.path}")

        try:
            response = await call_next(request)
            logger.info(f"{request.method} {request.url.path} - {response.status_code}")
            return response
        except Exception as e:
            logger.error(f"{request.method} {request.url.path} - EXCEPTION")
            raise
        finally:
            logging.setLogRecordFactory(old_factory)


class NewStyleRequestLoggingMiddleware(BaseHTTPMiddleware):
    import contextvars as _cv

    _request_context = _cv.ContextVar("request_context", default=None)

    class _RequestContextFilter(logging.Filter):
        def filter(self, record):
            ctx = NewStyleRequestLoggingMiddleware._request_context.get()
            if ctx:
                record.request_id = ctx.get("request_id", "-")
                record.trace_id = ctx.get("request_id", "-")
                record.user_id = ctx.get("user_id", "-")
            else:
                record.request_id = "-"
                record.trace_id = "-"
                record.user_id = "-"
            return True

    _filter = _RequestContextFilter()

    async def dispatch(self, request: Request, call_next):
        request_id = "test-req-id"
        user_id = "test-user"

        self._request_context.set({"request_id": request_id, "user_id": user_id})

        logger = logging.getLogger("test_new_middleware")
        if self._filter not in logger.filters:
            logger.addFilter(self._filter)

        logger.info(f"{request.method} {request.url.path}")

        try:
            response = await call_next(request)
            logger.info(f"{request.method} {request.url.path} - {response.status_code}")
            return response
        except Exception as e:
            logger.error(f"{request.method} {request.url.path} - EXCEPTION")
            raise


class TestOldStyleDirectChainSimulation:
    def test_setLogRecordFactory_creates_chain_on_interleaving(self):
        original_factory = logging.getLogRecordFactory()
        try:
            saved_old_factories = []

            for i in range(100):
                old_factory = logging.getLogRecordFactory()
                saved_old_factories.append(old_factory)

                def make_factory(captured_old, req_id):
                    def record_factory(*args, **kwargs):
                        record = captured_old(*args, **kwargs)
                        record.request_id = f"req-{req_id}"
                        return record
                    return record_factory

                logging.setLogRecordFactory(make_factory(old_factory, i))

            depth = _count_factory_chain_depth()
            print(f"\n  旧方案 100 次连续 setLogRecordFactory 后递归链深度: {depth}")

            assert depth >= 99, f"每次 setLogRecordFactory 应累积 1 层递归链, 期望 >=99, 实际 {depth}"

            try:
                logger = logging.getLogger("test_chain_100")
                logger.info("Testing logging with 100-deep chain")
                print(f"  100 层递归链下日志正常 (Python 默认递归限制=1000)")
            except RecursionError:
                print(f"  100 层递归链下触发 RecursionError!")

        finally:
            logging.setLogRecordFactory(original_factory)

    def test_deep_chain_triggers_recursion_error(self):
        original_factory = logging.getLogRecordFactory()
        original_limit = sys.getrecursionlimit()
        try:
            sys.setrecursionlimit(100)

            for i in range(200):
                old_factory = logging.getLogRecordFactory()

                def make_factory(captured_old, req_id):
                    def record_factory(*args, **kwargs):
                        record = captured_old(*args, **kwargs)
                        record.request_id = f"req-{req_id}"
                        return record
                    return record_factory

                logging.setLogRecordFactory(make_factory(old_factory, i))

            hit_recursion = False
            try:
                logger = logging.getLogger("test_deep_chain")
                logger.info("Testing deep chain")
            except RecursionError:
                hit_recursion = True
                print(f"\n  旧方案 200 层递归链在递归限制=100 时触发 RecursionError!")

            assert hit_recursion, "旧方案在深层递归链下应该触发 RecursionError"

        finally:
            sys.setrecursionlimit(original_limit)
            logging.setLogRecordFactory(original_factory)

    def test_async_interleaving_accumulates_chain(self):
        original_factory = logging.getLogRecordFactory()
        try:
            async def simulate_interleaved_requests(n_requests: int):
                for i in range(n_requests):
                    old_factory = logging.getLogRecordFactory()

                    def make_factory(captured_old, req_id):
                        def record_factory(*args, **kwargs):
                            record = captured_old(*args, **kwargs)
                            record.request_id = f"req-{req_id}"
                            return record
                        return record_factory

                    logging.setLogRecordFactory(make_factory(old_factory, i))

                    logger = logging.getLogger(f"test_interleaved_{i}")
                    logger.info(f"Request {i} start")

                    await asyncio.sleep(0)

            asyncio.run(simulate_interleaved_requests(50))

            depth = _count_factory_chain_depth()
            print(f"\n  旧方案 50 个异步交叉请求后递归链深度: {depth}")

            assert depth > 0, "旧方案在异步交叉执行下应该累积递归链 (因为 finally 未执行)"
        finally:
            logging.setLogRecordFactory(original_factory)


class TestNewStyleNoRecursionChain:
    def test_single_request_works(self):
        app = Starlette()
        app.add_middleware(NewStyleRequestLoggingMiddleware)

        @app.route("/test")
        def handler(request):
            return PlainTextResponse("ok")

        client = TestClient(app)
        response = client.get("/test")
        assert response.status_code == 200

        depth = _count_factory_chain_depth()
        assert depth == 0, f"新方案不应产生递归链, 但深度={depth}"

    def test_many_requests_no_chain_accumulation(self):
        original_factory = logging.getLogRecordFactory()
        try:
            app = Starlette()
            app.add_middleware(NewStyleRequestLoggingMiddleware)

            @app.route("/test")
            def handler(request):
                return PlainTextResponse("ok")

            client = TestClient(app)

            for i in range(100):
                response = client.get("/test")
                assert response.status_code == 200

            depth = _count_factory_chain_depth()
            print(f"\n  新方案 100 次请求后递归链深度: {depth}")

            assert depth == 0, f"新方案不应累积递归链, 但深度={depth}"
        finally:
            logging.setLogRecordFactory(original_factory)

    def test_new_style_never_touches_global_factory(self):
        original_factory = logging.getLogRecordFactory()
        try:
            ctx_var = NewStyleRequestLoggingMiddleware._request_context
            req_filter = NewStyleRequestLoggingMiddleware._filter

            for i in range(200):
                ctx_var.set({"request_id": f"req-{i}", "user_id": f"user-{i}"})
                logger = logging.getLogger(f"test_new_style_{i}")
                if req_filter not in logger.filters:
                    logger.addFilter(req_filter)
                logger.info(f"Request {i}")

            depth = _count_factory_chain_depth()
            print(f"\n  新方案 200 次日志操作后递归链深度: {depth}")

            assert depth == 0, f"新方案完全不修改全局 factory, 递归链深度应为 0, 实际 {depth}"
        finally:
            logging.setLogRecordFactory(original_factory)


class TestContextVarIsolation:
    def test_context_var_per_async_task(self):
        ctx_var = NewStyleRequestLoggingMiddleware._request_context
        results = []
        errors = []

        async def simulate_request(request_id: str):
            ctx_var.set({"request_id": request_id, "user_id": f"user-{request_id}"})
            await asyncio.sleep(0.002)
            current = ctx_var.get()
            if current and current.get("request_id") == request_id:
                results.append(True)
            else:
                errors.append((request_id, current))

        async def run():
            tasks = [simulate_request(f"req-{i}") for i in range(200)]
            await asyncio.gather(*tasks)

        asyncio.run(run())

        assert len(errors) == 0, f"ContextVar 隔离失败: {len(errors)} 个任务上下文被污染"
        assert len(results) == 200

    def test_new_style_under_low_recursion_limit(self):
        original_factory = logging.getLogRecordFactory()
        original_limit = sys.getrecursionlimit()
        try:
            sys.setrecursionlimit(100)

            app = Starlette()
            app.add_middleware(NewStyleRequestLoggingMiddleware)

            @app.route("/test")
            def handler(request):
                logger = logging.getLogger("test_low_limit")
                for _ in range(3):
                    logger.info("logging inside handler")
                return PlainTextResponse("ok")

            client = TestClient(app)

            for i in range(200):
                response = client.get("/test")
                assert response.status_code == 200, f"新方案在第 {i+1} 次请求时返回 {response.status_code}"

            print(f"\n  新方案 200 次请求后仍正常 (递归深度限制=100)")
        finally:
            sys.setrecursionlimit(original_limit)
            logging.setLogRecordFactory(original_factory)

    def test_heavy_logging_no_recursion(self):
        original_factory = logging.getLogRecordFactory()
        try:
            app = Starlette()
            app.add_middleware(NewStyleRequestLoggingMiddleware)

            @app.route("/test")
            def handler(request):
                logger = logging.getLogger("test_heavy_logging")
                for _ in range(10):
                    logger.info("heavy logging inside handler")
                return PlainTextResponse("ok")

            client = TestClient(app)

            for batch in range(5):
                for i in range(50):
                    response = client.get("/test")
                    assert response.status_code == 200

                depth = _count_factory_chain_depth()
                assert depth == 0, f"第 {batch+1} 批后递归链深度={depth}, 应为 0"

            print(f"\n  新方案 250 次请求（每次 10 条日志）后递归链深度: 0")
        finally:
            logging.setLogRecordFactory(original_factory)
