"""
零星用工单审批全流程自动化测试脚本
模拟手机端(H5)管理员登录 -> 查询待审批工单 -> 审批通过/退回

在关键逻辑节点添加详细日志，方便排查问题
用法:
  本地: python scripts/test_approval_flow.py
  服务器: docker exec sstcp-backend python3 /tmp/test_approval_flow.py
"""
import sys
import time
import logging
import inspect
from datetime import datetime

sys.path.insert(0, "/app" if "/app" in sys.path else ".")

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("approval_test")

SEPARATOR = "=" * 70


class TestResult:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []

    def ok(self, name):
        self.passed += 1
        log.info(f"  ✅ PASS: {name}")

    def fail(self, name, detail=""):
        self.failed += 1
        msg = f"  ❌ FAIL: {name}" + (f" — {detail}" if detail else "")
        log.error(msg)
        self.errors.append(msg)

    def summary(self):
        total = self.passed + self.failed
        log.info(SEPARATOR)
        log.info(f"测试结果: {self.passed}/{total} 通过, {self.failed} 失败")
        if self.errors:
            log.error("失败列表:")
            for e in self.errors:
                log.error(f"  {e}")
        log.info(SEPARATOR)
        return self.failed == 0


result = TestResult()


def check_service_signatures():
    """检查所有工单服务层 partial_update / update 方法签名一致性"""
    log.info(SEPARATOR)
    log.info("阶段 0: 服务层方法签名一致性检查")
    log.info(SEPARATOR)

    from app.services.spot_work import SpotWorkService
    from app.services.temporary_repair import TemporaryRepairService
    from app.services.periodic_inspection import PeriodicInspectionService

    services = [
        ("SpotWorkService", SpotWorkService),
        ("TemporaryRepairService", TemporaryRepairService),
        ("PeriodicInspectionService", PeriodicInspectionService),
    ]

    expected_params = {"self", "id", "dto", "operator_id", "operator_name"}

    for svc_name, svc_cls in services:
        for method_name in ["partial_update", "update"]:
            method = getattr(svc_cls, method_name, None)
            if method is None:
                log.warning(f"  ⚠ {svc_name}.{method_name}() 不存在，跳过")
                continue

            sig = inspect.signature(method)
            params = set(sig.parameters.keys())
            log.info(f"  {svc_name}.{method_name}() 签名: {sig}")

            has_operator = "operator_id" in params and "operator_name" in params
            test_name = f"{svc_name}.{method_name}() 包含 operator_id/operator_name"

            if has_operator:
                result.ok(test_name)
            else:
                result.fail(test_name, f"缺少 operator_id/operator_name，当前参数: {params}")

            missing = expected_params - params
            if missing and has_operator:
                log.debug(f"    额外缺失参数: {missing}")

    log.info("")


def simulate_admin_login():
    """模拟管理员登录获取Token"""
    log.info(SEPARATOR)
    log.info("阶段 1: 模拟管理员登录")
    log.info(SEPARATOR)

    from app.database import SessionLocal
    from app.models.personnel import Personnel
    from app.auth import create_access_token

    db = SessionLocal()

    admin = db.query(Personnel).filter(Personnel.role == "管理员").first()
    if not admin:
        admin = db.query(Personnel).filter(Personnel.role == "部门经理").first()

    if not admin:
        result.fail("管理员用户查询", "数据库中没有管理员或部门经理用户")
        db.close()
        return None, None, db

    log.info(f"  找到管理员: name={admin.name}, role={admin.role}, id={admin.id}")

    token_data = {
        "sub": str(admin.id),
        "name": admin.name,
        "role": admin.role,
    }
    token = create_access_token(data=token_data)
    log.info(f"  Token 生成成功: {token[:30]}...")

    result.ok("管理员登录")
    db.close()

    class FakeUserInfo:
        id = admin.id
        name = admin.name
        role = admin.role
        is_manager = admin.role in ("管理员", "部门经理")

    return token, FakeUserInfo(), admin


