"""
工单审批相关单元测试
覆盖本次修复的6项问题：
1. 退回原因保存到数据库
2. 审批接口状态校验
3. 维保日志退回校验
4. 维保周报退回原因长度校验
5. 维保日志RejectRequest schema校验
6. validate_reject_reason校验
"""
import pytest
from unittest.mock import Mock, MagicMock, patch
from fastapi import HTTPException

from app.utils.work_order_utils import approve_work_order, validate_reject_reason
from app.models.enums import WorkOrderStatus
from app.schemas.spot_work import SpotWorkApprove, SpotWorkPartialUpdate
from app.schemas.temporary_repair import TemporaryRepairApprove, TemporaryRepairPartialUpdate
from app.schemas.periodic_inspection import PeriodicInspectionApprove, PeriodicInspectionPartialUpdate
from app.schemas.weekly_report import WeeklyReportApprove


class TestValidateRejectReason:
    def test_valid_reject_reason(self):
        result = validate_reject_reason("这是一个有效的退回原因，长度超过十个字符")
        assert result == "这是一个有效的退回原因，长度超过十个字符"

    def test_reject_reason_too_short(self):
        with pytest.raises(HTTPException) as exc_info:
            validate_reject_reason("太短")
        assert exc_info.value.status_code == 400
        assert "至少10个字符" in exc_info.value.detail

    def test_reject_reason_none(self):
        with pytest.raises(HTTPException) as exc_info:
            validate_reject_reason(None)
        assert exc_info.value.status_code == 400

    def test_reject_reason_empty(self):
        with pytest.raises(HTTPException) as exc_info:
            validate_reject_reason("")
        assert exc_info.value.status_code == 400

    def test_reject_reason_whitespace_only(self):
        with pytest.raises(HTTPException) as exc_info:
            validate_reject_reason("   ")
        assert exc_info.value.status_code == 400

    def test_reject_reason_exactly_10_chars(self):
        result = validate_reject_reason("1234567890")
        assert result == "1234567890"

    def test_reject_reason_exactly_9_chars(self):
        with pytest.raises(HTTPException) as exc_info:
            validate_reject_reason("123456789")
        assert exc_info.value.status_code == 400

    def test_reject_reason_too_long(self):
        with pytest.raises(HTTPException) as exc_info:
            validate_reject_reason("x" * 501)
        assert exc_info.value.status_code == 400
        assert "500" in exc_info.value.detail

    def test_reject_reason_exactly_500_chars(self):
        result = validate_reject_reason("x" * 500)
        assert len(result) == 500

    def test_reject_reason_stripped(self):
        result = validate_reject_reason("  1234567890  ")
        assert result == "1234567890"