def test_query_pending_works(admin_user):
    """查询待确认工单"""
    log.info(SEPARATOR)
    log.info("阶段 2: 查询待确认工单")
    log.info(SEPARATOR)

    from app.database import SessionLocal
    from app.models.spot_work import SpotWork
    from app.models.enums import WorkOrderStatus

    db = SessionLocal()
    pending = (
        db.query(SpotWork)
        .filter(
            SpotWork.status == WorkOrderStatus.PENDING_CONFIRM.value,
            SpotWork.is_deleted == False,
        )
        .all()
    )
    log.info(f"  待确认工单数量: {len(pending)}")
    for w in pending[:5]:
        log.info(
            f"    ID={w.id}, 状态={w.status}, 维护人员={w.maintenance_personnel}"
        )

    if pending:
        result.ok("查询待确认工单")
    else:
        log.warning("  没有待确认工单，部分测试将跳过")

    db.close()
    return pending


def test_approve_pass(admin_user, pending_works):
    """测试审批通过流程"""
    log.info(SEPARATOR)
    log.info("阶段 3: 测试审批通过流程")
    log.info(SEPARATOR)

    if not pending_works:
        log.warning("  跳过: 没有待确认工单")
        return

    from app.database import SessionLocal
    from app.models.spot_work import SpotWork
    from app.services.spot_work import SpotWorkService
    from app.schemas.spot_work import SpotWorkApprove, SpotWorkPartialUpdate
    from app.utils.work_order_utils import approve_work_order
    from app.models.enums import WorkOrderStatus

    db = SessionLocal()
    target = pending_works[0]
    log.info(f"  目标工单: ID={target.id}, 当前状态={target.status}")

    service = SpotWorkService(db)
    dto = SpotWorkApprove(approved=True)

    log.info("  调用 approve_work_order(id=%d, approved=True, user=%s)...", target.id, admin_user.name)
    t0 = time.time()
    try:
        work, message = approve_work_order(
            target.id, dto, service, admin_user, SpotWorkPartialUpdate
        )
        elapsed = time.time() - t0
        log.info(f"  审批返回: message={message}, 耗时={elapsed:.3f}s")
        log.info(f"  返回工单状态: {work.status}")

        refreshed = db.query(SpotWork).filter(SpotWork.id == target.id).first()
        log.info(f"  数据库刷新后状态: {refreshed.status}")

        if refreshed.status == WorkOrderStatus.COMPLETED.value:
            result.ok("审批通过 — 状态变更为'已完成'")
        else:
            result.fail(
                "审批通过 — 状态变更",
                f"期望'已完成'，实际'{refreshed.status}'",
            )

        if refreshed.actual_completion_date:
            log.info(f"  实际完成日期: {refreshed.actual_completion_date}")
            result.ok("审批通过 — 自动设置实际完成日期")
        else:
            result.fail("审批通过 — 实际完成日期", "未自动设置")

    except TypeError as e:
        result.fail("审批通过 — TypeError", str(e))
        log.error(f"  !!! 方法签名不匹配: {e}")
    except Exception as e:
        result.fail("审批通过 — 异常", f"{type(e).__name__}: {e}")
        log.error(f"  !!! 审批异常: {e}", exc_info=True)

    db.close()