class TestApproveWorkOrderStatusValidation:
    def _make_mock_service(self, status):
        service = Mock()
        existing = Mock()
        existing.status = status
        service.get_by_id.return_value = existing
        return service

    def _make_user_info(self):
        user = Mock()
        user.id = 1
        user.name = "测试管理员"
        return user

    def test_approve_pending_confirm_work_order(self):
        service = self._make_mock_service(WorkOrderStatus.PENDING_CONFIRM.value)
        user = self._make_user_info()
        dto = SpotWorkApprove(approved=True)

        entity, message = approve_work_order(1, dto, service, user, SpotWorkPartialUpdate)

        assert message == "审批通过"
        service.partial_update.assert_called_once()

    def test_approve_in_progress_work_order_should_fail(self):
        service = self._make_mock_service(WorkOrderStatus.IN_PROGRESS.value)
        user = self._make_user_info()
        dto = SpotWorkApprove(approved=True)

        with pytest.raises(HTTPException) as exc_info:
            approve_work_order(1, dto, service, user, SpotWorkPartialUpdate)
        assert exc_info.value.status_code == 400
        assert "待确认" in exc_info.value.detail

    def test_approve_completed_work_order_should_fail(self):
        service = self._make_mock_service(WorkOrderStatus.COMPLETED.value)
        user = self._make_user_info()
        dto = SpotWorkApprove(approved=True)

        with pytest.raises(HTTPException) as exc_info:
            approve_work_order(1, dto, service, user, SpotWorkPartialUpdate)
        assert exc_info.value.status_code == 400

    def test_approve_rejected_work_order_should_fail(self):
        service = self._make_mock_service(WorkOrderStatus.REJECTED.value)
        user = self._make_user_info()
        dto = SpotWorkApprove(approved=True)

        with pytest.raises(HTTPException) as exc_info:
            approve_work_order(1, dto, service, user, SpotWorkPartialUpdate)
        assert exc_info.value.status_code == 400

    def test_reject_pending_confirm_with_valid_reason(self):
        service = self._make_mock_service(WorkOrderStatus.PENDING_CONFIRM.value)
        user = self._make_user_info()
        dto = SpotWorkApprove(approved=False, reject_reason="这是一个有效的退回原因说明")

        entity, message = approve_work_order(1, dto, service, user, SpotWorkPartialUpdate)

        assert message == "已退回"
        service.partial_update.assert_called_once()
        call_args = service.partial_update.call_args
        assert call_args[0][1].status == WorkOrderStatus.REJECTED.value
        assert call_args[0][1].reject_reason == "这是一个有效的退回原因说明"

    def test_reject_pending_confirm_with_short_reason_should_fail(self):
        service = self._make_mock_service(WorkOrderStatus.PENDING_CONFIRM.value)
        user = self._make_user_info()
        dto = SpotWorkApprove(approved=False, reject_reason="短")

        with pytest.raises(HTTPException) as exc_info:
            approve_work_order(1, dto, service, user, SpotWorkPartialUpdate)
        assert exc_info.value.status_code == 400

    def test_reject_non_pending_confirm_should_fail_before_reason_check(self):
        service = self._make_mock_service(WorkOrderStatus.IN_PROGRESS.value)
        user = self._make_user_info()
        dto = SpotWorkApprove(approved=False, reject_reason="这是一个有效的退回原因说明")

        with pytest.raises(HTTPException) as exc_info:
            approve_work_order(1, dto, service, user, SpotWorkPartialUpdate)
        assert exc_info.value.status_code == 400
        assert "待确认" in exc_info.value.detail

    def test_approve_with_temporary_repair_schema(self):
        service = self._make_mock_service(WorkOrderStatus.PENDING_CONFIRM.value)
        user = self._make_user_info()
        dto = TemporaryRepairApprove(approved=True)

        entity, message = approve_work_order(1, dto, service, user, TemporaryRepairPartialUpdate)
        assert message == "审批通过"

    def test_approve_with_periodic_inspection_schema(self):
        service = self._make_mock_service(WorkOrderStatus.PENDING_CONFIRM.value)
        user = self._make_user_info()
        dto = PeriodicInspectionApprove(approved=True)

        entity, message = approve_work_order(1, dto, service, user, PeriodicInspectionPartialUpdate)
        assert message == "审批通过"


class TestWeeklyReportApproveSchema:
    def test_valid_reject_reason(self):
        dto = WeeklyReportApprove(approved=False, reject_reason="这是一个有效的退回原因")
        assert dto.reject_reason == "这是一个有效的退回原因"

    def test_reject_reason_max_length_exceeded(self):
        with pytest.raises(Exception):
            WeeklyReportApprove(approved=False, reject_reason="x" * 501)

    def test_reject_reason_exactly_500_chars(self):
        dto = WeeklyReportApprove(approved=False, reject_reason="x" * 500)
        assert len(dto.reject_reason) == 500

    def test_reject_reason_none_allowed(self):
        dto = WeeklyReportApprove(approved=True, reject_reason=None)
        assert dto.reject_reason is None

    def test_approve_true(self):
        dto = WeeklyReportApprove(approved=True)
        assert dto.approved is True


class TestMaintenanceLogRejectRequestSchema:
    def test_valid_reject_reason(self):
        from app.api.v1.maintenance_log import RejectRequest
        dto = RejectRequest(reject_reason="这是一个有效的退回原因说明")
        assert dto.reject_reason == "这是一个有效的退回原因说明"

    def test_reject_reason_too_short(self):
        from app.api.v1.maintenance_log import RejectRequest
        with pytest.raises(Exception):
            RejectRequest(reject_reason="短")

    def test_reject_reason_exactly_10_chars(self):
        from app.api.v1.maintenance_log import RejectRequest
        dto = RejectRequest(reject_reason="1234567890")
        assert dto.reject_reason == "1234567890"

    def test_reject_reason_exactly_9_chars(self):
        from app.api.v1.maintenance_log import RejectRequest
        with pytest.raises(Exception):
            RejectRequest(reject_reason="123456789")

    def test_reject_reason_max_length_exceeded(self):
        from app.api.v1.maintenance_log import RejectRequest
        with pytest.raises(Exception):
            RejectRequest(reject_reason="x" * 501)

    def test_reject_reason_exactly_500_chars(self):
        from app.api.v1.maintenance_log import RejectRequest
        dto = RejectRequest(reject_reason="x" * 500)
        assert len(dto.reject_reason) == 500

    def test_reject_reason_empty(self):
        from app.api.v1.maintenance_log import RejectRequest
        with pytest.raises(Exception):
            RejectRequest(reject_reason="")