def test_approve_reject(admin_user, pending_works):
    """测试审批退回流程"""
    log.info(SEPARATOR)
    log.info("阶段 4: 测试审批退回流程")
    log.info(SEPARATOR)

    if len(pending_works) < 2:
        log.warning("  跳过: 待确认工单不足2个")
        return

    from app.database import SessionLocal
    from app.models.spot_work import SpotWork
    from app.services.spot_work import SpotWorkService
    from app.schemas.spot_work import SpotWorkApprove, SpotWorkPartialUpdate
    from app.utils.work_order_utils import approve_work_order
    from app.models.enums import WorkOrderStatus

    db = SessionLocal()
    target = pending_works[1]
    log.info(f"  目标工单: ID={target.id}, 当前状态={target.status}")

    service = SpotWorkService(db)
    reject_reason = "自动化测试退回原因：工单内容填写不规范，需要补充施工照片和详细描述"
    dto = SpotWorkApprove(approved=False, reject_reason=reject_reason)

    log.info(f"  调用 approve_work_order(id=%d, approved=False, reason='%s'...)...", target.id, reject_reason[:20])
    t0 = time.time()
    try:
        work, message = approve_work_order(
            target.id, dto, service, admin_user, SpotWorkPartialUpdate
        )
        elapsed = time.time() - t0
        log.info(f"  退回返回: message={message}, 耗时={elapsed:.3f}s")
        log.info(f"  返回工单状态: {work.status}")

        refreshed = db.query(SpotWork).filter(SpotWork.id == target.id).first()
        log.info(f"  数据库刷新后状态: {refreshed.status}")
        log.info(f"  退回原因: {refreshed.reject_reason}")

        if refreshed.status == WorkOrderStatus.REJECTED.value:
            result.ok("审批退回 — 状态变更为'已退回'")
        else:
            result.fail(
                "审批退回 — 状态变更",
                f"期望'已退回'，实际'{refreshed.status}'",
            )

        if refreshed.reject_reason == reject_reason:
            result.ok("审批退回 — 退回原因正确保存")
        else:
            result.fail(
                "审批退回 — 退回原因",
                f"期望'{reject_reason}'，实际'{refreshed.reject_reason}'",
            )

    except TypeError as e:
        result.fail("审批退回 — TypeError", str(e))
        log.error(f"  !!! 方法签名不匹配: {e}")
    except Exception as e:
        result.fail("审批退回 — 异常", f"{type(e).__name__}: {e}")
        log.error(f"  !!! 退回异常: {e}", exc_info=True)

    db.close()


def test_status_validation(admin_user):
    """测试非待确认工单审批应被拒绝"""
    log.info(SEPARATOR)
    log.info("阶段 5: 测试审批状态校验")
    log.info(SEPARATOR)

    from app.database import SessionLocal
    from app.models.spot_work import SpotWork
    from app.services.spot_work import SpotWorkService
    from app.schemas.spot_work import SpotWorkApprove, SpotWorkPartialUpdate
    from app.utils.work_order_utils import approve_work_order
    from app.models.enums import WorkOrderStatus
    from fastapi import HTTPException

    db = SessionLocal()

    non_pending = (
        db.query(SpotWork)
        .filter(
            SpotWork.status != WorkOrderStatus.PENDING_CONFIRM.value,
            SpotWork.is_deleted == False,
        )
        .all()
    )

    if not non_pending:
        log.warning("  跳过: 没有非待确认工单")
        db.close()
        return

    target = non_pending[0]
    log.info(f"  目标工单: ID={target.id}, 当前状态={target.status}")

    service = SpotWorkService(db)
    dto = SpotWorkApprove(approved=True)

    log.info(f"  尝试审批非待确认工单 (状态={target.status})...")
    try:
        work, message = approve_work_order(
            target.id, dto, service, admin_user, SpotWorkPartialUpdate
        )
        result.fail("状态校验 — 非待确认工单不应被审批通过")
    except HTTPException as e:
        log.info(f"  正确拒绝: status_code={e.status_code}, detail={e.detail}")
        if e.status_code == 400 and "待确认" in e.detail:
            result.ok("状态校验 — 正确拒绝非待确认工单")
        else:
            result.fail(
                "状态校验 — 拒绝原因",
                f"期望400+'待确认'，实际{e.status_code}+'{e.detail}'",
            )
    except Exception as e:
        result.fail("状态校验 — 异常", f"{type(e).__name__}: {e}")

    db.close()


def test_reject_reason_validation():
    """测试退回原因校验"""
    log.info(SEPARATOR)
    log.info("阶段 6: 测试退回原因校验")
    log.info(SEPARATOR)

    from app.utils.work_order_utils import validate_reject_reason
    from fastapi import HTTPException

    cases = [
        (None, False, "None值应被拒绝"),
        ("", False, "空字符串应被拒绝"),
        ("   ", False, "纯空格应被拒绝"),
        ("太短了", False, "少于10字符应被拒绝"),
        ("123456789", False, "9个字符应被拒绝"),
        ("1234567890", True, "10个字符应通过"),
        ("这是一个有效的退回原因说明", True, "正常退回原因应通过"),
        ("x" * 500, True, "500个字符应通过"),
        ("x" * 501, False, "501个字符应被拒绝"),
    ]

    for reason, should_pass, desc in cases:
        try:
            validate_reject_reason(reason)
            if should_pass:
                result.ok(f"退回原因校验 — {desc}")
            else:
                result.fail(f"退回原因校验 — {desc}", "预期拒绝但通过了")
        except HTTPException as e:
            if not should_pass:
                result.ok(f"退回原因校验 — {desc} (detail={e.detail})")
            else:
                result.fail(f"退回原因校验 — {desc}", f"预期通过但被拒绝: {e.detail}")


def test_submit_and_recall(admin_user):
    """测试提交和撤回流程"""
    log.info(SEPARATOR)
    log.info("阶段 7: 测试提交和撤回流程")
    log.info(SEPARATOR)

    from app.database import SessionLocal
    from app.models.spot_work import SpotWork
    from app.services.spot_work import SpotWorkService
    from app.schemas.spot_work import SpotWorkPartialUpdate
    from app.utils.work_order_utils import submit_work_order, recall_work_order
    from app.models.enums import WorkOrderStatus
    from fastapi import HTTPException

    db = SessionLocal()

    in_progress = (
        db.query(SpotWork)
        .filter(
            SpotWork.status == WorkOrderStatus.IN_PROGRESS.value,
            SpotWork.is_deleted == False,
        )
        .all()
    )

    if not in_progress:
        log.warning("  跳过: 没有'执行中'工单可测试提交")
        db.close()
        return

    target = in_progress[0]
    log.info(f"  目标工单: ID={target.id}, 当前状态={target.status}")

    service = SpotWorkService(db)

    log.info("  步骤1: 提交工单 (执行中 -> 待确认)...")
    try:
        work = submit_work_order(target.id, service, admin_user, SpotWorkPartialUpdate)
        log.info(f"  提交后状态: {work.status}")

        refreshed = db.query(SpotWork).filter(SpotWork.id == target.id).first()
        if refreshed.status == WorkOrderStatus.PENDING_CONFIRM.value:
            result.ok("提交工单 — 状态变更为'待确认'")
        else:
            result.fail("提交工单 — 状态变更", f"期望'待确认'，实际'{refreshed.status}'")

        log.info("  步骤2: 撤回工单 (待确认 -> 执行中)...")
        try:
            work2 = recall_work_order(
                target.id, service, admin_user, SpotWorkPartialUpdate
            )
            log.info(f"  撤回后状态: {work2.status}")

            refreshed2 = db.query(SpotWork).filter(SpotWork.id == target.id).first()
            if refreshed2.status == WorkOrderStatus.IN_PROGRESS.value:
                result.ok("撤回工单 — 状态变更为'执行中'")
            else:
                result.fail(
                    "撤回工单 — 状态变更",
                    f"期望'执行中'，实际'{refreshed2.status}'",
                )
        except TypeError as e:
            result.fail("撤回工单 — TypeError", str(e))
            log.error(f"  !!! 方法签名不匹配: {e}")
        except Exception as e:
            result.fail("撤回工单 — 异常", f"{type(e).__name__}: {e}")

    except TypeError as e:
        result.fail("提交工单 — TypeError", str(e))
        log.error(f"  !!! 方法签名不匹配: {e}")
    except Exception as e:
        result.fail("提交工单 — 异常", f"{type(e).__name__}: {e}")

    db.close()