class TestServicePartialUpdateRejectReason:
    @patch('app.services.spot_work.SpotWorkRepository')
    @patch('app.services.spot_work.SyncService')
    def test_spot_work_partial_update_saves_reject_reason(self, mock_sync_class, mock_repo_class):
        from app.services.spot_work import SpotWorkService
        from app.schemas.spot_work import SpotWorkPartialUpdate

        mock_db = Mock()
        mock_repo = Mock()
        mock_repo_class.return_value = mock_repo

        class FakeSpotWork:
            status = "执行中"
            remarks = None
            reject_reason = None

        existing = FakeSpotWork()
        mock_repo.find_by_id.return_value = existing
        mock_repo.update.return_value = existing

        service = SpotWorkService(mock_db)
        dto = SpotWorkPartialUpdate(status="已退回", reject_reason="退回原因测试内容")
        service.partial_update(1, dto)

        assert existing.reject_reason == "退回原因测试内容"
        mock_repo.update.assert_called_once_with(existing)

    @patch('app.services.temporary_repair.TemporaryRepairRepository')
    @patch('app.services.temporary_repair.SyncService')
    def test_temporary_repair_partial_update_saves_reject_reason(self, mock_sync_class, mock_repo_class):
        from app.services.temporary_repair import TemporaryRepairService
        from app.schemas.temporary_repair import TemporaryRepairPartialUpdate

        mock_db = Mock()
        mock_repo = Mock()
        mock_repo_class.return_value = mock_repo

        class FakeTemporaryRepair:
            status = "执行中"
            reject_reason = None

        existing = FakeTemporaryRepair()
        mock_repo.find_by_id.return_value = existing
        mock_repo.update.return_value = existing

        service = TemporaryRepairService(mock_db)
        dto = TemporaryRepairPartialUpdate(status="已退回", reject_reason="临时维修退回原因测试")
        service.partial_update(1, dto, 1, "管理员")

        assert existing.reject_reason == "临时维修退回原因测试"

    @patch('app.services.periodic_inspection.PeriodicInspectionRepository')
    @patch('app.services.periodic_inspection.SyncService')
    def test_periodic_inspection_partial_update_saves_reject_reason(self, mock_sync_class, mock_repo_class):
        from app.services.periodic_inspection import PeriodicInspectionService
        from app.schemas.periodic_inspection import PeriodicInspectionPartialUpdate

        mock_db = Mock()
        mock_repo = Mock()
        mock_repo_class.return_value = mock_repo

        class FakePeriodicInspection:
            status = "执行中"
            actual_completion_date = None
            reject_reason = None

        existing = FakePeriodicInspection()
        mock_repo.find_by_id.return_value = existing
        mock_repo.update.return_value = existing

        service = PeriodicInspectionService(mock_db)
        dto = PeriodicInspectionPartialUpdate(status="已退回", reject_reason="巡检退回原因测试内容")
        service.partial_update(1, dto, 1, "管理员")

        assert existing.reject_reason == "巡检退回原因测试内容"

    @patch('app.services.spot_work.SpotWorkRepository')
    @patch('app.services.spot_work.SyncService')
    def test_spot_work_partial_update_no_reject_reason_does_not_overwrite(self, mock_sync_class, mock_repo_class):
        from app.services.spot_work import SpotWorkService
        from app.schemas.spot_work import SpotWorkPartialUpdate

        mock_db = Mock()
        mock_repo = Mock()
        mock_repo_class.return_value = mock_repo

        class FakeSpotWork:
            status = "执行中"
            remarks = None
            reject_reason = "之前的退回原因"

        existing = FakeSpotWork()
        mock_repo.find_by_id.return_value = existing
        mock_repo.update.return_value = existing

        service = SpotWorkService(mock_db)
        dto = SpotWorkPartialUpdate(status="执行中")
        service.partial_update(1, dto)

        assert existing.reject_reason == "之前的退回原因"