def test_delete_worker():
    """测试删除施工人员"""
    log.info(SEPARATOR)
    log.info("阶段 8: 测试删除施工人员")
    log.info(SEPARATOR)

    from app.database import SessionLocal
    from app.models.spot_work import SpotWork
    from app.models.spot_work_worker import SpotWorkWorker
    from app.services.spot_work import SpotWorkService

    db = SessionLocal()
    service = SpotWorkService(db)

    all_workers = (
        db.query(SpotWorkWorker)
        .filter(SpotWorkWorker.spot_work_id == None)
        .all()
    )

    if all_workers:
        target_worker = all_workers[0]
        log.info(f"  未关联施工人员: ID={target_worker.id}, 姓名={target_worker.name}")

        try:
            deleted = service.delete_worker(target_worker.id)
            log.info(f"  删除结果: {deleted}")
            result.ok("删除施工人员 — 未关联人员成功删除")
        except Exception as e:
            result.fail("删除施工人员 — 异常", f"{type(e).__name__}: {e}")
    else:
        log.info("  没有未关联工单的施工人员，测试删除关联人员应被拒绝")
        linked_workers = (
            db.query(SpotWorkWorker)
            .filter(SpotWorkWorker.spot_work_id != None)
            .all()
        )
        if linked_workers:
            target_worker = linked_workers[0]
            log.info(f"  已关联施工人员: ID={target_worker.id}, 姓名={target_worker.name}")
            try:
                deleted = service.delete_worker(target_worker.id)
                result.fail("删除施工人员 — 关联人员应被拒绝", "删除了已关联工单的施工人员")
            except Exception as e:
                log.info(f"  正确拒绝: {type(e).__name__}: {e}")
                result.ok("删除施工人员 — 关联人员正确拒绝删除")
        else:
            log.warning("  跳过: 没有施工人员可测试")

    db.close()


def test_api_routes():
    """测试API路由注册"""
    log.info(SEPARATOR)
    log.info("阶段 9: 测试API路由注册")
    log.info(SEPARATOR)

    from app.main import app

    routes = [r for r in app.routes if hasattr(r, "path")]
    spot_routes = sorted(
        set(r.path for r in routes if "spot-work" in r.path or "spot_work" in r.path)
    )

    log.info("  零星用工单路由:")
    for r in spot_routes:
        log.info(f"    {r}")

    required = [
        "/api/v1/spot-work/{id}/approve",
        "/api/v1/spot-work/{id}/submit",
        "/api/v1/spot-work/{id}/recall",
        "/api/v1/spot-work/workers/{worker_id}",
    ]

    for req in required:
        if req in spot_routes:
            result.ok(f"路由注册 — {req}")
        else:
            result.fail(f"路由注册 — {req}", "路由未注册")


def main():
    log.info(SEPARATOR)
    log.info("零星用工单审批全流程自动化测试")
    log.info(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    log.info(SEPARATOR)

    check_service_signatures()

    token, admin_user, admin = simulate_admin_login()
    if not admin_user:
        log.error("无法获取管理员用户，终止测试")
        result.summary()
        sys.exit(1)

    pending_works = test_query_pending_works(admin_user)

    test_approve_pass(admin_user, pending_works)

    from app.database import SessionLocal
    from app.models.spot_work import SpotWork
    from app.models.enums import WorkOrderStatus

    db = SessionLocal()
    pending_works = (
        db.query(SpotWork)
        .filter(
            SpotWork.status == WorkOrderStatus.PENDING_CONFIRM.value,
            SpotWork.is_deleted == False,
        )
        .all()
    )
    db.close()

    test_approve_reject(admin_user, pending_works)
    test_status_validation(admin_user)
    test_reject_reason_validation()
    test_submit_and_recall(admin_user)
    test_delete_worker()
    test_api_routes()

    success = result.summary()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
